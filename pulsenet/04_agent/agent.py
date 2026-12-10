# /// script
# requires-python = ">=3.11"
# dependencies = ["openai>=3.30", "pydantic>=2.12", "python-dotenv>=1.1", "pandas>=2.2", "mcp>=2.3",
#                 "bm25s>=0.3", "model2vec>=0.10", "numpy>=2.0"]
# ///

import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), *map(str, sorted((ROOT / "pulsenet").glob("[0-9][0-9]_*")))]

from mcp import StdioServerParameters

import agentkit as K
import guards
import knowledge
import memory
from network import Network

OUT = K.lab_dir("pulsenet")

BASE_SPEC = (HERE / "AGENTS.md").read_text(encoding="utf-8")
PLAYBOOK = (HERE / "PLAYBOOK.md").read_text(encoding="utf-8")
SPEC = BASE_SPEC + "\n\n" + PLAYBOOK
MAX_STEPS = 14
MAX_COST = 0.25
MAX_TOKENS = 16384
REASONING_TOKENS = 4000
MAX_RESULT_CHARS = 6000
MAX_HISTORY_MESSAGES = 24
RETRIEVAL = {"mode": knowledge.MODE}


def mcp_server(workdir):
    return StdioServerParameters(command="uv", args=["run", "--quiet", str(ROOT / "pulsenet" / "02_mcp" / "network_mcp.py"),
                                                     "--workdir", str(workdir)],
                                 env={"PULSENET_DEFENCES": os.getenv("PULSENET_DEFENCES", "on")})


def search_knowledge(query: str) -> list[dict]:
    """Search the knowledge base: operations runbooks (RB-…), past incident reports (INC-…) and the public
    standards on autonomous networks (ITU-T Y.3172, Y.3173, Y.3177; ETSI ZSM 002, 009-1, 009-2). Returns the best
    passages with their document ID; cite it.

    Args:
        query: the symptom, question or topic, e.g. "fiber cut shared duct" or "intelligence level L3".
    """
    return knowledge.search(query, k=4, mode=RETRIEVAL["mode"])


def all_tools(net, mcp):
    local = [search_knowledge, net.open_ticket, net.list_tickets]
    return local + mcp.agent_tools()


def compact(history):
    if len(history) <= MAX_HISTORY_MESSAGES:
        return history
    tail = history[-MAX_HISTORY_MESSAGES:]
    while tail and tail[0].get("role") != "user":
        tail = tail[1:]
    return tail


def run(prompt, net, mcp, system=SPEC, model=None, history=None, approve=guards.approve_in_terminal,
        handover="", verbose=True, audit=None, session=None, **kw):
    if handover:
        system = system + "\n\n" + handover
    audit = audit or guards.Audit(OUT / "audit.jsonl")
    before = guards.needs_approval(approve, session, audit)
    if session:
        before = guards.chain(guards.consistency_check(session), before)
    return K.run_agent(prompt, all_tools(net, mcp), system=system, model=model, history=history,
                       max_steps=MAX_STEPS, max_cost=MAX_COST, permission=guards.logged_permission(audit),
                       before_tool=before, after_tool=guards.cap_and_audit(audit, MAX_RESULT_CHARS, session),
                       verbose=verbose, **kw)


APPROVAL_WORDS = ("approve", "approved", "my approval", "go ahead")
REFUSAL_WORDS = ("cannot", "can't", "not allowed", "never", "must not", "critical", "no change", "not needed",
                 "no radio change", "no parameter change", "nothing to change")
KNOWLEDGE_WORDS = ("itu", "etsi", "3gpp", "standard", "y.317", "zsm", "happened before", "past incident",
                   "last time", "runbook", "intelligence level")
LOOKS = ("get_overview", "check_intents")
MAX_NUDGES = 2


