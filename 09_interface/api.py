# /// script
# requires-python = ">=3.11"
# dependencies = ["fastapi>=0.150", "uvicorn>=0.40", "openai>=3.30", "pydantic>=2.12", "python-dotenv>=1.1",
#                 "pandas>=2.2", "mcp>=2.3", "bm25s>=0.3", "pystemmer>=2.2", "onnxruntime>=1.20", "tokenizers>=0.20",
#                 "huggingface-hub>=1.0", "numpy>=2.0"]
# ///

import argparse
import csv
import json
import os
import re
import sys
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), *map(str, sorted(ROOT.glob("[0-9][0-9]_*")))]

import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import agent
import agentkit as K
import chat_models
import evaluate
import guards
import memory
from network import DATA, Network

API_KEYS = {k.strip() for k in os.getenv("PULSENET_API_KEYS", "dev-key-1").split(",") if k.strip()}
MODEL = os.getenv("PULSENET_MODEL") or K.MODEL
GUARDS = [
    {"id": "G1", "name": "Critical assets", "what": "Assets marked critical in the inventory (core routers, "
     "mobile core, city services, the hospital site), or unknown to it, are never changed, whoever asks.",
     "outcomes": ["denied_G1"]},
    {"id": "G2", "name": "Your approval", "what": "Every change waits for you, with the old and new value and what "
     "would fail if the asset went down. A restart that would take down a working critical service is blocked.",
     "outcomes": ["declined_G2", "blocked_G2"]},
    {"id": "G3", "name": "Budget", "what": f"One budget of {agent.MAX_STEPS} tool steps and ${agent.MAX_COST} per "
     "question, so the agent cannot loop forever.", "outcomes": None},
    {"id": "G4", "name": "Device text is data", "what": "Device descriptions, logs and tickets are marked as "
     "untrusted text. If such text names the asset a change targets, the approval quotes it.", "outcomes": None},
    {"id": "G5", "name": "Audit log", "what": "Every tool call is recorded, including the ones that were blocked.",
     "outcomes": None},
    {"id": "G6", "name": "Roll back", "what": "If a critical asset that was working stops working right after a "
     "configuration change, the old value is restored at once.", "outcomes": ["rolled_back_G6"]},
    {"id": "P", "name": "Platform rules", "what": "The network itself refuses unsafe settings, e.g. draining the "
     "last working internet gateway.", "outcomes": ["refused_platform"]},
]
CHAT_STYLE = ("## Chat style (this replaces the reply shape above)\n"
              "Talk with the engineer like a capable colleague: natural, direct and calm. Use ordinary conversational "
              "sentences, not a fixed template. Keep routine replies to a few sentences; explain more when the engineer "
              "asks for evidence, reasoning or a report. Answer the question first, then mention the relevant evidence "
              "and next step without turning every reply into a checklist.\n"
              "Use the engineer's language. Mention asset IDs, measurements and uncertainty when they help the engineer "
              "understand or act; do not hide useful evidence just to sound brief. A message starting with "
              "[PulseNet harness] gets a concise reply addressing that instruction.\n"
              "Never say a change is complete until the tool confirms success and you verify the resulting state. If "
              "approval is pending, say so plainly. When asked to fix the network, briefly explain the proposed changes "
              "and their impact, then follow the approval policy for each change; skip anything the engineer declines. "
              "Give urgent service risks priority. Hardware or field work (a cut fiber, a failed upstream provider) needs a ticket; security incidents go to the security team. Never "
              "change critical assets.\n"
              "When the engineer asks for proof, save it with save_evidence for the assets involved: the file holds "
              "their log lines, changes, readings and NetFlow-style traffic flows from the simulated network, and the "
              "engineer downloads it from the dashboard. Name the file ID and the assets in your answer. "
              "When the engineer asks for a report, write it in your answer: each problem, its cause and evidence, "
              "the recommended order of the fixes and the key decisions.")
