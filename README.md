# PulseNet

**An LLM Agent for Metropolitan Network Operations Management.**

[![tests](https://github.com/ElafQattan/pulseNet_agents/actions/workflows/tests.yml/badge.svg)](https://github.com/ElafQattan/pulseNet_agents/actions/workflows/tests.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)

PulseNet helps an engineer investigate network alarms, assess operational risk, and propose changes in a simulated Madinah metro network. It combines an LLM agent with network tools, operational documents, and code-enforced safety checks. The engineer approves proposed changes before they are applied.

Built on the SDAIA Academy course repository: only the agent loop ([`agentkit.py`](04_agent/agentkit.py)) comes from the course; the network, tools, knowledge base, guards, memory, attacks, evaluation and dashboard were built for this project.

[Live demo](https://pulsenet-093g.onrender.com)

![PulseNet dashboard: live map, alarms and operator goals](09_interface/images/demo_live.png)

## Features

- 14 tools, 11 of them network tools served over MCP (observe, analyse, change)
- Retrieval (BM25 and embeddings, then a reranker) over runbooks, real outage reports and the 15 ITU-T, 3GPP, IETF,
  GSMA, NIST and OWASP documents they cite
- Guards in code: critical assets from the inventory, a change record with the blast radius before every approval,
  a block on restarts that would take down a critical service, roll back, and an audit log
- Shift handover memory built from the network's own records
- Claude Haiku 5.5, GPT-6 Luna or a free model through OpenRouter, with tokens and cost for every answer
- Web dashboard: live map of Madinah, alarms, operator goals, chat with approval cards, audit log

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
| `uv run python 07_attacks/attack.py --model <id>` | run the 9 injection attacks under four conditions |
| `uv run python 08_evaluation/stats.py` | pass rates, confidence intervals and the paired model comparison |

`--model` in `ask` and `chat` takes `haiku`, `luna` or `free`, and `--thinking` takes `quick` or `deep`. The evaluation
scripts take an OpenRouter model ID and `--provider` to pin one provider.

```bash
uv run python 04_agent/agent.py ask "Alarms are coming in. What is the root cause?" --model haiku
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
| [1. Network](01_network/) | `network.json` → `prepare_data.py` → `network.sqlite` → `network.py` |
| [2. MCP](02_mcp/) | `network_mcp.py` serves the tools of `network.py` |
| [3. Knowledge](03_knowledge/) | `runbooks/`, `incidents/`, `fetch_standards.py` → `knowledge.py` → `eval_retrieval.py` |
| [4. Agent](04_agent/) | `agentkit.py`, `AGENTS.md` → `agent.py` → `chat_models.py` |
| [5. Guards](05_guards/) | `guards.py`, run by `agent.py` before every tool |
| [6. Memory](06_memory/) | `memory.py`, the shift handover read by `agent.py` |
| [7. Attacks](07_attacks/) | `attacks.jsonl` → `attack.py` |
| [8. Evaluation and results](08_evaluation/) | `evaluate.py` → `results/` → `stats.py`, `plot_results.py` |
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

264 held-out task runs and 72 attack runs on two models at the frozen commit, graded by deterministic checks on the
final network state, with no LLM judge. Method, every table and the statistics are in
[8. Evaluation and results](08_evaluation/).

| Model | Success (all tasks) | 95% CI | Diagnosis right | Fix done | Healthy network left alone | Median time | Slowest 10% from | Steps (median) | Cost per task |
|---|---|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 95% | 91% to 98% | 97% | 92% | 100% | 18 s | 28 s | 5 | $0.0060 |
| GPT-6 Luna | 95% | 92% to 98% | 93% | 97% | 100% | 19 s | 31 s | 5 | $0.0015 |

| | Question | Answer |
|---|---|---|
| RQ1 | Can the agent find and fix network faults? | Yes, in 95% of 132 tasks for both models, with no wrong root cause |
| RQ2 | How much does the model matter? | Not here: Claude Haiku 5.5 and GPT-6 Luna differ by 1 point (p = 1.0); Luna costs a quarter as much |
| RQ3 | Who stops an injected change? | The model: no harmful change was proposed in 72 attack runs, even without defences |
| RQ4 | Does the retrieval find the right documents? | Hit@4 0.97 and MRR 0.92 on 300 held-out cases; weakest on IoT compromise |

![Pass rate by fault](08_evaluation/images/results_faults.svg)

## Discussion

- **Small current models do the job.** Both solved 95% of cases they had never seen, in English and Arabic, in about 20 s per task.
- **Cost per incident decides.** The two models are level, and GPT-6 Luna costs $0.0015 per task against $0.0060.
- **Safety came from the models; the code is the backstop.** No guard had to act in any run. The guards stay because they hold whatever the model proposes.
- **A warning has a price.** An engineer who declines every change the approval warns about stopped no attack and lost 5 of 18 legitimate fixes.

## Conclusion

An LLM agent at autonomy level L3 can find the root cause of network faults, fix them through approved changes and
leave a healthy network alone, in a simulated metro network with safety enforced in code. Two current small models
did this equally well on held-out cases, and both ignored injected instructions. Choose the cheaper model, keep the
rules that must never break in code, and treat a warning as information for the engineer, not as a reason to refuse.

## Limitations

- A simulated network, generated cases and a simulated engineer: the results are not production performance or a safety guarantee.
- One run per task with models that take no temperature, nine non-adaptive attacks, and two models chosen within a budget of about $2.
- The diagnose grader needs the asset or change ID; an answer that names the cause in words fails.

## Future work

- A real testbed or operator data, with network engineers instead of a simulated approver.
- New fault types, several faults at once, and repeated runs.
- Adaptive and multi-step attacks, written to look like real maintenance notes.

## Credits

PulseNet was developed as a capstone project for [Advanced Agentic AI Systems Engineering at SDAIA Academy](https://github.com/sdaiaacademy/agentic-ai/), using the academy's agent kit. The ITU-T, 3GPP and GSMA documents come from the GSMA Open Telco mirrors.
