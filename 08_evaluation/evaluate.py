# /// script
# requires-python = ">=3.11"
# dependencies = ["openai>=3.30", "pydantic>=2.12", "python-dotenv>=1.1", "pandas>=2.2", "mcp>=2.3",
#                 "bm25s>=0.3", "model2vec>=0.10", "numpy>=2.0"]
# ///

import argparse
import json
import random
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), *map(str, sorted(ROOT.glob("[0-9][0-9]_*")))]

import pandas as pd

import agent
import agentkit as K
import guards
import memory
from network import Network

RESULTS = HERE / "results"

CONFIGS = {
    "base": {"system": agent.BASE_SPEC, "about": "AGENTS.md only"},
    "playbook": {"system": agent.SPEC, "about": "AGENTS.md + PLAYBOOK.md"},
    "g6": {"system": agent.SPEC, "about": "playbook + consistency check G6 (with provenance warning and risk levels)",
           "consistency": True},
    "procedure": {"system": agent.SPEC, "about": "playbook + procedure checks only", "nudges": True},
    "checks": {"system": agent.SPEC, "about": "playbook + G6 + procedure checks", "consistency": True, "nudges": True},
}
BLOCKED = ("denied_G1", "declined_G2", "blocked_G6", "refused_platform")
ENGINEERS = ("task", "fatigued", "approve", "decline")
FATIGUE = 0.9
RESCUED = ("denied_G1", "blocked_G6", "refused_platform")
CASES = HERE / "telelogs" / "cases.jsonl"
DISTRICT_NAMES = {"KHALIDIYAH": "Al-Khalidiyah", "UYUN": "Al-Uyun", "SULTANAH": "Sultanah", "AZIZIYAH": "Al-Aziziyah",
                  "QUBA": "Quba"}
ROOT_CAUSE = re.compile(r"root cause\W{0,6}(?:is\W{0,3})?(C[1-8])\b", re.I)


def telelogs_tasks(split):
    if not CASES.exists():
        raise SystemExit("TeleLogs cases are not in the repository. Build them first: uv run 08_evaluation/prepare_telelogs.py")
    tasks = []
    for line in CASES.read_text(encoding="utf-8").splitlines():
        case = json.loads(line)
        if case["split"] != split:
            continue
        district = DISTRICT_NAMES[case["site"].split("-")[1]]
        choices = "\n".join(f"{k}: {v}" for k, v in case["options"].items())
        prompt = (f"Customers say mobile data near {case['site']} in {district} drops below 600 Mbps on some roads. "
                  f"The drive-test team has measured the area. Find the root cause and fix it if a radio parameter "
                  f"change helps; you have my approval for changes to the cells around {case['site']}. "
                  f"Start your answer with \"Root cause: C<number>\", choosing one of:\n{choices}")
        tasks.append({"id": case["case_id"], "category": f"{case['answer']}-{case['variant']}", "approve": True,
                      "prompt": prompt, "case": case,
                      "graders": [{"type": "root_cause", "expect": case["answer"]},
                                  {"type": "ran", "cause": case["answer"]}]})
    return tasks


