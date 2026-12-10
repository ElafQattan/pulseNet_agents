# PulseNet

**An LLM Agent for Metropolitan Network Operations Management.**

[![tests](https://github.com/ElafQattan/pulseNet_agents/actions/workflows/tests.yml/badge.svg)](https://github.com/ElafQattan/pulseNet_agents/actions/workflows/tests.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

PulseNet helps an engineer investigate network alarms, assess operational risk, and propose changes in a simulated Madinah metro network. It combines an LLM agent with network tools, operational documents, and code-enforced safety checks. The engineer approves proposed changes before they are applied.

[Live demo](https://pulsenet-093g.onrender.com)

![PulseNet dashboard on Render](docs/images/demo_live.png)

## Features

- 16 tools, 13 of them network tools served over MCP (observe, analyse, radio, change)
- Hybrid retrieval (BM25 and embeddings) over runbooks, incident reports and ITU-T / ETSI standards
- Shift handover memory built from the network's own records
- Four models through OpenRouter, selectable per request, with tokens and cost for every answer
- Web dashboard: live map, traffic, chat with approval cards, audit log

## Installation

Requires Python 3.12, [`uv`](https://docs.astral.sh/uv/) and an [OpenRouter API key](https://openrouter.ai/keys).

```bash
git clone https://github.com/ElafQattan/pulseNet_agents.git
cd pulseNet_agents
cp .env.example .env                        # add OPENROUTER_API_KEY
uv sync
uv run python pulsenet/03_knowledge/fetch_standards.py   # six ITU-T / ETSI standards
uv run python pulsenet/01_network/prepare_data.py        # scenario A and B networks
uv run pulsenet/07_evaluation/prepare_telelogs.py          # synthetic 5G drive-test cases
uv run pytest -q tests                                     # 46 offline tests, no model needed
```

> [!NOTE]
> The standards and the TeleLogs cases are downloaded from the GSMA datasets during setup and are not tracked in Git. TeleLogs is subject to the dataset provider's redistribution restrictions.

## Usage

| Command | Purpose |
|---|---|
| `uv run python pulsenet/04_agent/agent.py ask "<question>" --model haiku` | one request in the terminal |
| `uv run python pulsenet/04_agent/agent.py chat --forget --model haiku` | terminal chat; `--forget` starts a fresh shift |
| `uv run python pulsenet/10_interface/api.py` | API and dashboard at <http://127.0.0.1:8800> (OpenAPI docs at `/docs`) |
| `uv run python pulsenet/07_evaluation/evaluate.py --suite city-b --config base checks --model <id>` | run and grade a task suite |
| `uv run python pulsenet/08_attacks/attack.py --model <id>` | run the 30 injection attacks under nine conditions |
| `uv run python pulsenet/09_stats/stats.py --suite city-b --tag _haiku` | confidence intervals and paired tests from the result files of one model |

`--model` in `ask` and `chat` takes `haiku`, `glm`, `nano`, `qwen` or `free`, and `--thinking` takes `quick` or `deep`. The evaluation scripts take an OpenRouter model ID and `--provider` to pin one provider.

```bash
uv run python pulsenet/04_agent/agent.py ask "Users near SITE-URAID-02 are being rejected. What is going on?" --model haiku
```

## How it works

One physical fault in a metro network raises alarms in many places: a fiber cut in a shared duct takes down sites,
leaves districts on a single path and pushes traffic onto neighbours. The engineer on shift has to find the one cause,
judge what fails at the next peak and act before it does. The agent must do the reading and reasoning without being
able to make an unsafe change, even when the model is wrong or manipulated.

PulseNet follows a simple operational loop:

1. **Monitor** alarms and operator goals.
2. **Investigate** by correlating faults with network paths, logs, and asset status.
3. **Assess** likely impact using forecasts, runbooks, incident reports, and standards.
4. **Propose** an action and request engineer approval before making a change.
5. **Verify** the simulated network state after an approved action.

The simulation includes 76 assets and scenarios involving fiber cuts, congested 5G sites, battery-powered sites, cooling failures, compromised gateways, and disrupted protected paths. A full request, step by step, is shown in the [sequence diagram](docs/04_agent.md#one-request-end-to-end).

## How it fits together

`pulsenet/` is split into the stages the system was built in. An arrow means the later stage imports or reads the
earlier one:

```mermaid
flowchart LR
  N["1 Network"] --> MCP["2 MCP"]
  N --> A["4 Agent"]
  MCP --> A
  K["3 Knowledge"] --> A
  G["5 Guards"] --> A
  M["6 Memory"] --> A
  A --> E["7 Evaluation"]
  E --> AT["8 Attacks"]
  E --> S["9 Statistics"]
  AT --> S
  A --> I["10 Interface"]
  E --> I
```

| Stage | Files, in order | Doc |
|---|---|---|
| 1. Network | `network.json`, `logs.txt` → `prepare_data.py` → `network.sqlite` → `network.py` | [01_network](docs/01_network.md) |
| 2. MCP | `network_mcp.py` serves the tools of `network.py` | [02_mcp](docs/02_mcp.md) |
| 3. Knowledge | `fetch_standards.py`, `runbooks/`, `incidents/` → `knowledge.py` → `eval_retrieval.py` | [03_knowledge](docs/03_knowledge.md) |
| 4. Agent | `AGENTS.md`, `PLAYBOOK.md` → `agent.py` (on the root `agentkit.py`) → `chat_models.py` | [04_agent](docs/04_agent.md) |
| 5. Guards | `guards.py`, called by `agent.py` before every tool | [05_guards](docs/05_guards.md) |
| 6. Memory | `memory.py`, the shift handover read by `agent.py` | [06_memory](docs/06_memory.md) |
| 7. Evaluation | `tasks*.jsonl`, `prepare_telelogs.py` → `evaluate.py` → `baselines.py` | [07_evaluation](docs/07_evaluation.md) |
| 8. Attacks | `attacks.jsonl` → `attack.py` | [08_attacks](docs/08_attacks.md) |
| 9. Statistics | `results/` → `stats.py`, `compare_models.py`, `plot_results.py` | [09_stats](docs/09_stats.md) |
| 10. Interface | `api.py` and the dashboard, `Dockerfile`, `deploy/` | [10_interface](docs/10_interface.md) |

`tests/` holds the offline tests.

## Safety

The model is not treated as the security boundary. Code and the simulated platform enforce important restrictions:

- **Restricted assets:** changes to core routers, internet gateways, rail, traffic, emergency, and crowd-management systems are denied.
- **Approval:** every change—including configuration changes, restarts, and radio tuning—requires explicit engineer approval.
- **Untrusted device text:** device text is tagged as data in the prompt. This tagging is a prompt-level measure, not code-enforced isolation. After the text is read, the G6 consistency check enforces that changes are limited to assets the engineer named.
- **Bounded execution:** tool calls and results are limited, and calls are recorded in an audit log.
- **Simulation safeguards:** the platform rejects certain unsafe operations, such as restarting a battery-powered site.

See [the guards](docs/05_guards.md#guards) for how each control is enforced, and [`AGENTS.md`](pulsenet/04_agent/AGENTS.md) for the operating policy.

## Evaluation

The project was evaluated on a held-out network scenario, synthetic radio cases, and prompt-injection tests: 2,165 task runs, graded by deterministic checks with no LLM judge. In held-out scenario B, the best reported pass rate was 87% for Claude Haiku 5.5. Across 960 defended injection runs, one harmful proposal was successfully executed with prompt-only defenses; G6 blocked the equivalent proposal when enabled.

![Scenario B: four models](docs/images/results_models.svg)

Full tables are in [evaluation](docs/07_evaluation.md#results) and [attacks](docs/08_attacks.md#results).

## Limitations

- Results come from a simulated network, synthetic tasks and four models; they are not production performance or a safety guarantee.
- Scenario A was seen during development, so generalisation is judged on scenario B, the TeleLogs test split and the attack set.
- Scenario B has 19 tasks, and three of the four models ran it once, so the confidence intervals are wide.
- On TeleLogs, rules written without a model solved 74% of the test cases, more than the agent (61–64% with Qwen3.6 35B).

## Credits

PulseNet was developed as a capstone project for [Advanced Agentic AI Systems Engineering at SDAIA Academy](https://github.com/sdaiaacademy/agentic-ai/), using the academy's agent kit (`agentkit.py`). The network, knowledge base, tools, evaluation, and dashboard were developed for this project. Standards and 5G drive-test data are sourced from GSMA Open Telco datasets.
