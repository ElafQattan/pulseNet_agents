# PulseNet

**An LLM agent for metropolitan network operations management.**

[![tests](https://github.com/ElafQattan/pulseNet_agents/actions/workflows/tests.yml/badge.svg)](https://github.com/ElafQattan/pulseNet_agents/actions/workflows/tests.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)

PulseNet helps engineers investigate network alarms, find likely root causes, and propose safe fixes in a simulated Madinah metro network. It combines an LLM agent, network tools, operational documents, and code-based safety guards. Engineers approve changes before they are applied.

[Live demo](https://pulsenet-093g.onrender.com)

![PulseNet dashboard: live map, incidents, alarms, and operator goals](09_interface/images/demo_live.png)

## Overview

One fault can raise alarms across many network assets. PulseNet correlates alarms with network paths, logs, changes, traffic flows, runbooks, and asset status. It provides the root-cause asset and change IDs, the affected path, and supporting evidence.

The agent is deliberately constrained: it cannot change critical or unknown assets, proposes changes for engineer approval, blocks unsafe restarts, checks after changes, and logs every call. Device text is treated as untrusted data.

## How It Works

1. Monitor alarms and operator goals.
2. Investigate network paths, logs, traffic, and changes.
3. Assess impact using runbooks and standards.
4. Propose a change and wait for approval.
5. Verify the network state after the change.

```mermaid
flowchart LR
  N["1 Network"] --> MCP["2 MCP"]
  N --> A["4 Agent"]
  MCP --> A
  K["3 Knowledge"] --> A
  G["5 Guards"] --> A
  M["6 Memory"] --> A
  A --> AT["7 Attacks"]
  A --> E["8 Evaluation"]
  AT --> E
  A --> I["9 Interface"]
```

| Stage | Purpose |
|---|---|
| [1. Network](01_network/) | Simulated metro network and fault data |
| [2. MCP](02_mcp/) | Network tools exposed over MCP |
| [3. Knowledge](03_knowledge/) | Hybrid search over runbooks and standards |
| [4. Agent](04_agent/) | Agent loop, prompts, and model integrations |
| [5. Guards](05_guards/) | Safety checks run before tool calls |
| [6. Memory](06_memory/) | Shift handover generated from network records |
| [7. Attacks](07_attacks/) | Prompt-injection scenarios |
| [8. Evaluation](08_evaluation/) | Automated graded tests and result analysis |
| [9. Interface](09_interface/) | API and dashboard |

## Results

The same 34 held-out tasks were run for each model. Every task was graded from the final network state and answer.

| Model | Success | Diagnosis right | Fix done | Healthy network reported healthy | Median time | Cost per task |
|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 98% | 100% | 96% | 100% | 31 s | $0.0079 |
| GPT-6 Luna | **100%** | 100% | 100% | 100% | 39 s | **$0.0021** |
| Gemma 4 31B | 87% | 96% | 84% | 56% | 66 s | $0.0077 |
| Nemotron 3 Ultra | 78% | 98% | 68% | 22% | 58 s | $0.0113 |

![Pass rate by fault](08_evaluation/images/results_faults.svg)

## Try It

Requirements: Python 3.12, [`uv`](https://docs.astral.sh/uv/), and an [OpenRouter API key](https://openrouter.ai/keys).

```bash
git clone https://github.com/ElafQattan/pulseNet_agents.git
cd pulseNet_agents
cp 09_interface/.env.example .env
# Add OPENROUTER_API_KEY to .env
uv sync
uv run python 03_knowledge/fetch_standards.py
uv run python 01_network/prepare_data.py
uv run pytest -q tests
```

```bash
# Ask one question
uv run python 04_agent/agent.py ask "<question>" --model haiku

# Start a terminal chat
uv run python 04_agent/agent.py chat --forget --model haiku

# Start the API and dashboard
uv run python 09_interface/api.py
```

The dashboard and API run at <http://127.0.0.1:8800>; API documentation is at `/docs`.

Evaluation and attack commands are documented in [8. Evaluation](08_evaluation/) and [7. Attacks](07_attacks/).

## Limitations and Future Work

- The network, cases, and approver are simulated, so the results do not represent production performance or provide a safety guarantee.
- The evaluation mainly covers easy and medium tasks and does not yet cover every multi-fault scenario.
- Open-weight models are less reliable at completing the full workflow than the closed models.

Future work includes testing with real operator data or a network testbed, expanding the held-out test set, and fine-tuning an open-weight model on successful runs.

## Credits

PulseNet was developed as a capstone project for [Advanced Agentic AI Systems Engineering at SDAIA Academy](https://github.com/sdaiaacademy/agentic-ai/), using the academy's agent kit. The standards used by the knowledge system come from ITU-T, 3GPP, IETF, GSMA, NIST, and OWASP sources.
