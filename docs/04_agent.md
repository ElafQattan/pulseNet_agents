# 4. Agent

| File | Role |
|---|---|
| [`agentkit.py`](../agentkit.py) | course agent kit: agent loop with `permission`, `before_tool` and `after_tool` hooks, tool schemas from docstrings, chat call with cost ledger |
| [`agent.py`](../pulsenet/04_agent/agent.py) | the harness: prompt, tools, guards, budgets, memory, procedure checks; terminal `ask` and `chat` |
| [`AGENTS.md`](../pulsenet/04_agent/AGENTS.md) · [`PLAYBOOK.md`](../pulsenet/04_agent/PLAYBOOK.md) | the prompt |
| [`chat_models.py`](../pulsenet/04_agent/chat_models.py) | the models the chat offers and their request settings |

![PulseNet architecture](images/architecture.svg)

| Layer | Role |
|---|---|
| Engineer | asks in plain words, approves or rejects every change (terminal or dashboard) |
| Harness | prompt, context, guards, budgets, procedure checks, audit |
| Agent loop | tool-calling loop over OpenRouter |
| Tools | 13 network tools over MCP, knowledge search and tickets locally |
| Knowledge | runbooks, incident reports and standards, hybrid retrieval |
| Simulation | SQLite network with a moving clock |

## Prompt

| Part | Content |
|---|---|
| `AGENTS.md` | role, autonomy level L3, network map, closed-loop method (RB-10), answer shape, priority order, rules |
| `PLAYBOOK.md` | fault-to-action procedures, added in configurations `playbook` to `checks` |
| Chat style | the dashboard adds a short-answer style in the engineer's language (`api.CHAT_STYLE`); the evaluation prompt is unchanged |

Answer contract:

```text
Reply in this shape, short: **Root cause** · **Evidence** · **Impact** · **Fix** · **Approval needed**.
```

Several problems at once are ordered: services down or about to go down (battery, temperature), then lost protection
and peak overload, then security, then single assets. Among problems of the same kind, the central area comes first.

## One request, end to end

A real run: the engineer reports a congested 5G site, and the agent investigates, asks for approval, applies the change and verifies it.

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

## Models

| Chat key | Model |
|---|---|
| `haiku` | `anthropic/claude-haiku-5.5` |
| `glm` | `z-ai/glm-5.2` |
| `nano` | `openai/gpt-5.4-nano` |
| `qwen` | `qwen/qwen3.6-35b-a3b` |
| `free` | the free model in `AGENT_MODEL`, with fallbacks |

Thinking in the chat: `quick` gives 1,024 reasoning tokens, `deep` 4,000. Request settings are in
[evaluation](07_evaluation.md#settings-for-the-paper-runs).