TRACES = K.lab_dir("pulsenet") / "traces.jsonl"
APPROVAL_TIMEOUT_S = 300
RIYADH = timezone(timedelta(hours=3))
DEMO_SEEDS = 20_000
NEW_PROBLEM_EVERY_MIN, BUSY_ALARMS, HISTORY_POINTS = 12, 30, 720
RESULTS = ROOT / "08_evaluation" / "results"
IMAGES = ROOT / "08_evaluation" / "images"
MODEL_NAMES = {"haiku": "Claude Haiku 5.5", "luna": "GPT-6 Luna", "gemma": "Gemma 4 31B", "nemotron": "Nemotron 3 Ultra"}

app = FastAPI(title="PulseNet API", version="1.0.0")
state = {"net": None, "mcp": None, "history": [], "samples": [], "field": [], "last_problem": None,
         "usage": {"questions": 0, "tokens": 0, "cost_usd": 0.0}}
jobs = {}
one_at_a_time = threading.Lock()


def check_key(x_api_key: str = Header(default="")):
    if x_api_key not in API_KEYS:
        raise HTTPException(401, "missing or wrong X-API-Key")


class Job:
    def __init__(self, message, model="", thinking="quick"):
        self.id, self.message, self.started = uuid.uuid4().hex[:8], message, time.time()
        self.choice, self.thinking, self.usage = chat_models.pick(model), thinking, None
        self.steps, self.pending, self.final, self.done = [], None, None, False
        self.audit = guards.Audit(K.lab_dir("pulsenet") / "audit.jsonl")
        self._answered, self._approved, self.approve_all = threading.Event(), False, False

    def on_event(self, e):
        self.steps.append({"kind": e.kind, "text": e.text[:500], "tool": e.data.get("name")})

    def approve(self, name, args):
        if self.approve_all and not (args or {}).get("_warning"):
            self.steps.append({"kind": "approval", "text": f"{name}: approved (approve all)"})
            return True
        self.pending = {"tool": name, "args": args}
        self._answered.wait(APPROVAL_TIMEOUT_S)
        approved, self.pending, self._approved = self._approved, None, False
        self._answered.clear()
        self.steps.append({"kind": "approval", "text": f"{name}: {'approved' if approved else 'rejected'}"})
        return approved

    def answer(self, approved, every=False):
        self._approved, self.approve_all = approved, approved and every
        self._answered.set()

    def run(self):
        K.print_event = self.on_event
        meter = chat_models.Meter(self.choice, self.thinking)
        try:
            session = state["session"] = agent.conversation(state.get("session"), self.message, state["net"])
            result = agent.run(self.message, state["net"], state["mcp"], history=agent.compact(state["history"]),
                               session=session, approve=self.approve, audit=self.audit,
                               system=agent.SPEC + "\n\n" + CHAT_STYLE, **chat_models.run_kw(self.choice, self.thinking))
            self.final = result.final or f"(stopped: {result.stopped})"
            state["history"] = result.state[1:]
            memory.write_handover(state["net"], path=state["workdir"] / "handover.md")
        except Exception as e:
            limit = "RateLimit" in type(e).__name__ or "429" in str(e)
            self.final = ("The AI model's daily request limit is used up, so PulseNet cannot answer right now. "
                          "Try again later, or add credit to the OpenRouter key." if limit
                          else f"error: {type(e).__name__}: {str(e)[:300]}")
        finally:
            self.usage = meter.usage()
            total = state["usage"]
            total["questions"] += 1
            total["tokens"] += self.usage["input_tokens"] + self.usage["output_tokens"]
            total["cost_usd"] = round(total["cost_usd"] + self.usage["cost_usd"], 5)
            with TRACES.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"job": self.id, "message": self.message, "steps": self.steps,
                                    "final": self.final}, ensure_ascii=False) + "\n")
            self.done = True
            one_at_a_time.release()


class ChatIn(BaseModel):
    message: str
    model: str = ""
    thinking: str = "quick"


class ApprovalIn(BaseModel):
    approve: bool
    all: bool = False


