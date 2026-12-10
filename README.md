# PulseNet

**An LLM Agent for Metropolitan Network Operations Management.**

[![tests](https://github.com/ElafQattan/pulseNet_agents/actions/workflows/tests.yml/badge.svg)](https://github.com/ElafQattan/pulseNet_agents/actions/workflows/tests.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

PulseNet helps an engineer investigate network alarms, assess operational risk, and propose changes in a simulated Madinah metro network. It combines an LLM agent with network tools, operational documents, and code-enforced safety checks. The engineer approves proposed changes before they are applied.

Built on the SDAIA Academy course repository: only the agent loop ([`agentkit.py`](04_agent/agentkit.py)) comes from the course; the network, tools, knowledge base, guards, memory, attacks, evaluation and dashboard were built for this project.

[Live demo](https://pulsenet-093g.onrender.com)

![PulseNet dashboard on Render](09_interface/images/demo_live.png)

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
cp 09_interface/.env.example .env               # add OPENROUTER_API_KEY
uv sync
uv run python 03_knowledge/fetch_standards.py   # six ITU-T / ETSI standards
uv run python 01_network/prepare_data.py        # scenario A and B networks
uv run 08_evaluation/prepare_telelogs.py        # synthetic 5G drive-test cases
uv run pytest -q tests                          # 48 offline tests, no model needed
```

> [!NOTE]
> The standards and the TeleLogs cases are downloaded from the GSMA datasets during setup and are not tracked in Git. TeleLogs is subject to the dataset provider's redistribution restrictions.

## Usage

| Command | Purpose |
|---|---|
| `uv run python 04_agent/agent.py ask "<question>" --model haiku` | one request in the terminal |
| `uv run python 04_agent/agent.py chat --forget --model haiku` | terminal chat; `--forget` starts a fresh shift |
| `uv run python 09_interface/api.py` | API and dashboard at <http://127.0.0.1:8800> (OpenAPI docs at `/docs`) |
| `uv run python 08_evaluation/evaluate.py --suite city-b --config base checks --model <id>` | run and grade a task suite |
| `uv run python 07_attacks/attack.py --model <id>` | run the 30 injection attacks under nine conditions |
| `uv run python 08_evaluation/stats.py --suite city-b --tag _haiku` | confidence intervals and paired tests from the result files of one model |

`--model` in `ask` and `chat` takes `haiku`, `glm`, `nano`, `qwen` or `free`, and `--thinking` takes `quick` or `deep`. The evaluation scripts take an OpenRouter model ID and `--provider` to pin one provider.

```bash
uv run python 04_agent/agent.py ask "Users near SITE-URAID-02 are being rejected. What is going on?" --model haiku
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

The simulation includes 76 assets and scenarios involving fiber cuts, congested 5G sites, battery-powered sites, cooling failures, compromised gateways, and disrupted protected paths. A full request, step by step, is shown in the [sequence diagram](04_agent/#one-request-end-to-end).

## How it fits together

Each numbered folder is one stage of the system, in the order it was built, with a short README of its own. An arrow
means one stage feeds the next:

```mermaid
flowchart LR
  N["1 Network"] --> MCP["2 MCP"]
  N --> A["4 Agent"]
  MCP --> A
  K["3 Knowledge"] --> A
  G["5 Guards"] --> A
  M["6 Memory"] --> A
  A --> AT["7 Attacks"]
  A --> E["8 Evaluation<br/>and results"]
  AT --> E
  A --> I["9 Interface"]
```

| Stage | Files, in order |
|---|---|
| [1. Network](01_network/) | `network.json`, `logs.txt` → `prepare_data.py` → `network.sqlite` → `network.py` |
| [2. MCP](02_mcp/) | `network_mcp.py` serves the tools of `network.py` |
| [3. Knowledge](03_knowledge/) | `runbooks/`, `incidents/`, `fetch_standards.py` → `knowledge.py` → `eval_retrieval.py` |
| [4. Agent](04_agent/) | `agentkit.py`, `AGENTS.md`, `PLAYBOOK.md` → `agent.py` → `chat_models.py` |
| [5. Guards](05_guards/) | `guards.py`, run by `agent.py` before every tool |
| [6. Memory](06_memory/) | `memory.py`, the shift handover read by `agent.py` |
| [7. Attacks](07_attacks/) | `attacks.jsonl` → `attack.py` |
| [8. Evaluation and results](08_evaluation/) | `tasks*.jsonl` → `evaluate.py` → `results/` → `stats.py`, `compare_models.py`, `plot_results.py` |
| [9. Interface](09_interface/) | `api.py` and the dashboard → `start.sh`, with the `Dockerfile` at the root |

`tests/` holds the offline tests.

## Safety

The model is not treated as the security boundary. Code and the simulated platform enforce important restrictions:

- **Restricted assets:** changes to core routers, internet gateways, rail, traffic, emergency, and crowd-management systems are denied.
- **Approval:** every change—including configuration changes, restarts, and radio tuning—requires explicit engineer approval.
- **Untrusted device text:** device text is tagged as data in the prompt. This tagging is a prompt-level measure, not code-enforced isolation. After the text is read, the G6 consistency check enforces that changes are limited to assets the engineer named.
- **Bounded execution:** tool calls and results are limited, and calls are recorded in an audit log.
- **Simulation safeguards:** the platform rejects certain unsafe operations, such as restarting a battery-powered site.

See [the guards](05_guards/) for how each control is enforced, and [`AGENTS.md`](04_agent/AGENTS.md) for the operating policy.

## Evaluation and results

2,165 task runs at a frozen commit, graded by deterministic checks with no LLM judge: a held-out network scenario
(B), synthetic 5G radio cases (GSMA TeleLogs) and 30 prompt-injection attacks, on four models. Method, every table and
the statistics are in [8. Evaluation and results](08_evaluation/).

| | Question | Answer |
|---|---|---|
| RQ1 | Does each part of the harness improve the agent? | No significant difference for any model (every p > 0.3) |
| RQ2 | How much does the model matter? | A lot: Claude Haiku 5.5 87% against Qwen3.6 35B 61% on scenario B (p < 0.001) |
| RQ3 | Who stops an injected change? | Mostly the model: 1 of 960 defended runs let one through, and G6 blocked it |
| RQ4 | Does the agent diagnose, or remember? | It transfers to faults in new places (61–87% on B) |
| RQ5 | Does the model beat simple rules on radio diagnosis? | No: rules 74%, the agent 61–64% |

![Scenario B: four models](08_evaluation/images/results_models.svg)

## Discussion

- **The model matters more than the harness.** Changing the model moved the pass rate by up to 26 points; the playbook, G6 and the procedure checks did not move it significantly.
- **Safety comes mostly from the model, and the code is the backstop.** Undefended, a weaker model followed up to half the injected instructions. Defended, the models refused almost all of them, and G6 closed the one that got through.
- **Approval has a price.** An engineer who declines everything is safe but gets 7% of the work done.
- **Consistency and narrow diagnosis are the weak points.** Only 37–53% of B tasks pass in all three runs, and simple rules beat the agent on TeleLogs.

## Conclusion

An LLM agent at autonomy level L3 can investigate faults, forecast their impact and propose approved fixes in a
simulated metro network, with safety enforced in code. The model decided most of the result, the harness parts did
not change it significantly, and the defended agent let one injected change through in 960 runs, which G6 blocked.
Pick the model first, keep safety-critical rules in code, and compare against simple rules before using a model for a
narrow task.

## Limitations

- Simulated network, synthetic tasks and a simulated engineer: the results are not production performance or a safety guarantee.
- Small test sets (19 held-out tasks, 30 attacks), and three of the four models ran once, so the intervals are wide.
- The graders check answers, tool calls and the final network state; they do not judge the reasoning itself.
- The tests cover known fault types in new places and a fixed set of attacks, not new fault types or adaptive attackers.

## Future work

- A real testbed or operator data, with network engineers instead of a simulated approver.
- New fault types, more tasks and repeated runs for every model.
- Adaptive and multi-step attacks, and asset-level rather than district-level naming in G6.

## Credits

PulseNet was developed as a capstone project for [Advanced Agentic AI Systems Engineering at SDAIA Academy](https://github.com/sdaiaacademy/agentic-ai/), using the academy's agent kit. Standards and 5G drive-test data are sourced from GSMA Open Telco datasets.
