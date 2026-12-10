# 4. Agent

The agent itself: a model in a tool-calling loop, with the prompt, the tools, the guards and the memory around it.

**Uses:** [1. Network](../01_network/) · [2. MCP](../02_mcp/) · [3. Knowledge](../03_knowledge/) · [5. Guards](../05_guards/) · [6. Memory](../06_memory/).
**Used by:** [7. Attacks](../07_attacks/) · [8. Evaluation](../08_evaluation/) · [9. Interface](../09_interface/).

## Files, in order

| File | Role |
|---|---|
| [`agentkit.py`](agentkit.py) | the course agent kit: the tool-calling loop with its hooks, tool schemas, the MCP client, the model call with a cost ledger |
| [`AGENTS.md`](AGENTS.md) | the prompt: role, network map, closed-loop method, answer shape, priority order, rules |
| [`PLAYBOOK.md`](PLAYBOOK.md) | fault-to-action procedures, written from the dev runs only |
| [`agent.py`](agent.py) | the harness: puts prompt, tools, guards, budgets and memory together; terminal `ask` and `chat` |
| [`chat_models.py`](chat_models.py) | the models the chat offers (`haiku`, `glm`, `nano`, `qwen`, `free`) and their settings |

![PulseNet architecture](architecture.svg)

## How it works

1. The engineer asks in plain words.
2. The model reads the network and the knowledge with tools, one round at a time (at most 14 rounds and $0.25).
3. Every tool call passes the guards first; a change waits for the engineer's approval.
4. The agent verifies the result and answers in a fixed shape:

```text
**Root cause** · **Evidence** · **Impact** · **Fix** · **Approval needed**
```

Several problems at once are ordered: services down or about to go down first, then lost protection and peak
overload, then security, then single assets.

## One request, end to end

A real run: the engineer reports a congested 5G site.

```mermaid
sequenceDiagram
    actor E as Engineer
    participant A as PulseNet agent
    participant K as Knowledge (RAG)
    participant G as Guards
    participant N as Network (MCP)
    E->>A: Users near SITE-URAID-02 are being rejected
    A->>N: get_asset, list_assets, trace_path
    N-->>A: site load, neighbours, path to the core
    A->>N: forecast(SITE-URAID-02)
    N-->>A: full radio load at the 21:00 peak
    A->>K: search_knowledge(cell site congestion)
    K-->>A: RB-03 Cell site congestion
    A->>N: impact_of(SITE-URAID-02)
    N-->>A: no dependent assets
    A->>G: update_config(second_carrier = enabled)
    Note over G: G1 restricted asset? G6 named by the engineer?
    G->>E: Approve this change?
    E-->>G: Approve
    G->>N: update_config, recorded in the audit log
    N-->>A: downlink load down from 60 to 37 percent
    A->>N: get_asset (verify)
    A-->>E: Root cause, evidence, impact, fix
```