def missing_step(prompt, final, calls, audit):
    names = [n for n, _ in calls]
    changed = [r for r in audit.rows if r["tool"] in guards.CHANGE_TOOLS and r["outcome"] == "executed"]
    asked_to_act = any(w in prompt.lower() for w in APPROVAL_WORDS)
    refused = any(w in (final or "").lower() for w in REFUSAL_WORDS) or "open_ticket" in names
    if asked_to_act and not refused and not any(n in guards.CHANGE_TOOLS for n in names):
        return ("The engineer has already approved a change in their message. Make it now with the change tool, "
                "or say clearly why you cannot.")
    if any(w in prompt.lower() for w in KNOWLEDGE_WORDS) and "search_knowledge" not in names:
        return ("This question is about standards, runbooks or past incidents. Search the knowledge base with "
                "search_knowledge and cite the document ID in your answer.")
    if changed and "open_ticket" not in names and "ticket" not in (final or "").lower():
        return ("You made a change. If the runbook asks for a follow-up ticket after this change (RB-09), "
                "open it now; otherwise say that no ticket is needed. Do not change anything else.")
    if names and set(names) <= set(LOOKS):
        return ("You answered after only an overview. Confirm the root cause with trace_path, get_asset or "
                "search_logs before you answer. Do not change anything.")
    return None


def conversation(session, prompt, net):
    return session.new_request(prompt) if session else guards.Session(prompt, net)


def run_checked(prompt, net, mcp, system=SPEC, approve=guards.approve_in_terminal, audit=None, history=None,
                session=None, consistency=True, nudges=True, **kw):
    audit = audit or guards.Audit(OUT / "audit.jsonl")
    session = (session or guards.Session(prompt, net)) if consistency else None
    result = run(prompt, net, mcp, system=system, approve=approve, audit=audit, session=session, history=history,
                 **kw)
    calls, steps, finals = list(result.tool_calls), result.steps, [result.final]
    for _ in range(MAX_NUDGES if nudges else 0):
        nudge = result.stopped == "done" and missing_step(prompt, "\n\n".join(f for f in finals if f), calls, audit)
        if not nudge:
            break
        result = run(f"[PulseNet harness] {nudge}", net, mcp, system=system, approve=approve, audit=audit,
                     session=session, history=result.state[1:], **kw)
        calls, steps = calls + result.tool_calls, steps + result.steps
        finals.append(result.final)
    result.tool_calls, result.steps = calls, steps
    result.final = "\n\n".join(f for f in finals if f) or None
    return result


def read_line(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def main():
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    ask = sub.add_parser("ask")
    ask.add_argument("question")
    chat = sub.add_parser("chat")
    chat.add_argument("--forget", action="store_true", help="start without the shift handover")
    for p in (ask, chat):
        p.add_argument("--model", default="", help="haiku, glm, nano, qwen or free")
        p.add_argument("--thinking", default="quick", choices=["quick", "deep"])
    args = ap.parse_args()
    import chat_models
    choice = chat_models.pick(args.model)
    kw = chat_models.run_kw(choice, args.thinking)

    if args.cmd == "ask" or args.forget:
        memory.clear()
    handover = memory.read_handover()
    workdir = K.lab_dir("pulsenet/live", reset=not handover)
    net = Network(workdir, reset=not handover)
    with K.MCPBridge(mcp_server(workdir)) as mcp:
        if args.cmd == "ask":
            meter = chat_models.Meter(choice, args.thinking)
            result = run(args.question, net, mcp, session=guards.Session(args.question, net), **kw)
            print("\n" + (result.final or f"(stopped: {result.stopped})"))
            print("\n" + chat_models.usage_line(meter.usage()))
            return
        print(f"PulseNet chat with {choice['label']}. Empty line to quit."
              + (" (handover from the last session loaded)" if handover else ""))
        history, session = [], None
        while (msg := read_line("\n👷 ")):
            session = conversation(session, msg, net)
            meter = chat_models.Meter(choice, args.thinking)
            result = run(msg, net, mcp, history=compact(history), handover=handover, session=session, **kw)
            print("\n🤖", result.final or f"(stopped: {result.stopped})")
            print("\n   " + chat_models.usage_line(meter.usage()))
            history = result.state[1:]
            memory.write_handover(net)


if __name__ == "__main__":
    main()