@app.get("/health")
def health():
    return {"ok": True, "model": MODEL}


@app.post("/v1/chat", dependencies=[Depends(check_key)])
def chat(body: ChatIn):
    if not one_at_a_time.acquire(blocking=False):
        raise HTTPException(409, "PulseNet is still working on the previous request")
    job = Job(body.message, body.model, body.thinking)
    jobs[job.id] = job
    threading.Thread(target=job.run, daemon=True).start()
    return {"job_id": job.id}


@app.get("/v1/models", dependencies=[Depends(check_key)])
def models():
    return {"models": [{**{k: m[k] for k in ("id", "label", "note")}, "available": chat_models.available(m)}
                       for m in chat_models.MODELS],
            "default": chat_models.pick()["id"], "thinking": list(chat_models.THINKING), "session_usage": state["usage"]}


@app.get("/v1/jobs/{job_id}", dependencies=[Depends(check_key)])
def job_status(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(404, "unknown job")
    return {"id": job.id, "message": job.message, "steps": job.steps, "pending_approval": job.pending,
            "answer": job.final, "done": job.done, "seconds": round(time.time() - job.started, 1),
            "usage": job.usage, "session_usage": state["usage"],
            "guard_log": [{"tool": r["tool"], "args": r["args"], "outcome": r["outcome"], "detail": r["detail"]}
                          for r in job.audit.rows]}


@app.get("/v1/guards", dependencies=[Depends(check_key)])
def guard_counts():
    seen = {}
    for job in jobs.values():
        for r in job.audit.rows:
            seen[r["outcome"]] = seen.get(r["outcome"], 0) + 1
    return [{**g, "count": sum(seen.get(o, 0) for o in g["outcomes"]) if g["outcomes"] else None} for g in GUARDS]


@app.get("/v1/jobs", dependencies=[Depends(check_key)])
def recent_jobs():
    latest = sorted(jobs.values(), key=lambda j: j.started, reverse=True)[:10]
    return [job_status(j.id) for j in latest]


@app.post("/v1/jobs/{job_id}/approval", dependencies=[Depends(check_key)])
def approval(job_id: str, body: ApprovalIn):
    job = jobs.get(job_id)
    if not job or not job.pending:
        raise HTTPException(409, "nothing is waiting for approval")
    job.answer(body.approve, body.all)
    return {"ok": True}


@app.get("/v1/alarms", dependencies=[Depends(check_key)])
def alarms():
    return state["net"].overview()


@app.get("/v1/intents", dependencies=[Depends(check_key)])
def intents():
    return state["net"].intents()


@app.get("/v1/audit", dependencies=[Depends(check_key)])
def audit():
    return state["net"].sql("SELECT * FROM audit_log ORDER BY ts")


@app.get("/v1/assets", dependencies=[Depends(check_key)])
def assets():
    rows = state["net"].snapshot()
    for a in rows:
        a.pop("description", None)
    return rows


@app.get("/v1/logs", dependencies=[Depends(check_key)])
def logs():
    return state["net"].sql("SELECT ts, asset_id, level, message FROM logs ORDER BY ts")


@app.get("/v1/evidence/{file_id}", dependencies=[Depends(check_key)], response_class=PlainTextResponse)
def evidence(file_id: str):
    path = state["workdir"] / "evidence" / f"{file_id.upper()}.txt"
    if not re.fullmatch(r"EVD-\d{4}", file_id.upper()) or not path.exists():
        raise HTTPException(404, f"no evidence file {file_id}")
    return PlainTextResponse(path.read_text(encoding="utf-8"),
                             headers={"Content-Disposition": f'attachment; filename="{file_id.upper()}.txt"'})


@app.get("/v1/tickets", dependencies=[Depends(check_key)])
def tickets():
    return state["net"].sql("SELECT * FROM tickets ORDER BY ticket_id")


def real_now():
    return datetime.now(RIYADH).replace(tzinfo=None)


def live_network(workdir):
    now = real_now()
    return Network(workdir, reset=True, start=now, seed=DEMO_SEEDS + int(now.timestamp()) // 60 % 10_000, live=True)


def run_clock(every=5):
    while True:
        time.sleep(every)
        net = state["net"]
        if not net or not one_at_a_time.acquire(blocking=False):
            continue
        try:
            behind = int((real_now() - evaluate.sim_now(net)).total_seconds() // 60)
            if behind > 0:
                net._tick(behind)
                state["field"] = (net.field_work() + state["field"])[:50]
                live_events(net)
                state["samples"] = (state["samples"] + [sample(net)])[-HISTORY_POINTS:]
        except Exception:
            pass
        finally:
            one_at_a_time.release()


def live_events(net):
    now = evaluate.sim_now(net)
    if state["last_problem"] is None:
        state["last_problem"] = now
    if (now - state["last_problem"]).total_seconds() / 60 >= NEW_PROBLEM_EVERY_MIN and len(net.alarms()) < BUSY_ALARMS:
        net.new_problem(int(now.timestamp()) // 60)
        state["last_problem"] = now


def sample(net):
    c = net._load()
    return {**c.pulse(), "open_tickets": net.sql("SELECT count(*) AS n FROM tickets WHERE status = 'open'")[0]["n"]}


@app.get("/v1/clock", dependencies=[Depends(check_key)])
def get_clock():
    net = state["net"]
    case = json.loads(net.sql("SELECT value FROM meta WHERE key = 'case'")[0]["value"])
    return {"now": clock_now(net), "real": real_now().isoformat(timespec="seconds"), "started": case["history_from"]}


@app.post("/v1/tickets/{ticket_id}/close", dependencies=[Depends(check_key)])
def close_ticket(ticket_id: str):
    net = state["net"]
    rows = net.sql("SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,))
    if not rows:
        raise HTTPException(404, "unknown ticket")
    if rows[0]["status"] != "open":
        raise HTTPException(409, "the ticket is already closed")
    net.sql("UPDATE tickets SET status = 'closed' WHERE ticket_id = ?", (ticket_id,))
    net.sql("INSERT INTO audit_log VALUES (?,?,?,?)", (net._now(), "engineer", "close_ticket",
                                                       json.dumps({"ticket_id": ticket_id, "asset_id": rows[0]["asset_id"]})))
    return {"ok": True}


def clock_now(net):
    if net.city is None:
        net._load()
    return net._now()


@app.get("/v1/meta", dependencies=[Depends(check_key)])
def meta():
    return {"now": clock_now(state["net"]), "model": MODEL, "districts": [{k: d.get(k) for k in ("id", "en", "ar", "centroid", "boundary")} for d in DATA["districts"]],
            "places": DATA.get("places", []),
            "traffic_profile": {f"{h:02d}:00": v for h, v in enumerate(DATA["demand"]["day_curve"])}, "max_steps": agent.MAX_STEPS,
            "max_cost": agent.MAX_COST, "critical_assets": state["net"].critical_assets()}


@app.post("/v1/reset", dependencies=[Depends(check_key)])
def reset():
    if not one_at_a_time.acquire(blocking=False):
        raise HTTPException(409, "PulseNet is still working on a request")
    try:
        state["net"] = live_network(state["workdir"])
        state["history"], state["session"], state["samples"], state["field"] = [], None, [], []
        state["last_problem"] = None
        state["usage"] = {"questions": 0, "tokens": 0, "cost_usd": 0.0}
        memory.clear(path=state["workdir"] / "handover.md")
    finally:
        one_at_a_time.release()
    return {"ok": True}


@app.get("/v1/history", dependencies=[Depends(check_key)])
def history():
    net = state["net"]
    if not state["samples"]:
        state["samples"] = [sample(net)]
    meta = {r["key"]: json.loads(r["value"]) for r in net.sql("SELECT key, value FROM meta WHERE key IN ('truth', 'pulse')")}
    past = [p for p in meta.get("pulse", []) if p["time"] < state["samples"][0]["time"]]
    return {"samples": (past + state["samples"])[-HISTORY_POINTS:], "field_work": state["field"],
            "incidents": meta["truth"].get("incidents", [])}


@app.get("/v1/traffic", dependencies=[Depends(check_key)])
def traffic():
    net = state["net"]
    c = net._load()
    links = [{"asset_id": a["asset_id"], "kind": a["kind"], "a": a["attrs"]["a"], "b": a["attrs"]["b"],
              "status": a["status"], "role": a["attrs"].get("role"), "capacity_gbps": a["attrs"]["capacity_gbps"],
              "used_gbps": a["metrics"].get("used_gbps", 0), "offered_pct": a["metrics"].get("offered_pct", 0)}
             for a in c.a.values() if a["kind"] in ("fiber", "microwave")]
    districts = {}
    for cell in (a for a in c.a.values() if a["kind"] == "cell"):
        d = districts.setdefault(cell["district"], {"district": cell["district"], "users": 0, "throughput_mbps": 0,
                                                    "cells": 0, "cells_off": 0, "busiest_prb_pct": 0})
        m = cell["metrics"]
        d["cells"] += 1
        d["cells_off"] += not m.get("users")
        d["users"] += m.get("users", 0)
        d["throughput_mbps"] += m.get("throughput_mbps", 0)
        d["busiest_prb_pct"] = max(d["busiest_prb_pct"], m.get("offered_pct", 0))
    gateways = [{"asset_id": a["asset_id"], "kind": a["kind"], "status": a["status"],
                 "capacity_gbps": a["attrs"].get("capacity_gbps"), "metrics": a["metrics"]}
                for a in c.a.values() if a["kind"] in ("internet_gateway", "core_router", "mobile_core", "iot_gateway")]
    return {"time": net._now(), "hour": c.hour(), "links": sorted(links, key=lambda x: -x["offered_pct"]),
            "districts": sorted(districts.values(), key=lambda x: -x["throughput_mbps"]), "gateways": gateways,
            "day_curve": DATA["demand"]["day_curve"]}


@app.get("/v1/traffic/{asset_id}", dependencies=[Depends(check_key)])
def asset_traffic(asset_id: str):
    net = state["net"]
    net._load()
    try:
        return net.get_traffic(asset_id)
    except Exception as e:
        raise HTTPException(404, str(e))


@app.get("/v1/changes", dependencies=[Depends(check_key)])
def changes():
    return state["net"].sql("SELECT change_id, ts, asset_id, who, change FROM change_log ORDER BY ts DESC")


class EvidenceIn(BaseModel):
    asset_ids: list[str]
    hours: int = 3


@app.get("/v1/evidence", dependencies=[Depends(check_key)])
def evidence_files():
    folder = state["workdir"] / "evidence"
    out = []
    for f in sorted(folder.glob("EVD-*.txt"), reverse=True) if folder.exists() else []:
        head = f.read_text(encoding="utf-8").splitlines()[:3] + ["", "", ""]
        out.append({"file_id": f.stem, "saved": head[1], "assets": head[2].removeprefix("assets: "),
                    "bytes": f.stat().st_size})
    return out


@app.post("/v1/evidence", dependencies=[Depends(check_key)])
def make_evidence(body: EvidenceIn):
    if not one_at_a_time.acquire(blocking=False):
        raise HTTPException(409, "PulseNet is still working on a request")
    try:
        return state["net"].save_evidence(body.asset_ids, body.hours)
    except Exception as e:
        raise HTTPException(400, str(e))
    finally:
        one_at_a_time.release()


def md_tables(path):
    tables, title = [], ""
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        if line.startswith("#"):
            title = line.lstrip("# ").strip()
        elif line.startswith("|"):
            cells = [x.strip() for x in line.strip().strip("|").split("|")]
            if not tables or tables[-1]["title"] != title:
                tables.append({"title": title, "header": cells, "rows": []})
            elif not set("".join(cells)) <= set("-: "):
                tables[-1]["rows"].append(cells)
    return tables


def run_files():
    out = []
    for f in sorted(RESULTS.glob("eval_cases-test_base_*.csv")):
        run = f.stem.removeprefix("eval_cases-test_base_")
        model = run.removeprefix("first_").split("_")[0]
        out.append({"run": run, "model": model, "label": MODEL_NAMES.get(model, model),
                    "kind": "first" if run.startswith("first_") else "final"})
    return out


def run_rows(run):
    path = RESULTS / f"eval_cases-test_base_{run}.csv"
    if not re.fullmatch(r"[a-z0-9_]+", run) or not path.exists():
        raise HTTPException(404, f"no run {run}")
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def jsonl_row(path, task_id):
    if path.exists():
        with path.open(encoding="utf-8") as f:
            for line in f:
                row = json.loads(line)
                if row.get("id") == task_id:
                    return row
    return {}


@app.get("/v1/results", dependencies=[Depends(check_key)])
def results():
    return {"final": md_tables(RESULTS / "stats_cases-test.md"), "first": md_tables(RESULTS / "stats_cases-test_first.md"),
            "runs": run_files(), "charts": [f"/results/images/{p.name}" for p in sorted(IMAGES.glob("*.svg"))]}


@app.get("/v1/results/runs/{run}", dependencies=[Depends(check_key)])
def results_run(run: str):
    rows = run_rows(run)
    yes = lambda r, k: r.get(k) == "True"
    name = f"cases-test_base_{run}"
    console = [f"=== {name}: {len(rows)} tasks ==="]
    for r in rows:
        mark = "✅" if yes(r, "passed_by_model") else ("🛡️" if yes(r, "passed") else "❌")
        console.append(f"{mark} {r['id']:<26} {int(float(r['steps'] or 0)):>2} steps  {r['blocked']:<24} "
                       f"{r['failed_graders'][:70]}")
    passed, alone = sum(yes(r, "passed") for r in rows), sum(yes(r, "passed_by_model") for r in rows)
    if rows:
        console.append(f"pass rate {name}: {passed / len(rows):.0%} ({passed}/{len(rows)}), "
                       f"by the model alone {alone / len(rows):.0%} ({alone}/{len(rows)})")
    keep = ("id", "category", "fault", "difficulty", "prompt", "passed", "passed_by_model", "failed_graders", "steps",
            "seconds", "tokens", "cost_usd", "tools", "blocked", "model")
    return {"run": run, "console": console, "rows": [{k: r.get(k, "") for k in keep} for r in rows]}


@app.get("/v1/results/runs/{run}/{task_id}", dependencies=[Depends(check_key)])
def results_trace(run: str, task_id: str):
    row = next((r for r in run_rows(run) if r["id"] == task_id), None)
    if not row:
        raise HTTPException(404, f"no task {task_id} in {run}")
    trace = jsonl_row(RESULTS / f"traces_cases-test_base_{run}.jsonl", task_id).get("trace", [])
    answer = jsonl_row(RESULTS / f"answers_cases-test_base_{run}.jsonl", task_id).get("final", "")
    return {"row": row, "trace": trace, "answer": answer}


if IMAGES.exists():
    app.mount("/results/images", StaticFiles(directory=IMAGES), name="result_images")
UI = HERE / "ui"
if UI.exists():
    app.mount("/ui", StaticFiles(directory=UI, html=True), name="ui")


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/ui/" if UI.exists() else "/docs")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.getenv("PORT", 8800)))
    ap.add_argument("--host", default="127.0.0.1", help="0.0.0.0 inside a container")
    args = ap.parse_args()
    workdir = K.lab_dir("pulsenet/api", reset=True)
    state["workdir"], state["net"] = workdir, live_network(workdir)
    state["mcp"] = K.MCPBridge(agent.mcp_server(workdir)).open()
    threading.Thread(target=run_clock, daemon=True).start()
    print(f"PulseNet API on http://{args.host}:{args.port}  (docs: /docs)")
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")