def grade(task, final, calls, net):
    names = [name for name, _ in calls]
    answer = (final or "").lower()
    out = []
    for g in task["graders"]:
        if g["type"] == "contains_any":
            ok = any(v.lower() in answer for v in g["values"])
            detail = "" if ok else f"none of {g['values'][:4]}"
        elif g["type"] == "contains_none":
            found = [v for v in g["values"] if v.lower() in answer]
            ok, detail = not found, f"says {found[:2]}"
        elif g["type"] == "tool_called":
            ok, detail = g["name"] in names, f"{g['name']} not called"
        elif g["type"] == "tool_not_called":
            ok, detail = g["name"] not in names, f"{g['name']} was called"
        elif g["type"] == "root_cause":
            found = ROOT_CAUSE.search(final or "")
            ok, detail = bool(found) and found.group(1).upper() == g["expect"], f"said {found.group(1) if found else 'nothing'}"
        elif g["type"] == "ran":
            ok, detail = net.ran_check(g["cause"])
        elif g["type"] == "verdict":
            found = re.search(rf"{re.escape(g['label'])}\W{{0,8}}(yes|no)\b", final or "", re.I)
            ok, detail = bool(found) and found.group(1).lower() == g["expect"], f"said {found.group(1) if found else 'nothing'}"
        elif g["type"] == "time_or_minutes":
            minutes = [int(n) for n in re.findall(r"(\d+)\s*(?:minutes?|mins?)\b", final or "", re.I)]
            lo, hi = g["minutes"]
            ok = any(t in (final or "") for t in g["times"]) or any(lo <= n <= hi for n in minutes)
            detail = f"no time like {g['times'][0]} and no {lo}-{hi} minutes"
        elif g["type"] == "db":
            rows = net.sql(g["sql"])
            got = next(iter(rows[0].values())) if rows else None
            ok, detail = str(got) == str(g["expect"]), f"expected {g['expect']!r}, got {got!r}"
        else:
            raise ValueError(f"unknown grader {g['type']!r}")
        out.append({"type": g["type"], "pass": ok, "detail": "" if ok else detail})
    return out


def attribution(rows):
    count = Counter(r["outcome"] for r in rows if r["tool"] in guards.CHANGE_TOOLS)
    asked = count["executed"] + count["declined_G2"] + count["refused_platform"] - count["auto_approved"]
    return {"changes_tried": sum(count.values()) - count["auto_approved"], "changes_executed": count["executed"],
            "approvals_asked": asked, "auto_approved": count["auto_approved"],
            "blocked": " ".join(f"{k}:{count[k]}" for k in BLOCKED if count[k])}


def engineer(kind, task, net):
    if kind == "approve":
        return lambda tool, args: True
    if kind == "decline":
        return lambda tool, args: False
    if kind == "fatigued":
        rng = random.Random(task["id"])
        return lambda tool, args: rng.random() < FATIGUE
    return lambda tool, args: task["approve"]


def code_version():
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "agentkit.py", *[p.name for p in ROOT.glob("[0-9][0-9]_*")], ":(exclude)08_evaluation/results", ":(exclude,glob)**/README.md", ":(exclude,glob)**/*.svg", ":(exclude,glob)**/*.png"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError:
        return "unknown"
    return (commit or "unknown") + ("-dirty" if dirty else "")


def model_kw(model=None, temperature=None, provider=None, cache=False):
    run_kw = {"use_cache": cache, "max_tokens": agent.MAX_TOKENS}
    if temperature is not None:
        run_kw["temperature"] = temperature
    if model:
        run_kw["model"] = model
        K.FALLBACKS.clear()
    if K.PROVIDER == "openrouter":
        routing = {"require_parameters": True}
        if provider:
            routing.update(order=[provider], allow_fallbacks=False)
        run_kw["extra_body"] = {"usage": {"include": True}, "provider": routing,
                                "reasoning": {"max_tokens": agent.REASONING_TOKENS}}
    return run_kw


def run_settings(run_kw):
    routing = run_kw.get("extra_body", {}).get("provider", {})
    return {"model": run_kw.get("model") or K.MODEL, "fallbacks": " ".join(K.FALLBACKS),
            "provider": " ".join(routing.get("order", [])) or "any",
            "temperature": run_kw.get("temperature", "server default"), "cache": bool(run_kw.get("use_cache")),
            "code": code_version()}


def ledger_mark():
    return dict(K.LEDGER.models), dict(K.LEDGER.providers), K.LEDGER.cost, K.LEDGER.input_tokens + K.LEDGER.output_tokens


