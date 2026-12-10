# PulseNet

**An approval-gated LLM agent for operating a simulated metropolitan network.**

PulseNet helps an engineer investigate network alarms, assess operational risk, and propose changes in a simulated Madinah metro network. It combines an LLM agent with network tools, operational documents, and code-enforced safety checks. The engineer approves proposed changes before they are applied.

> **Scope:** PulseNet runs only against a simulation and synthetic 5G data. It is not connected to a live operator network.

[Live demo](https://pulsenet-093g.onrender.com) · [Design](project/design.md) · [Results](project/results.md)

![PulseNet dashboard on Render](project/images/demo_live.png)

## How it works

PulseNet follows a simple operational loop:

1. **Monitor** alarms and operator goals.
2. **Investigate** by correlating faults with network paths, logs, and asset status.
3. **Assess** likely impact using forecasts, runbooks, incident reports, and standards.
4. **Propose** an action and request engineer approval before making a change.
5. **Verify** the simulated network state after an approved action.

The simulation includes 76 assets and scenarios involving fiber cuts, congested 5G sites, battery-powered sites, cooling failures, compromised gateways, and disrupted protected paths. A full request, step by step, is shown in the [sequence diagram](project/design.md#one-request-end-to-end).

## Safety and limitations

The model is not treated as the security boundary. Code and the simulated platform enforce important restrictions:

- **Restricted assets:** changes to core routers, internet gateways, rail, traffic, emergency, and crowd-management systems are denied.
- **Approval:** every change—including configuration changes, restarts, and radio tuning—requires explicit engineer approval.
- **Untrusted device text:** device text is tagged as data in the prompt. This tagging is a prompt-level measure, not code-enforced isolation. After the text is read, the G6 consistency check enforces that changes are limited to assets the engineer named.
- **Bounded execution:** tool calls and results are limited, and calls are recorded in an audit log.
- **Simulation safeguards:** the platform rejects certain unsafe operations, such as restarting a battery-powered site.

These controls reduce risk in the simulation; they do not establish that the agent is safe for use on a production network. See [the guards](project/design.md#guards) for how each control is enforced, and [`AGENTS.md`](pulsenet/AGENTS.md) for the operating policy.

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

Scenario A was used during development, so generalisation is judged on scenario B and the TeleLogs test split. On TeleLogs, simple rules written without a model solved 74% of the cases, more than the agent (61–64% with Qwen3.6 35B); the results do not show the LLM beating those rules.

These results are specific to the project’s simulation, tasks, models, and evaluation setup. They should not be interpreted as production performance or a general safety guarantee. The [test protocol](project/testing.md) and [full results](project/results.md) are in [`project/`](project/).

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

1. [Requirements](project/requirements.md): problem, operator intents, hard constraints, scope
2. [Design](project/design.md): architecture, tool-call path, guards, security design, simulation
3. [Implementation](project/implementation.md): prompt, context and memory, RAG, MCP tools, harness, loop, models
4. [Testing](project/testing.md): suites, graders, attack set, run protocol, commands
5. [Deployment](project/deployment.md): local setup, environment, API, dashboard, hosting
6. [Results](project/results.md): results per model, attacks, terminal output

## Credits

PulseNet was developed as a capstone project for [Advanced Agentic AI Systems Engineering at SDAIA Academy](https://github.com/sdaiaacademy/agentic-ai/), using the academy's agent kit (`agentkit.py`). The network, knowledge base, tools, evaluation, and dashboard were developed for this project. Standards and 5G drive-test data are sourced from GSMA Open Telco datasets.
