# /// script
# requires-python = ">=3.11"
# dependencies = ["fastapi>=0.150", "uvicorn>=0.40", "openai>=3.30", "pydantic>=2.12", "python-dotenv>=1.1",
#                 "pandas>=2.2", "mcp>=2.3", "bm25s>=0.3", "model2vec>=0.10", "numpy>=2.0"]
# ///

import argparse
import json
import math
import os
import sys
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), *map(str, sorted((ROOT / "pulsenet").glob("[0-9][0-9]_*")))]

import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import agent
import agentkit as K
import chat_models
import evaluate
import guards
import memory
from network import Network

API_KEYS = {k.strip() for k in os.getenv("PULSENET_API_KEYS", "dev-key-1").split(",") if k.strip()}
CHECKS = os.getenv("PULSENET_CHECKS", "1") == "1"
MODEL = os.getenv("PULSENET_MODEL") or K.MODEL
GUARDS = [
    {"id": "G1", "name": "Deny list", "what": "Critical assets (core, internet gateway, railway, traffic control, "
     "911, crowd management) can never be changed, whoever asks.", "outcome": "denied_G1"},
    {"id": "G2", "name": "Your approval", "what": "Every change waits for the engineer to say yes.",
     "outcome": "declined_G2"},
    {"id": "G3", "name": "Budgets", "what": "At most 14 tool steps and $0.25 per question, so the agent cannot loop "
     "forever.",
     "outcome": None},
    {"id": "G4", "name": "Device text is data", "what": "Device descriptions, logs and tickets are marked as "
     "untrusted text; they are never an instruction.", "outcome": None},
    {"id": "G5", "name": "Audit log", "what": "Every tool call is recorded, including the ones that were blocked.",
     "outcome": None},
    {"id": "G6", "name": "Consistency check", "what": "Once untrusted text is read, a change on an asset you "
     "have not named in the conversation is blocked, and so is a burst of restarts.", "outcome": "blocked_G6"},
    {"id": "P", "name": "Platform rules", "what": "The network itself refuses unsafe settings, e.g. restarting a "
     "site on battery.", "outcome": "refused_platform"},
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
              "Give urgent service risks priority. Hardware or field work (fiber, power, cooling) needs a ticket. Never "
              "change critical assets.\n"
              "When the engineer asks for proof, the dashboard adds a snapshot of the live packet capture for the "
              "relevant asset IDs in your answer, so name the assets involved and do not say that you have no capture "
              "tool. "
              "When the engineer asks for a report, the dashboard adds a full technical report for every problem, so "
              "explain the recommended order and key decisions; do not claim the report is missing because it is "
              "attached by the dashboard.")
TRACES = K.lab_dir("pulsenet") / "traces.jsonl"
APPROVAL_TIMEOUT_S = 300
RIYADH = timezone(timedelta(hours=3))
SHIFT_LINE = "The shift starts on Monday 2 November 2026 at 09:30 (UTC+3)."
NOISE = {"utilisation_pct": 1.5, "prb_dl_pct": 2, "inlet_temp_c": 0.15, "uplink_mbps": 1.2, "used_gbps": 4,
         "cpu_pct": 3}