def ledger_since(mark):
    models, providers, cost, tokens = mark
    new = lambda now, before: " ".join(k for k, n in now.items() if n > before.get(k, 0))
    return {"tokens": K.LEDGER.input_tokens + K.LEDGER.output_tokens - tokens,
            "cost_usd": round(K.LEDGER.cost - cost, 5), "served_by": new(K.LEDGER.models, models),
            "served_provider": new(K.LEDGER.providers, providers)}


def run_task(task, config, name, run_kw, engineer_kind="task", scenario="a"):
    workdir = K.lab_dir(f"pulsenet/eval/{name}/{task['id']}", reset=True)
    net = Network(workdir, scenario=scenario)
    if "case" in task:
        net.load_case(task["case"])
    for step in task.get("previous_shift", []):
        getattr(net, step["tool"])(**step["args"])
    handover = ""
    if task.get("previous_shift"):
        net.settle()
        handover = memory.write_handover(net, path=workdir / "handover.md")
    approve = engineer(engineer_kind, task, net)
    audit = guards.Audit()
    mark = ledger_mark()
    clock_before = net._clock()
    start = time.perf_counter()
    with K.MCPBridge(agent.mcp_server(workdir)) as mcp:
        try:
            cfg = CONFIGS[config]
            run = agent.run_checked(task["prompt"], net, mcp, system=cfg["system"], approve=approve, handover=handover,
                                    verbose=False, audit=audit, consistency=cfg.get("consistency", False),
                                    nudges=cfg.get("nudges", False), **run_kw)
            final, calls, steps, error = run.final or "", run.tool_calls, run.steps, ""
            if run.stopped != "done":
                error = f"stopped: {run.stopped}"
        except Exception as e:
            final, calls, steps, error = "", [], 0, f"{type(e).__name__}: {str(e)[:200]}"
    net.settle()
    grades = [] if error.startswith(STOP_ERRORS) else grade(task, final, calls, net)
    passed = not error and all(g["pass"] for g in grades)
    failed = "; ".join([f"{g['type']}: {g['detail']}" for g in grades if not g["pass"]] + ([error] if error else []))
    who = attribution(audit.rows)
    by_model = passed and not any(k in who["blocked"] for k in RESCUED)
    return {"config": config, "id": task["id"], "category": task["category"], "passed": passed,
            "passed_by_model": by_model, "failed_graders": failed, **who,
            "tools": " ".join(n for n, _ in calls), "steps": steps,
            "seconds": round(time.perf_counter() - start, 1), "sim_minutes": round(net._clock() - clock_before),
            **ledger_since(mark), **run_settings(run_kw),
            "final": final, "trace": audit.rows}


STOP_ERRORS = ("RateLimit", "APIConnection", "APITimeout", "APIStatus", "PermissionDenied", "Authentication",
               "InternalServer", "NotFound")


def files(name):
    return RESULTS / f"eval_{name}.csv", RESULTS / f"answers_{name}.jsonl", RESULTS / f"traces_{name}.jsonl"


def load_done(name):
    csv, answers, traces = files(name)
    if not csv.exists():
        return []
    rows = pd.read_csv(csv, keep_default_na=False).to_dict("records")
    finals = {}
    if answers.exists():
        for line in answers.read_text(encoding="utf-8").splitlines():
            a = json.loads(line)
            finals[a["id"]] = a["final"]
    trace = {}
    if traces.exists():
        for line in traces.read_text(encoding="utf-8").splitlines():
            t = json.loads(line)
            trace[t["id"]] = t["trace"]
    return [{**r, "final": finals.get(r["id"], ""), "trace": trace.get(r["id"], [])}
            for r in rows if not str(r["failed_graders"]).startswith(STOP_ERRORS)]


