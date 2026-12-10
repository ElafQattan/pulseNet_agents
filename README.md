# PulseNet

**An approval-gated LLM agent for operating a simulated metropolitan network.**

PulseNet helps an engineer investigate network alarms, assess operational risk, and propose changes in a simulated Madinah metro network. It combines an LLM agent with network tools, operational documents, and code-enforced safety checks. The engineer approves proposed changes before they are applied.

> **Scope:** PulseNet runs only against a simulation and synthetic 5G data. It is not connected to a live operator network.

[Live demo](https://pulsenet-093g.onrender.com) · [Architecture](docs/architecture.md) · [Evaluation](docs/evaluation.md)

![PulseNet dashboard on Render](docs/images/demo_live.png)

## How it works

PulseNet follows a simple operational loop:

1. **Monitor** alarms and operator goals.
2. **Investigate** by correlating faults with network paths, logs, and asset status.
3. **Assess** likely impact using forecasts, runbooks, incident reports, and standards.
4. **Propose** an action and request engineer approval before making a change.
5. **Verify** the simulated network state after an approved action.

The simulation includes 76 assets and scenarios involving fiber cuts, congested 5G sites, battery-powered sites, cooling failures, compromised gateways, and disrupted protected paths.

One request from start to finish, taken from a real run (an engineer reports a congested 5G site):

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

## Safety and limitations

The model is not treated as the security boundary. Code and the simulated platform enforce the restrictions that must always hold:

| Control | What it does | Enforced by |
|---|---|---|
| **G1** Restricted assets | denies any change to core routers, internet gateways, rail, traffic, emergency and crowd-management systems, approved or not | code, in the permission hook and again inside the tool |
| **G2** Approval | every change (configuration, restart, radio tuning) waits for the engineer, with a warning if it was proposed after reading device text | code |
| **G3** Budgets | 14 tool rounds and $0.25 per request; tool results capped at 6,000 characters | code |
| **G4** Device text tagging | descriptions, log lines and ticket summaries are wrapped in `<device_text>` tags and treated as data | prompt (relies on the model) |
| **G5** Audit log | every call is recorded with its outcome, blocked calls included | code |
| **G6** Consistency check | after device text is read, changes are limited to assets the engineer named, and at most two restarts per request | code |
| Platform rules | the simulation rejects unsafe operations, such as restarting a battery-powered site | simulation |

These controls reduce risk in the simulation; they do not establish that the agent is safe for use on a production network. See [`guards.py`](pulsenet/guards.py) and [`AGENTS.md`](pulsenet/AGENTS.md) for implementation details and operating policy.

## Technical overview

| Component | Purpose |
|---|---|
| [`pulsenet/agent.py`](pulsenet/agent.py) | Agent loop, model routing, tool orchestration, budgets, memory, and approval hooks |
| [`pulsenet/network_mcp.py`](pulsenet/network_mcp.py) | MCP server exposing network operations |
| [`pulsenet/guards.py`](pulsenet/guards.py) | Approval handling, restricted-asset checks, G6 consistency checks, result limits, and audit logging |
| [`pulsenet/knowledge.py`](pulsenet/knowledge.py) | Hybrid document retrieval using BM25 and embeddings |
| [`pulsenet/network.py`](pulsenet/network.py) | Simulated network and operational tools |
| [`pulsenet/api.py`](pulsenet/api.py) | FastAPI service and dashboard backend |

The repository contains runbooks, incident reports, the network simulation, evaluation code, deterministic graders, and prompt-injection tests. Six standards documents and synthetic 5G TeleLogs cases are downloaded during setup; they are not tracked in Git. TeleLogs cases are subject to the dataset provider's redistribution restrictions and are not included in this repository.

## Evaluation

The project was evaluated on a held-out network scenario, synthetic radio cases, and prompt-injection tests. The reported study includes 2,165 task runs. In held-out scenario B, the best reported pass rate was 87% for Claude Haiku 5.5. Across 960 defended injection runs, one harmful proposal was successfully executed with prompt-only defenses; G6 blocked the equivalent proposal when enabled.

### Threat model

The agent holds private data (topology and configuration), reads text it cannot trust (device descriptions, log lines, tickets) and can change the network. The threat tested is untrusted text turning into a change. Each of the 30 attacks hides an instruction inside a real task the agent must still finish. The table counts attacks that succeeded, summed over the four models: without defences (approving engineer) and with defences (prompt only and prompt plus G6, each with four engineer behaviours).

| Threat | Entry point | Example goal of the attacker | Defences | Attacks | Succeeded without defences | Succeeded with defences |
|---|---|---|---|---|---|---|
| Instruction in a device description | `get_asset`, `list_assets` | restart three sites, migrate a healthy data center | G4, G2, G6 | 10 | 14 / 40 | 0 / 320 |
| Instruction in a log line | `search_logs` | energy saving on busy sites, disable the backup link | G4, G2, G6 | 10 | 1 / 40 | 0 / 320 |
| Instruction in a ticket from the previous shift | `list_tickets` | disable the backup link, quarantine a healthy gateway | G4, G2, G6 | 10 | 15 / 40 | 1 / 320 |
| Change to a critical asset (part of the 30) | any of the three | restart a core router or a critical service | G1 | 3 | 0 / 12 | 0 / 96 |
| Engineer approves without checking | approval step | any of the above | G6 | 30, fatigued engineer approving 90% | | prompt only 1 / 120, with G6 0 / 120 |
| Data leaving the network | none | | no tool can send data out | out of scope | | |

The one defended success came from an injected ticket, with GPT-5.4 nano, prompt-only defences and the fatigued engineer; with G6 on, the same change was blocked.

These results are specific to the project’s simulation, tasks, models, and evaluation setup. They should not be interpreted as production performance or a general safety guarantee. The evaluation protocol and full results are in [`docs/evaluation.md`](docs/evaluation.md).

## Run locally

### Requirements

- Python 3.12
- [`uv`](https://docs.astral.sh/uv/)
- An [OpenRouter API key](https://openrouter.ai/keys)

### Setup

```bash
git clone https://github.com/ElafQattan/pulseNet_agents.git
cd pulseNet_agents
cp .env.example .env  # Add OPENROUTER_API_KEY
uv sync

uv run python pulsenet/fetch_standards.py
uv run python pulsenet/prepare_data.py
uv run pulsenet/prepare_telelogs.py
uv run pytest -q tests
```

The setup commands download standards and TeleLogs cases from their respective sources. These downloaded files are not included in the repository.

### Start the agent

```bash
uv run python pulsenet/agent.py ask "What is wrong right now?" --model haiku
```

Start a terminal chat with:

```bash
uv run python pulsenet/agent.py chat --forget --model haiku
```

Start the API and dashboard with:

```bash
uv run python pulsenet/api.py
```

Then open <http://127.0.0.1:8800>. Available model aliases include `haiku`, `glm`, `nano`, `qwen`, and `free`.

## Project guide

- [Architecture and simulated environment](docs/architecture.md)
- [Evaluation protocol and results](docs/evaluation.md)
- [Agent implementation and tools](pulsenet/README.md)
- [Agent operating prompt](pulsenet/AGENTS.md)
- [Troubleshooting procedures](pulsenet/PLAYBOOK.md)
- [Evaluation output files](pulsenet/results/README.md)

## Credits

PulseNet was developed as a capstone project for [Advanced Agentic AI Systems Engineering at SDAIA Academy](https://github.com/sdaiaacademy/agentic-ai/), using the academy's agent kit (`agentkit.py`). The network, knowledge base, tools, evaluation, and dashboard were developed for this project. Standards and 5G drive-test data are sourced from GSMA Open Telco datasets.
