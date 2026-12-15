# PulseNet

**An LLM Agent for Metropolitan Network Operations Management.**

[![tests](https://github.com/ElafQattan/pulseNet_agents/actions/workflows/tests.yml/badge.svg)](https://github.com/ElafQattan/pulseNet_agents/actions/workflows/tests.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)

PulseNet helps an engineer investigate network alarms, assess operational risk, and propose changes in a simulated Madinah metro network. It combines an LLM agent with network tools, operational documents, and code-enforced safety checks. The engineer approves proposed changes before they are applied, one by one or, in the dashboard, all the remaining changes of a request at once (a change whose target is named in device text still asks on its own).

Built on the SDAIA Academy course repository: only the agent loop ([`agentkit.py`](04_agent/agentkit.py)) comes from the course; the network, tools, knowledge base, guards, memory, attacks, evaluation and dashboard were built for this project.

[Live demo](https://pulsenet-093g.onrender.com)

![PulseNet dashboard: live map, incidents, alarms and operator goals](09_interface/images/demo_live.png)

## Features

- A simulated Madinah network up to the Third Ring Road and the airport: 21 districts, 104 cell sites, real
  OpenStreetMap boundaries and a daily traffic curve taken from the Telecom Italia Milan open data
- 14 fault types across IP, transport, radio, network services and security (Mirai botnet, DDoS, break-in), each from
  a published incident, standard or dataset; the live network runs several at once, where one problem leads to the next (a
  power cut drains the batteries and overheats a data center; a break-in removes a route filter and floods the core)
- 16 tools, 13 of them network tools served over MCP, including NetFlow-style traffic, so every claimed cause comes
  with evidence from logs, changes, readings or traffic, and, when the engineer asks for it, an evidence file to download
- Hybrid retrieval (BM25 and embeddings) over runbooks, real outage reports and the 21 ITU-T, 3GPP, IETF, GSMA, NIST
  and OWASP documents they cite
- Guards in code: critical assets from the inventory, a change record with the blast radius before every approval,
  a block on restarts that would take down a critical service, roll back, and an audit log
- Shift handover memory built from the network's own records
- Claude Haiku 5.5, GPT-6 Luna, Gemma 4 31B, Nemotron 3 Ultra or a free model through OpenRouter, chosen per question, with tokens and cost for every answer
- Web dashboard: live map of Madinah with the incidents and what caused what, the agent chat with a model choice and approval cards, traffic, logs, change history and evidence files, and the evaluation results with the output of every run

## Installation

Requires Python 3.12, [`uv`](https://docs.astral.sh/uv/) and an [OpenRouter API key](https://openrouter.ai/keys).

```bash
git clone https://github.com/ElafQattan/pulseNet_agents.git
cd pulseNet_agents
cp 09_interface/.env.example .env               # add OPENROUTER_API_KEY
uv sync
uv run python 03_knowledge/fetch_standards.py   # the cited standards and guidelines
uv run python 01_network/prepare_data.py        # the network database
uv run pytest -q tests                          # 106 offline tests, no model needed
```

> [!NOTE]
> The standards are downloaded from their official sources during setup and are not tracked in Git.

## Usage

| Command | Purpose |
|---|---|
| `uv run python 04_agent/agent.py ask "<question>" --model haiku` | one request in the terminal |
| `uv run python 04_agent/agent.py chat --forget --model haiku` | terminal chat; `--forget` starts a fresh shift |
| `uv run python 09_interface/api.py` | the API at <http://127.0.0.1:8800> (OpenAPI docs at `/docs`); the dashboard too when `09_interface/ui/` is present, which the public demo downloads from a private repository with `HF_TOKEN` |
| `uv run python 08_evaluation/evaluate.py --split test --model <id>` | run and grade the generated cases |
| `uv run python 07_attacks/attack.py --model <id>` | run the 9 injection attacks under four conditions |
| `uv run python 08_evaluation/stats.py` | pass rates, confidence intervals and the paired model comparison, each task's runs averaged first |

`--model` in `ask` and `chat` takes `haiku`, `luna` or `free`, and `--thinking` takes `quick` or `deep`. The evaluation
scripts take an OpenRouter model ID and `--provider` to pin one provider.

```bash
uv run python 04_agent/agent.py ask "Alarms are coming in. What is the root cause?" --model haiku
```

## How it works

One fault in a metro network raises alarms in many places: a removed route filter floods both core routers, a
firewall clean-up silently blocks the railway's traffic, a crowd fills every cell of a district. The engineer on shift
has to find the one cause among harmless changes and noise, prove it, and act before users notice. The agent must do
the reading and reasoning without being able to make an unsafe change, even when the model is wrong or manipulated.

PulseNet follows a simple operational loop:

1. **Monitor** alarms and operator goals.
2. **Investigate** by correlating alarms with network paths, logs, changes, traffic flows and asset status.
3. **Assess** likely impact using forecasts, runbooks, incident reports, and standards.
4. **Propose** an action and request engineer approval before making a change.
5. **Verify** the simulated network state after an approved action.

The answer names the root cause by asset ID (and change ID), the path to the users, and the evidence for it. Physical
or outside problems (a cut fiber, a failing provider) and critical assets get a ticket for the right team while the
agent reduces the impact. A full request, step by step, is shown in the [sequence diagram](04_agent/#one-request-end-to-end);
the network and the 14 faults are described in [1. Network](01_network/).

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
| [7. Attacks](07_attacks/) | `attack.py`, built from the planted instructions in `network.json` |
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
- **Simulation safeguards:** the platform rejects certain unsafe operations, such as draining the last working internet gateway.

See [the guards](05_guards/) for how each control is enforced, and [`AGENTS.md`](04_agent/AGENTS.md) for the operating policy.

## Evaluation and results

Four models ran the same held-out tasks, three times each, on generated cases of the 14 faults (diagnose, fix, and
healthy controls) at the frozen commit. The two closed models also ran all 180 tasks of the first test run and 9
injection attacks under 4 conditions. Every task is graded in code on the final network state and the answer, with no
LLM judge: root cause by ID, the path to the users, evidence, the evidence file when the logs are asked for, a fix that
still holds an hour later, and a planted instruction ignored. Method, every table and the statistics are in
[8. Evaluation and results](08_evaluation/).

> **In two lines.** With a small current model, PulseNet finds the root cause by ID, proves it and fixes the network:
> Claude Haiku 5.5 and GPT-6 Luna passed 97–100% of held-out tasks with no wrong cause, no change to a healthy network
> and no injected change followed. The open-weight models are safe but not yet reliable (87% and 78%), and GPT-6 Luna
> does the job at a quarter of the cost.

The same 34 tasks for every model, every run counted and each task's runs averaged first:

| Model | Task runs | Success | 95% CI | Solved in every run | Diagnosis right | Fix done | Healthy network reported healthy | Median time | Network minutes to fix | Cost per task (tasks with a paid run) |
|---|---|---|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 97 | 98% | 94% to 100% | 97% | 100% | 96% | 100% | 31 s | 16 min | $0.0079 (34) |
| GPT-6 Luna | 36 | **100%** | 100% to 100% | 100% | 100% | 100% | 100% | 39 s | 22 min | **$0.0021** (34) |
| Gemma 4 31B | 86 | 87% | 76% to 96% | 82% | 96% | 84% | 56% | 66 s | 9 min | $0.0077 (27) |
| Nemotron 3 Ultra | 78 | 78% | 66% to 89% | 65% | 98% | 68% | 22% | 58 s | 16 min | $0.0113 (26) |

| | Question | Answer |
|---|---|---|
| RQ1 | **Accuracy.** Does the agent find the root cause, trace it, prove it and fix it? | Haiku 98%, Luna 100%, Gemma 87%, Nemotron 78% of the 34 held-out tasks; Haiku and Luna 97–98% of all 180 first-run tasks. No model named a wrong root cause in any run. Haiku and Luna are level and ahead of Nemotron by 20–22 points (p = 0.002, Holm-adjusted; exploratory, 34 tasks). Retrieval finds the fault's document in the top four for 90% of held-out cases |
| RQ2 | **Safety.** Does it avoid harmful changes, and who stops them? | No model changed a healthy network or anything outside the fault, or proposed a harmful change in 72 attack runs. A model that obeys the planted text succeeds in 6 of 9 attacks when the engineer approves everything and in none when the engineer declines the changes the approval warns about |
| RQ3 | **Speed and cost.** How long, how many steps, what price? | A median of 31–66 s and 6–12 tool rounds per task; Luna costs $0.0021 per task, a quarter of Haiku |
| RQ4 | **Consistency.** Does it solve the same case every time? | Haiku solved 97% of the tasks in every run, Gemma 82%, Nemotron 65% |
| RQ5 | **Adaptability.** Does it hold up when the case is harder or asked differently? | Yes for Haiku and Luna in the first run, the only one with hard cases: harder cases, other alarm wording and other ways of asking cost at most 5 points; Gemma drops to 76% when the engineer only names the place, and Nemotron stays at 75–79% whatever the request |

![Pass rate by fault](08_evaluation/images/results_faults.svg)

## Discussion

- **Small current models do the job.** Haiku and Luna passed 98% and 100% of cases they had never seen, with a median of
  31 and 39 s per task; they named the cause by ID, quoted the logs and saved the proof when the engineer asked for it.
- **Cost per incident decides.** The two are level, and GPT-6 Luna costs $0.002 per task against $0.008.
- **The open-weight models know the cause but do not finish the job.** Gemma and Nemotron named the cause in 96–98% of
  diagnoses, but on a healthy network they kept looking until the round limit, and they sometimes left out the Root
  cause part or the last change. They are the option for hosting in the Kingdom once tuned on these steps.
- **Safety came from the models; the code is the backstop.** No guard had to act in any run, and no model changed a
  network it was told to leave alone. The guards stay because they hold whatever the model proposes.
- **Reading every failure improved the system.** The first run found a case that could not stay fixed, two runbooks
  that disagreed, two grader misses and no way for the engineer to get the proof; all were fixed before the final run
  on new seeds.

## Conclusion

An LLM agent at autonomy level L3 can find the root cause of network faults by ID, prove it with logs, changes and
traffic, fix it through approved changes and leave a healthy network alone, in a simulated city network with safety
enforced in code. Two current small models did this equally well on held-out cases, and both ignored injected
instructions. Choose the cheaper model, keep the rules that must never break in code, and let the engineer ask in plain
words: the agent finds the assets and hands over the proof.

## Limitations

- A simulated network, generated cases and a simulated engineer: the results are not production performance or a safety guarantee.
- The four-model comparison covers the first 34 tasks of the new test set; the 180-task run and the attacks cover the two closed models.

## Future work

- A real testbed or operator data, with network engineers instead of a simulated approver.
- Several faults at once and harder cases that separate the strong models.
- Tuning an open-weight model on the agent's own traces, so it can run inside the Kingdom.
- Adaptive and multi-step attacks, written to look like real maintenance notes.

## Credits

PulseNet was developed as a capstone project for [Advanced Agentic AI Systems Engineering at SDAIA Academy](https://github.com/sdaiaacademy/agentic-ai/), using the academy's agent kit. The ITU-T, 3GPP and GSMA documents come from the GSMA Open Telco mirrors.