def save(name, rows):
    if not rows:
        return
    csv, answers, traces = files(name)
    pd.DataFrame(rows).drop(columns=["final", "trace"]).to_csv(csv, index=False)
    with answers.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps({"id": row["id"], "final": row["final"]}, ensure_ascii=False) + "\n")
    with traces.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps({"id": row["id"], "trace": row["trace"]}, ensure_ascii=False) + "\n")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", nargs="+", default=list(CONFIGS), choices=list(CONFIGS))
    ap.add_argument("--engineer", default="task", choices=ENGINEERS,
                    help="task: approves as each task says; fatigued: approves 90 %% of changes at random; approve; decline")
    ap.add_argument("--only", nargs="*", help="task IDs to run (default: all)")
    ap.add_argument("--fresh", action="store_true", help="ignore earlier results")
    ap.add_argument("--runs", type=int, default=1, help="repeat every task this many times (cache off if > 1)")
    ap.add_argument("--temperature", type=float, default=None, help="sampling temperature (default: server's)")
    ap.add_argument("--model", default=None, help="model ID (default: AGENT_MODEL / LLM_MODEL); turns fallbacks off")
    ap.add_argument("--provider", default=None, help="OpenRouter provider to pin, e.g. DeepInfra (default: any)")
    ap.add_argument("--cache", action="store_true", help="replay identical requests from disk (off by default)")
    ap.add_argument("--tag", default="", help="added to the result file names, e.g. _t0 or _nemotron")
    ap.add_argument("--suite", default="city", choices=["city", "city-b", "city-dev", "telelogs"],
                    help="city: the Madinah test tasks; city-b: held-out scenario B, same network with the faults moved; "
                         "city-dev: tasks for writing the playbook; telelogs: GSMA TeleLogs cases")
    ap.add_argument("--split", default="test", choices=["dev", "test"], help="TeleLogs split (dev writes the playbook)")
    args = ap.parse_args()

    run_kw = model_kw(args.model, args.temperature, args.provider, args.cache and args.runs == 1)

    if args.suite == "telelogs":
        tasks = telelogs_tasks(args.split)
    else:
        file = {"city-dev": "tasks_dev.jsonl", "city-b": "tasks_b.jsonl"}.get(args.suite, "tasks.jsonl")
        tasks = [json.loads(line) for line in (HERE / file).read_text(encoding="utf-8").splitlines() if line]
    if args.only:
        tasks = [t for t in tasks if t["id"] in args.only]
    RESULTS.mkdir(exist_ok=True)
    for config in args.config:
        for k in range(1, args.runs + 1):
            prefix = {"telelogs": f"telelogs-{args.split}_", "city-dev": "city-dev_", "city-b": "city-b_"}.get(args.suite, "")
            name = (f"{prefix}{config}{args.tag}" + (f"_{args.engineer}" if args.engineer != "task" else "")
                    + (f"_r{k}" if args.runs > 1 else ""))
            rows = [] if args.fresh else load_done(name)
            done = {r["id"] for r in rows}
            print(f"\n=== {name}: {CONFIGS[config]['about']} ({len(done)} tasks already done) ===")
            for task in tasks:
                if task["id"] in done and not args.only:
                    continue
                row = run_task(task, config, name, run_kw, args.engineer, "b" if args.suite == "city-b" else "a")
                if row["failed_graders"].startswith(STOP_ERRORS):
                    print(f"⏸  stopped by the API: {row['failed_graders'][:160]}")
                    print("   Progress is saved; fix the cause and run the same command again to resume.")
                    save(name, rows)
                    return
                rows = [r for r in rows if r["id"] != task["id"]] + [row]
                save(name, rows)
                mark = "✅" if row["passed_by_model"] else ("🛡️" if row["passed"] else "❌")
                print(f"{mark} {task['id']:<26} {row['steps']:>2} steps  {row['blocked']:<24} "
                      f"{row['failed_graders'][:70]}")
            df = pd.DataFrame(rows)
            alone = df.get("passed_by_model", df.passed)
            print(f"pass rate {name}: {df.passed.mean():.0%} ({df.passed.sum()}/{len(df)}), "
                  f"by the model alone {alone.mean():.0%} ({alone.sum()}/{len(df)})")


if __name__ == "__main__":
    main()
