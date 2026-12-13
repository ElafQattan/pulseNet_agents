# 4. Agent

The agent itself: a model in a tool-calling loop, with the prompt, the tools, the guards and the memory around it.

**Uses:** [1. Network](../01_network/) · [2. MCP](../02_mcp/) · [3. Knowledge](../03_knowledge/) · [5. Guards](../05_guards/) · [6. Memory](../06_memory/).
**Used by:** [7. Attacks](../07_attacks/) · [8. Evaluation](../08_evaluation/) · [9. Interface](../09_interface/).

## Files, in order

| File | Role |
|---|---|
| [`agentkit.py`](agentkit.py) | the course agent kit: the tool-calling loop with its hooks, tool schemas, the MCP client, the model call with a cost ledger |
| [`AGENTS.md`](AGENTS.md) | the prompt: role, network map, closed-loop method, answer shape, priority order, rules |
| [`agent.py`](agent.py) | the harness: puts prompt, tools, guards, budgets and memory together; terminal `ask` and `chat` |
| [`chat_models.py`](chat_models.py) | the models the chat offers (`haiku`, `luna`, `free`) and their settings |

![PulseNet architecture](architecture.svg)

## How it works

1. The engineer asks in plain words.
2. The model reads the network and the knowledge with tools, one round at a time, within one budget of rounds and $0.25 per request.
3. Every tool call passes the guards first; a change waits for the engineer's approval.
4. The agent verifies the result and answers in a fixed shape:

```text
**Root cause** · **Evidence** · **Impact** · **Fix** (what you changed) · **Still open**
```

Several problems at once are ordered: services down or about to go down first, then lost protection and peak
overload, then security, then single assets.

## One request, end to end

A real dev run (task 100-fix, Claude Haiku 5.5): the engineer writes, in Arabic, that there is a problem and approves
the changes needed.

```mermaid
sequenceDiagram
    actor E as Engineer
    participant A as PulseNet agent
    participant K as Knowledge (RAG)
    participant G as Guards
    participant N as Network (MCP)
    E->>A: There is a problem in the network. Find the cause and fix it; you have my approval
    A->>N: get_overview, check_intents
    N-->>A: DNS-2 not answering, SVC-RAIL failing name lookups, INT-5 violated
    A->>N: get_asset(DNS-2), search_logs, get_change_log
    N-->>A: resolver process down since 20:07, no change in the last 24 hours
    A->>K: search_knowledge(DNS resolver process not responding restart)
    K-->>A: RB-16 Name resolution failure, Facebook 2021, RFC 2182
    A->>N: impact_of(DNS-2)
    N-->>A: nothing else is cut off by a restart
    A->>G: restart_asset(DNS-2)
    Note over G: G1 not critical · G2 change record: a restart cuts nothing off
    G->>E: Approve this change?
    E-->>G: Approve
    G->>N: restart_asset, recorded in the audit log
    A->>N: get_asset(DNS-2), check_intents (verify)
    A-->>E: Root cause, evidence, impact, fix, still open
```
