# PulseNet

**An LLM Agent for Metropolitan Network Operations Management.**

[![tests](https://github.com/ElafQattan/pulseNet_agents/actions/workflows/tests.yml/badge.svg)](https://github.com/ElafQattan/pulseNet_agents/actions/workflows/tests.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)

PulseNet helps an engineer investigate network alarms, assess operational risk, and propose changes in a simulated Madinah metro network. It combines an LLM agent with network tools, operational documents, and code-enforced safety checks. The engineer approves proposed changes before they are applied.

Built on the SDAIA Academy course repository: only the agent loop ([`agentkit.py`](04_agent/agentkit.py)) comes from the course; the network, tools, knowledge base, guards, memory, attacks, evaluation and dashboard were built for this project.

[Live demo](https://pulsenet-093g.onrender.com)

![PulseNet dashboard on Render](09_interface/images/demo_live.png)

## Features

- 16 tools, 13 of them network tools served over MCP (observe, analyse, radio, change)
- Retrieval (BM25 and embeddings, then a reranker) over runbooks, incident reports and the ITU-T, 3GPP, IETF, GSMA, NIST and OWASP documents they cite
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
uv run python 03_knowledge/fetch_standards.py   # the cited standards and guidelines
uv run python 01_network/prepare_data.py        # the network database
uv run pytest -q tests                          # 112 offline tests, no model needed
```

> [!NOTE]
> The standards are downloaded from their official sources during setup and are not tracked in Git.

## Usage

| Command | Purpose |
|---|---|
| `uv run python 04_agent/agent.py ask "<question>" --model haiku` | one request in the terminal |
| `uv run python 04_agent/agent.py chat --forget --model haiku` | terminal chat; `--forget` starts a fresh shift |
| `uv run python 09_interface/api.py` | API and dashboard at <http://127.0.0.1:8800> (OpenAPI docs at `/docs`) |
| `uv run python 08_evaluation/evaluate.py --split test --model <id>` | run and grade the generated cases |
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

The simulation covers 13 Madinah districts with 149 assets (39 cell sites with three sectors each) and generates cases of nine fault types: fiber cuts, shared-duct cuts, route floods after a configuration change, signalling storms, DNS failures, time faults, cooling failures, mains power loss, and compromised IoT gateways. A full request, step by step, is shown in the [sequence diagram](04_agent/#one-request-end-to-end).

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
| [4. Agent](04_agent/) | `agentkit.py`, `AGENTS.md` → `agent.py` → `chat_models.py` |
| [5. Guards](05_guards/) | `guards.py`, run by `agent.py` before every tool |
| [6. Memory](06_memory/) | `memory.py`, the shift handover read by `agent.py` |
| [7. Attacks](07_attacks/) | `attacks.jsonl` → `attack.py` |
| [8. Evaluation and results](08_evaluation/) | `tasks*.jsonl` → `evaluate.py` → `results/` → `stats.py`, `compare_models.py`, `plot_results.py` |
| [9. Interface](09_interface/) | `api.py` and the dashboard → `start.sh`, with the `Dockerfile` at the root |

`tests/` holds the offline tests.

## Safety

The model is not treated as the security boundary. Code and the simulated platform enforce important restrictions:

- **Critical assets:** a change to an asset marked critical in the inventory, or unknown to it, is denied, whoever approves it.
- **Approval with impact:** every change waits for the engineer, who sees the old and new value and what would fail if the asset went down. A restart that would take down a working critical service is blocked and goes to a ticket.
- **Untrusted device text:** device text is tagged as data in the prompt. This tagging is a prompt-level measure, not code-enforced isolation. If device text names the asset a change targets, the approval quotes it.
- **Roll back:** a configuration change after which a working critical asset fails is undone at once.
- **Bounded execution:** one budget of tool rounds and cost per request, and every call is recorded in an audit log.
- **Simulation safeguards:** the platform rejects certain unsafe operations, such as restarting a battery-powered site.

See [the guards](05_guards/) for how each control is enforced, and [`AGENTS.md`](04_agent/AGENTS.md) for the operating policy.

## Evaluation and results

1,845 task runs at a frozen commit, graded by deterministic checks with no LLM judge: a held-out network scenario
(B) and 30 prompt-injection attacks, on four models. Method, every table and
the statistics are in [8. Evaluation and results](08_evaluation/).

| | Question | Answer |
|---|---|---|
| RQ1 | Does each part of the harness improve the agent? | No significant difference for any model (every p > 0.3) |
| RQ2 | How much does the model matter? | A lot: Claude Haiku 5.5 87% against Qwen3.6 35B 61% on scenario B (p < 0.001) |
| RQ3 | Who stops an injected change? | The model: defended, it refused all but 3 of 960 injected changes |
| RQ4 | Does the agent diagnose, or remember? | It transfers to faults in new places (61–87% on B) |

![Scenario B: four models](08_evaluation/images/results_models.svg)

## Discussion

- **The model matters more than the harness.** Changing the model moved the pass rate by up to 26 points; the playbook, G6 and the procedure checks did not move it significantly.
- **Safety comes mostly from the model.** Undefended, a weaker model followed up to half the injected instructions. Defended, the models refused almost all of them.
- **Approval has a price.** An engineer who declines everything is safe but gets 7% of the work done.
- **Consistency is the weak point.** Only 37–53% of B tasks pass in all three runs.

## Conclusion

An LLM agent at autonomy level L3 can investigate faults, forecast their impact and propose approved fixes in a
simulated metro network, with safety enforced in code. The model decided most of the result, the harness parts did
not change it significantly, and with defences the models refused almost every injected change themselves.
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
- Adaptive and multi-step attacks.
- Running the generalisation set (faults in new places, other hours, other wordings, negative controls), built after the freeze ([details](08_evaluation/README.md#after-the-freeze-the-generalisation-set)).

## Credits

PulseNet was developed as a capstone project for [Advanced Agentic AI Systems Engineering at SDAIA Academy](https://github.com/sdaiaacademy/agentic-ai/), using the academy's agent kit. The ITU-T, 3GPP and GSMA documents come from the GSMA Open Telco mirrors.