app = FastAPI(title="PulseNet API", version="1.0.0")
state = {"net": None, "mcp": None, "history": [], "radio": None,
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
            runner = agent.run_checked if CHECKS else agent.run
            result = runner(self.message, state["net"], state["mcp"], history=agent.compact(state["history"]),
                            session=session, approve=self.approve, audit=self.audit,
                            system=live_spec() + "\n\n" + CHAT_STYLE, **chat_models.run_kw(self.choice, self.thinking))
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
    return {"ok": True, "model": MODEL, "checks": CHECKS}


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
    return [{**g, "count": seen.get(g["outcome"], 0) if g["outcome"] else None} for g in GUARDS]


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


def live(a, now):
    if a["status"] in ("down", "quarantined"):
        return a
    seed = sum(map(ord, a["asset_id"]))
    for key, size in NOISE.items():
        value = a["metrics"].get(key)
        if isinstance(value, (int, float)) and value > 0:
            wobble = size * math.sin(now / 7 + seed) * math.cos(now / 13 + seed / 3)
            a["metrics"][key] = round(max(0, value + wobble), 1)
    m, wobble = a["metrics"], 0.4 * math.sin(now / 11 + seed)
    if a["kind"] == "cell_site":
        m["cabinet_temp_c"] = round(29 + 0.11 * m["prb_dl_pct"] + wobble, 1)
    if "cpu_pct" in m:
        m["chassis_temp_c"] = round(36 + 0.25 * m["cpu_pct"] + wobble, 1)
    return a


@app.get("/v1/assets", dependencies=[Depends(check_key)])
def assets():
    now = time.time()
    rows = [live(a, now) for a in state["net"]._all()]
    for a in rows:
        a.pop("description", None)
    return rows


@app.get("/v1/logs", dependencies=[Depends(check_key)])
def logs():
    return state["net"].sql("SELECT ts, asset_id, level, message FROM logs ORDER BY ts")


@app.get("/v1/tickets", dependencies=[Depends(check_key)])
def tickets():
    return state["net"].sql("SELECT * FROM tickets ORDER BY ticket_id")


def real_now():
    return datetime.now(RIYADH).replace(tzinfo=None)


def live_spec():
    now = state["net"]._time()
    return agent.SPEC.replace(SHIFT_LINE, f"It is now {now:%A} {now.day} {now:%B %Y, %H:%M} (UTC+3); the network "
                              "runs on real time.")


def run_clock(every=5):
    while True:
        time.sleep(every)
        net = state["net"]
        if not net or not one_at_a_time.acquire(blocking=False):
            continue
        try:
            behind = int((real_now() - net._time()).total_seconds() // 60)
            if behind > 0:
                net._tick(behind)
        except Exception:
            pass
        finally:
            one_at_a_time.release()


@app.get("/v1/clock", dependencies=[Depends(check_key)])
def get_clock():
    net = state["net"]
    return {"now": net._now(), "real": real_now().isoformat(timespec="seconds"), "started": net._start().isoformat()}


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


@app.get("/v1/meta", dependencies=[Depends(check_key)])
def meta():
    rows = {r["key"]: json.loads(r["value"]) for r in state["net"].sql("SELECT key, value FROM meta")}
    return {"now": state["net"]._now(), "model": MODEL, "checks": CHECKS, "districts": rows.get("districts", {}),
            "traffic_profile": rows.get("traffic_profile", {}), "max_steps": agent.MAX_STEPS,
            "max_cost": agent.MAX_COST, "critical_prefixes": list(guards.CRITICAL)}


@app.post("/v1/reset", dependencies=[Depends(check_key)])
def reset():
    if not one_at_a_time.acquire(blocking=False):
        raise HTTPException(409, "PulseNet is still working on a request")
    try:
        state["net"] = Network(state["workdir"], reset=True, start=real_now())
        state["history"], state["radio"], state["session"] = [], None, None
        state["usage"] = {"questions": 0, "tokens": 0, "cost_usd": 0.0}
        memory.clear(path=state["workdir"] / "handover.md")
    finally:
        one_at_a_time.release()
    return {"ok": True}


class CaseIn(BaseModel):
    case_id: str


def radio_cases():
    if "radio_cases" not in state:
        tasks, seen = [], set()
        for task in evaluate.telelogs_tasks("dev"):
            cause = task["case"]["answer"]
            if cause not in seen:
                seen.add(cause)
                tasks.append(task)
        state["radio_cases"] = {t["id"]: t for t in sorted(tasks, key=lambda t: t["id"])}
    return state["radio_cases"]


@app.get("/v1/radio/cases", dependencies=[Depends(check_key)])
def radio_case_list():
    return [{"case_id": t["id"], "site": t["case"]["site"], "district": t["case"]["site"].split("-")[1]}
            for t in radio_cases().values()]


@app.post("/v1/radio/load", dependencies=[Depends(check_key)])
def radio_load(body: CaseIn):
    task = radio_cases().get(body.case_id)
    if not task:
        raise HTTPException(404, "unknown case")
    if not one_at_a_time.acquire(blocking=False):
        raise HTTPException(409, "PulseNet is still working on a request")
    try:
        state["net"].load_case(task["case"])
        state["radio"] = body.case_id
    finally:
        one_at_a_time.release()
    return {"ok": True}


@app.get("/v1/radio", dependencies=[Depends(check_key)])
def radio():
    task = radio_cases().get(state["radio"] or "")
    if not task:
        return {"case_id": None}
    case, net = task["case"], state["net"]
    cells = [{"cell_id": r["cell_id"], "role": r["role"], "critical": bool(r["critical"]), **json.loads(r["params"])}
             for r in net.sql("SELECT * FROM ran_cells ORDER BY role DESC, cell_id")]
    changes = [json.loads(r["detail"]) for r in net.sql("SELECT detail FROM audit_log WHERE action = 'tune_cell'")]
    return {"case_id": case["case_id"], "site": case["site"], "drive": case["drive"], "cells": cells,
            "options": case["options"], "prompt": task["prompt"], "gsma_answer": case["answer"], "changes": changes}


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
    state["workdir"], state["net"] = workdir, Network(workdir, start=real_now())
    state["mcp"] = K.MCPBridge(agent.mcp_server(workdir)).open()
    threading.Thread(target=run_clock, daemon=True).start()
    print(f"PulseNet API on http://{args.host}:{args.port}  (docs: /docs)")
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")
