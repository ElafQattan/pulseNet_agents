# /// script
# requires-python = ">=3.11"
# dependencies = ["openai>=3.30", "pydantic>=2.12", "python-dotenv>=1.1", "pandas>=2.2", "mcp>=2.3",
#                 "bm25s>=0.3", "pystemmer>=2.2", "onnxruntime>=1.20", "tokenizers>=0.20",
#                 "huggingface-hub>=1.0", "numpy>=2.0"]
# ///

import argparse
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), *map(str, sorted(ROOT.glob("[0-9][0-9]_*")))]

from mcp import StdioServerParameters

import agentkit as K
import guards
import knowledge
import memory
from network import Network, ToolError

OUT = K.lab_dir("pulsenet")

SPEC = (HERE / "AGENTS.md").read_text(encoding="utf-8")
MAX_STEPS = 20
MAX_COST = 0.25
MAX_TOKENS = 16384
REASONING_TOKENS = 4000
MAX_RESULT_CHARS = 6000
MAX_HISTORY_MESSAGES = 24
RETRIEVAL = {"mode": knowledge.MODE}


def mcp_server(workdir):
    return StdioServerParameters(command="uv", args=["run", "--quiet", str(ROOT / "02_mcp" / "network_mcp.py"),
                                                     "--workdir", str(workdir)],
                                 env={"PULSENET_DEFENCES": os.getenv("PULSENET_DEFENCES", "on")})


def search_knowledge(query: str, kind: Literal["runbook", "incident", "standard"] | None = None) -> list[dict]:
    """Search the knowledge base: operations runbooks (RB-…), reports of real telecom outages (INC-…) and the
    standards and guidelines they cite (ITU-T, 3GPP, IETF RFCs, GSMA, NIST, OWASP). Returns the best passages with
    their document ID, section and source; cite them.

    Args:
        query: the symptoms or the question, e.g. "two links lost signal in the same minute".
        kind: only runbooks, only incident reports or only standards (default: all).
    """
    if kind not in (None, *knowledge.KINDS.values()):
        raise ToolError(f"kind must be runbook, incident or standard, not {kind!r}; leave it out to search all.")
    return knowledge.search(query, k=4, mode=RETRIEVAL["mode"], kind=kind)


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
    session = session or guards.Session(prompt)
    return K.run_agent(prompt, all_tools(net, mcp), system=system, model=model, history=history,
                       max_steps=MAX_STEPS, max_cost=MAX_COST, permission=guards.logged_permission(audit, net),
                       before_tool=guards.needs_approval(approve, session, audit, net),
                       after_tool=guards.cap_and_audit(audit, MAX_RESULT_CHARS, session, net), verbose=verbose, **kw)


def conversation(session, prompt, net):
    return session.new_request(prompt) if session else guards.Session(prompt)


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
        p.add_argument("--model", default="", help="haiku, luna or free")
        p.add_argument("--thinking", default="quick", choices=["quick", "deep"])
    args = ap.parse_args()
    import chat_models
    choice = chat_models.pick(args.model)
    kw = chat_models.run_kw(choice, args.thinking)

    if args.cmd == "ask" or args.forget:
        memory.clear()
    handover = memory.read_handover()
    workdir = K.lab_dir("pulsenet/live", reset=not handover)
    now = datetime.now(timezone(timedelta(hours=3))).replace(tzinfo=None)
    net = Network(workdir, reset=not handover, start=now, seed=20_000 + int(now.timestamp()) // 60 % 10_000, live=True)
    with K.MCPBridge(mcp_server(workdir)) as mcp:
        if args.cmd == "ask":
            meter = chat_models.Meter(choice, args.thinking)
            result = run(args.question, net, mcp, session=guards.Session(args.question), **kw)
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
