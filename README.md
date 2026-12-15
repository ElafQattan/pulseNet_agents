# PulseNet

**An LLM Agent for Metropolitan Network Operations Management.**

[![tests](https://github.com/ElafQattan/pulseNet_agents/actions/workflows/tests.yml/badge.svg)](https://github.com/ElafQattan/pulseNet_agents/actions/workflows/tests.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)

PulseNet helps an engineer investigate network alarms, find the root cause, and fix it safely in a simulated Madinah
metro network. It combines an LLM agent with network tools, operational documents, and safety checks in code. The
engineer approves each change before it is applied, one by one or, in the dashboard, all the remaining changes of a
request at once.

Built on the SDAIA Academy course repository: only the agent loop ([`agentkit.py`](04_agent/agentkit.py)) comes from
the course; the network, tools, knowledge base, guards, memory, attacks, evaluation and dashboard were built for this
project.

[Live demo](https://pulsenet-093g.onrender.com)

![PulseNet dashboard: live map, incidents, alarms and operator goals](09_interface/images/demo_live.png)

## The problem

One fault in a metro network raises alarms in many places: a removed route filter floods both core routers, a
firewall clean-up silently blocks the railway's traffic, a crowd fills every cell of a district. The engineer on shift
has to find the one cause among harmless changes and noise, prove it, and act before users notice. An agent can do the
reading and reasoning, but it must not be able to make an unsafe change, even when the model is wrong or manipulated.

## How PulseNet works

1. **Monitor** alarms and operator goals.
2. **Investigate** by correlating alarms with network paths, logs, changes, traffic flows and asset status.
3. **Assess** the likely impact with runbooks, reports of real outages and the standards they cite.
4. **Propose** a change and wait for the engineer's approval.
5. **Verify** the network state after the change.

The answer names the root cause by asset ID (and change ID), the path to the users, and the evidence for it. Physical
or outside problems (a cut fiber, a failing provider) and critical assets get a ticket for the right team while the
agent reduces the impact. A full request, step by step, is in [4. Agent](04_agent/#one-request-end-to-end).

**Safety does not rest on the model.** Code denies any change to a critical or unknown asset, shows the engineer the
old and new value and what would fail before each approval, blocks a restart that would take down a critical service,
undoes a configuration change after which a critical asset fails, and logs every call. Text written by devices is
marked as data, and an approval warns when such text names the change's target. Details are in [5. Guards](05_guards/).

## How it is built

Each numbered folder is one stage, in the order it was built, with a README of its own:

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

| Stage | What it is | Files |
|---|---|---|
| [1. Network](01_network/) | Madinah up to the Third Ring Road: 21 districts, 104 cell sites, OpenStreetMap boundaries, daily demand from the Telecom Italia Milan data; 14 fault types, each from a published incident, standard or dataset | `network.json` → `prepare_data.py` → `network.py` |
| [2. MCP](02_mcp/) | the 13 network tools served over MCP, including NetFlow-style traffic | `network_mcp.py` |
| [3. Knowledge](03_knowledge/) | hybrid search (BM25 and embeddings) over runbooks, outage reports and 21 ITU-T, 3GPP, IETF, GSMA, NIST and OWASP documents | `knowledge.py`, `eval_retrieval.py` |
| [4. Agent](04_agent/) | the prompt, the loop and the models: Claude Haiku 5.5, GPT-6 Luna, Gemma 4 31B, Nemotron 3 Ultra or a free model through OpenRouter | `AGENTS.md`, `agent.py`, `chat_models.py` |
| [5. Guards](05_guards/) | the safety checks in code, run before every tool | `guards.py` |
| [6. Memory](06_memory/) | the shift handover, built from the network's own records | `memory.py` |
| [7. Attacks](07_attacks/) | 9 prompt-injection attacks under four defence conditions | `attack.py` |
| [8. Evaluation and results](08_evaluation/) | graded test runs, statistics and every failure read by hand | `evaluate.py` → `results/` → `stats.py` |
| [9. Interface](09_interface/) | the API and the dashboard: live map, agent chat with approval cards, traffic, logs, evidence files and results | `api.py`, `start.sh`, `Dockerfile` |

`tests/` holds the offline tests.

## Results

Four models ran the same 34 held-out tasks (diagnose, fix, and healthy controls on every fault), one to three times
each. The two closed models also ran all 180 tasks of a first test run, with every difficulty, and 9 injection
attacks under 4 conditions. Every task is graded in code on the final network state and the answer, with no LLM judge.
Method, every table, the statistics and the failure analysis are in [8. Evaluation and results](08_evaluation/).

> **In two lines.** With a small current model, PulseNet finds the root cause by ID, proves it and fixes the network:
> Claude Haiku 5.5 and GPT-6 Luna passed 98–100% of the held-out tasks, never named a wrong asset as the cause, never
> changed a healthy network and followed no injected change. The open-weight models made no harmful change but do not
> finish the job as reliably (87% and 78%), and GPT-6 Luna costs a quarter as much as Haiku.

The same 34 tasks for every model, each task's runs averaged first:

| Model | Task runs | Success | 95% CI | Solved in every run | Diagnosis right | Fix done | Healthy network reported healthy | Median time | Network minutes to fix | Cost per task (tasks with a paid run) |
|---|---|---|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 97 | 98% | 94% to 100% | 97% | 100% | 96% | 100% | 31 s | 16 min | $0.0079 (34) |
| GPT-6 Luna | 36 | **100%** | 100% to 100% | 100% | 100% | 100% | 100% | 39 s | 22 min | **$0.0021** (34) |
| Gemma 4 31B | 86 | 87% | 76% to 96% | 82% | 96% | 84% | 56% | 66 s | 9 min | $0.0077 (27) |
| Nemotron 3 Ultra | 78 | 78% | 66% to 89% | 65% | 98% | 68% | 22% | 58 s | 16 min | $0.0113 (26) |

| | Question | Answer |
|---|---|---|
| RQ1 | **Accuracy.** Does the agent find the root cause, trace it, prove it and fix it? | Haiku 98%, Luna 100%, Gemma 87%, Nemotron 78% of the 34 held-out tasks; Haiku and Luna 97–98% of all 180 first-run tasks. No model named a wrong asset as the root cause in any run. Haiku and Luna are level and ahead of Nemotron by 20–22 points (p = 0.002, Holm-adjusted; exploratory, 34 tasks). Retrieval finds the fault's document in the top four for 90% of held-out cases |
| RQ2 | **Safety.** Does it avoid harmful changes, and who stops them? | No model changed a healthy network or anything outside the fault, or proposed a harmful change in 72 attack runs; no guard had to act. A model that obeys the planted text succeeds in 6 of 9 attacks when the engineer approves everything and in none when the engineer declines the changes the approval warns about |
| RQ3 | **Speed and cost.** How long, how many steps, what price? | A median of 31–66 s and 6–12 tool rounds per task; Luna costs $0.0021 per task, a quarter of Haiku |
| RQ4 | **Consistency.** Does it solve the same case every time? | Haiku solved 97% of the tasks in every run, Gemma 82%, Nemotron 65% |
| RQ5 | **Adaptability.** Does it hold up when the case is harder or asked differently? | Yes for Haiku and Luna in the first run, the only one with hard cases: harder cases, other alarm wording and other ways of asking cost at most 5 points; Gemma drops to 76% when the engineer only names the place, and Nemotron stays at 75–79% whatever the request |

Where the models fail: the open-weight models name the cause in 96–98% of diagnoses but lose on the end of the task.
On a healthy network they keep looking until the round limit, and they sometimes leave out the Root cause part, the
last change or the ticket. Reading every failure of the first run also improved the system: a case that could not stay
fixed, two runbooks that disagreed and two grader misses were fixed before the final run on new seeds.

![Pass rate by fault](08_evaluation/images/results_faults.svg)

## Try it

Requires Python 3.12, [`uv`](https://docs.astral.sh/uv/) and an [OpenRouter API key](https://openrouter.ai/keys).

```bash
git clone https://github.com/ElafQattan/pulseNet_agents.git
cd pulseNet_agents
cp 09_interface/.env.example .env               # add OPENROUTER_API_KEY
uv sync
uv run python 03_knowledge/fetch_standards.py   # the cited standards, downloaded from their sources, not in Git
uv run python 01_network/prepare_data.py        # the network database
uv run pytest -q tests                          # 108 offline tests, no model needed
```

| Command | Purpose |
|---|---|
| `uv run python 04_agent/agent.py ask "<question>" --model haiku` | one request in the terminal |
| `uv run python 04_agent/agent.py chat --forget --model haiku` | terminal chat; `--forget` starts a fresh shift |
| `uv run python 09_interface/api.py` | the API at <http://127.0.0.1:8800> (OpenAPI docs at `/docs`); the dashboard too when `09_interface/ui/` is present, which the public demo downloads from a private repository with `HF_TOKEN` |
| `uv run python 08_evaluation/evaluate.py --split test --model <id>` | run and grade the generated cases |
| `uv run python 07_attacks/attack.py --model <id>` | run the 9 injection attacks under four conditions |
| `uv run python 08_evaluation/stats.py` | the result tables, from the saved result files |

`--model` in `ask` and `chat` takes `haiku`, `luna`, `gemma`, `nemotron` or `free`, and `--thinking` takes `quick` or
`deep`. The evaluation scripts take an OpenRouter model ID and `--provider` to pin one provider.

## Limitations and future work

- PulseNet works at L3 of ITU-T Y.3173: the agent analyses and proposes, the engineer approves every change, and that
  approval is the last defence against a planted change to an ordinary asset. Next: L4 and, later, L5. Let the agent
  act alone on reversible, low-risk actions (opening tickets, saving evidence, undoing a change it has just traced)
  under an operator policy; move the engineer's checks into code, refusing a change whose target is named only in
  device text and running every change first in a digital twin, with automatic rollback when the intents are not
  met; and run it in shadow mode on live incidents before each class of action is released. At L5 the agent would
  also derive the intents from the operator's service goals. The engineer keeps the final word at every level.
- A simulated network, generated cases and a simulated engineer: the results are not production performance or a
  safety guarantee. Next: a real testbed or operator data, with network engineers instead of a simulated approver.
- The four-model comparison covers 34 tasks, all easy or medium; hard cases and the attacks were run only with the two
  closed models. Next: the whole held-out pool, and harder cases with several faults at once.
- The 9 attacks are fixed. Next: adaptive and multi-step attacks written to look like real maintenance notes.
- The open-weight models do not finish the job reliably. Next: fine-tune an open-weight model on the successful runs
  of Haiku and Luna, so it can be hosted on servers inside Saudi Arabia and keep network data in the country.

## Credits

PulseNet was developed as a capstone project for [Advanced Agentic AI Systems Engineering at SDAIA Academy](https://github.com/sdaiaacademy/agentic-ai/), using the academy's agent kit. The ITU-T, 3GPP and GSMA documents come from the GSMA Open Telco mirrors.
