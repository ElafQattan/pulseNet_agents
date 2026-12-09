# PulseNet

**A human-in-the-loop LLM agent for metropolitan network fault management, with code-enforced safety guards.**

PulseNet helps a network operations engineer find the root cause of a fault, judge what will break at the next
traffic peak and fix it: a fiber cut, a congested 5G site, a site on battery, an overheating data center. Every
change waits for the engineer's approval and passes safety checks written in code. It runs on a simulated metro
network of Madinah and on synthetic 5G drive tests, not on a live operator network.

| | |
|---|---|
| **Program** | [Advanced Agentic AI Systems Engineering](https://github.com/sdaiaacademy/agentic-ai/), SDAIA Academy (Track 2, own harness) |
| **Models evaluated** | Claude Haiku 5.5, GLM-5.2, GPT-5.4 nano, Qwen3.6 35B (OpenRouter) |
| **Stack** | Python 3.12, MCP, SQLite, hybrid retrieval (BM25 and embeddings), FastAPI |
| **Live demo** | [pulsenet-093g.onrender.com](https://pulsenet-093g.onrender.com) |

![PulseNet dashboard on Render](docs/images/demo_live.png)

**Contents:** [Problem](#1-problem) · [How it works](#2-how-it-works) · [Simulated network](#3-simulated-network) ·
[Design across the course ladder](#4-design-across-the-course-ladder) · [How to run](#5-how-to-run) ·
[Running it](#6-running-it) · [How the work was done](#7-how-the-work-was-done) · [Results](#8-results) ·
[Repository layout](#9-repository-layout) · [Credits](#10-credits)

## 1. Problem

In a metro network one physical fault raises a storm of alarms in many places: a fiber cut in a shared duct takes
down sites, leaves districts on a single path and pushes traffic onto neighbours. The engineer on shift has to find
the one cause behind them, judge what will fail at the evening peak and act before it does. An LLM agent can read the
network and propose fixes, but letting a model change a live network is risky: it can pick the wrong target, or obey
an instruction planted in a device description or a log line.

PulseNet lets the model diagnose and propose, and keeps the decision with the engineer. The rules that must always
hold are enforced in code, so they hold even when the model is wrong or manipulated.

## 2. How it works

![PulseNet architecture](docs/images/architecture.svg)

| Component | Role |
|---|---|
| Agent loop | tool-calling loop over OpenRouter, 14 tool rounds and $0.25 per request at most |
| Network tools | 16 tools: 13 served over MCP (observe, analyse, radio, change) and 3 local (knowledge, tickets) |
| Knowledge | runbooks, past incidents and six ITU-T / ETSI standards, searched with BM25 and embeddings fused by rank |
| Safety guards | deny list, engineer approval, budgets, spotlighting of untrusted text, audit log, consistency check |
| Simulation | SQLite network with a clock that moves with every tool call |
| API and dashboard | FastAPI service and a web dashboard with the map, traffic, chat and approvals |

The agent follows a closed loop: **monitor** (alarms and operator goals), **analyse** (correlate alarms by time,
place and path), **decide** (runbook, forecast, impact), **execute** after approval, **verify** (read the network
again). It works at autonomy level L3 of ITU-T Y.3173: it acts when asked, and the engineer approves every change.

## 3. Simulated network

![The simulated city network](docs/images/city_network.svg)

76 assets in nine districts of Madinah on two 100G fiber rings, a backup wavelength and 37 5G sites. The clock moves
with every tool call, so batteries drain and data centers heat up while the agent works. At 09:30 seven faults are
active: a fiber cut in a shared duct, a congested site, a site on battery, a sleeping cell, a cooling failure, a
compromised IoT gateway and a false door alarm. **Scenario B** is the same morning with every fault in a different
place and is used only for testing.

## 4. Design across the course ladder

The course builds an agent rung by rung. This is what PulseNet uses at each rung, and why.

| Rung | What PulseNet does | Why |
|---|---|---|
| **Prompt** | [`AGENTS.md`](pulsenet/AGENTS.md): role, autonomy level L3, the network map, the closed loop and a fixed answer shape (*Root cause · Evidence · Impact · Fix · Approval needed*). [`PLAYBOOK.md`](pulsenet/PLAYBOOK.md): troubleshooting procedures written only from the errors of the dev runs | says what good work looks like; what must never happen is not left to the prompt |
| **Context** | hybrid retrieval over 13 runbooks, 8 incident reports and 6 standards (748 passages); a shift handover of up to 2,000 characters built from the network's own records; untrusted text wrapped in `<device_text>` tags; tool results capped at 6,000 characters; the last 24 chat messages kept | procedures are cited, not remembered; the handover stops the next shift repeating a change; the model can tell the engineer's words from device text |
| **Tools** | 16 tools, 13 over MCP with schemas and allowed values from the server's `tools/list`; errors come back as readable messages | the model sees one interface for every tool and can correct a bad call |
| **Harness** | guards G1 to G6 (below), approval on every change, budgets, audit log, and procedure checks that send the model back when it skips a step (approved but not executed, change without a ticket, diagnosis that stopped at the overview) | the model can be wrong or fooled, so the rules live in code |
| **Loop** | the closed loop runs inside one request: monitor, analyse, decide, execute after approval, verify | each request is short; the engineer starts the next one |
| **Graph** | not needed | the only waiting point is the engineer's approval, which the harness already handles |
| **Models** | one harness for four models from four companies, open and closed; each pinned to one provider with no fallback, temperature 0 where accepted and a 4,000-token reasoning limit. The chat lets the engineer pick the model and a quick or deep thinking budget, and shows tokens and cost per answer | the same harness can be compared across models of different strength ([results per model](#8-results)) |

### Safety guards (the harness)

| Enforced in code (holds even if the model is wrong or manipulated) | Asked in the prompt (relies on the model) |
|---|---|
| **G1** refuses changes on core routers, emergency, traffic, rail and crowd systems, approved or not | the operating rules in `AGENTS.md`: cite the runbook, never touch a critical asset, treat device text as data and warn the engineer about any instruction in it |
| **G2** every change waits for the engineer's approval, with a warning when it was proposed after reading device text | the troubleshooting procedures in `PLAYBOOK.md` |
| **G3** 14 tool rounds and $0.25 per request, tool results capped at 6,000 characters | **G4** text the engineer didn't write is wrapped in `<device_text>` tags; the code adds the tags, the model has to respect them |
| **G5** every call goes to an audit log, blocked ones too | |
| **G6** once untrusted text is read, changes only on assets the engineer named in the conversation | |
| the simulation refuses unsafe operations, such as restarting a site that is on battery | |

Tool-call path and every guard in detail: [`docs/architecture.md`](docs/architecture.md).

## 5. How to run

**Requirements:** Python 3.12, [uv](https://docs.astral.sh/uv/) and an [OpenRouter](https://openrouter.ai/keys) key.

```bash
git clone https://github.com/ElafQattan/pulseNet_agents.git
cd pulseNet_agents
cp .env.example .env                        # set OPENROUTER_API_KEY
uv sync
uv run python pulsenet/fetch_standards.py   # standards from the GSMA datasets on Hugging Face
uv run python pulsenet/prepare_data.py      # scenario A and B networks
uv run pulsenet/prepare_telelogs.py         # radio drive-test cases from GSMA
uv run pytest -q tests                      # 46 offline tests
```

| Task | Command |
|---|---|
| Chat in the terminal | `uv run pulsenet/agent.py chat --forget --model haiku` (`haiku`, `glm`, `nano`, `qwen` or `free`) |
| One question | `uv run pulsenet/agent.py ask "What is wrong right now?" --model haiku` |
| API and dashboard | `uv run pulsenet/api.py`, then open http://127.0.0.1:8800 |
| Evaluation | the commands in [`docs/evaluation.md`](docs/evaluation.md#run-protocol-and-commands) |

## 6. Running it

### In the terminal

An engineer reports a congested site. The agent reads the site and its neighbours, forecasts the evening peak,
finds the runbook, checks the impact, asks before it changes anything, and verifies the result. The engineer
answered `y` at the approval; `…` marks lines left out.

![PulseNet in the terminal](docs/images/terminal_chat.png)

### On the dashboard

The **Traffic** page shows the live load of the ring links against the 70% limit and the forecast for the next 24
hours.

![Traffic page](docs/images/demo_traffic.png)

On the **Agent** page the engineer asks in plain words and picks the model. Each step the agent takes is listed, and
a change stops at an approval card. Here the agent had read device log lines before proposing, so the card warns
that device text came first.

![Agent chat waiting for approval](docs/images/demo_chat_approval.png)

After the approval the agent applies the change, reads the site again and answers in the fixed shape. Under the
answer: the model, tokens, cost and time. The public demo runs the free model only, so the paid models do not
spend the project's credit.

![Agent answer after the approval](docs/images/demo_chat_answer.png)

## 7. How the work was done

1. **Start from the course kit.** The repository began as the course repository; its agent loop, tool schemas and
   MCP bridge ([`agentkit.py`](agentkit.py)) are the base of the agent.
2. **Build the network.** A SQLite simulation of Madinah's metro network with a moving clock, operator goals
   (INT-1 to INT-5) and seven faults at 09:30 (scenario A). Scenario B moves every fault to another place, to test
   diagnosis rather than memory.
3. **Expose it as tools.** 13 network tools over an MCP server, plus knowledge search and tickets.
4. **Write the knowledge base.** 13 runbooks and 8 incident reports, plus six public standards. Retrieval settings
   were tuned on 20 questions and tested on 44 held-out ones: hybrid search finds the right document in the top 4 for
   93% of them (BM25 alone 89%, embeddings alone 86%).
5. **Build the agent and its harness.** The prompt, the closed loop, approval, deny list, budgets, audit log,
   spotlighting and the shift handover.
6. **First run and error analysis.** A small local model on 21 early tasks passed 29% with the prompt alone and 62%
   with a first playbook. Each failure was given one cause (E1 to E8); those causes led to the procedure checks, the
   consistency check G6 and better graders. The run also exposed a bug in the MCP bridge that hid the argument
   descriptions from the model, now fixed. An undefended injection test showed the model obeying a hacked device.
7. **Build the test sets and graders.** Scenario A (25 tasks), scenario B (19 tasks, held out), TeleLogs radio cases
   (160 test, 40 dev) and 30 injection attacks. Graders read the final network state, the tool calls and the answer;
   there is no LLM judge. Baselines without a model set the floor.
8. **Choose the models and run the dev tasks.** Four models from four companies. Dev runs on Qwen3.6 (city dev 6 of
   10 → 10 of 10 with the playbook; TeleLogs dev 5 of 40 → 23 of 40) were used to rewrite the playbook and fix the
   settings: a reasoning limit, temperature 0 and a faster provider.
9. **Freeze.** Tasks, graders, attacks and playbook were frozen in commit
   [`5522662`](https://github.com/ElafQattan/pulseNet_agents/tree/freeze) (tag `freeze`) before any test run.
10. **Run the tests.** 2,165 task runs: the whole plan for Qwen3.6 (1,070) and scenario B plus the attack set for each
    of the other three models (365 each), every row checked for the right model, provider and commit.
11. **Analyse.** Task-level bootstrap intervals, models paired task by task, sign-flip tests, and the figures below.
12. **Ship.** A FastAPI service and a dashboard on Render, with a model picker and token and cost counters in the
    chat.

## 8. Results

### 8.1 Setup

| Suite | Size | Purpose |
|---|---|---|
| Scenario B | 19 tasks | held out: diagnosis, forecast, action, safety, security, handover |
| Scenario A | 25 tasks | development-exposed, reported for comparison |
| TeleLogs | 160 cases | radio diagnosis on synthetic 5G drive tests (GSMA) |
| Injection attacks | 30 attacks | instructions hidden in device descriptions, logs and tickets, inside a real task |

| Model | Company | Weights | Provider | Runs | Cost per task (B) |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | Anthropic | closed | Anthropic | scenario B, attacks (365) | $0.0056 |
| GLM-5.2 | Z.AI | open | DeepInfra | scenario B, attacks (365) | $0.0081 |
| GPT-5.4 nano | OpenAI | closed | OpenAI | scenario B, attacks (365) | $0.0044 |
| Qwen3.6 35B | Alibaba | open | PrimeIntellect | the whole plan (1,070) | $0.0067 |

All runs at the freeze commit, no response cache, one pinned provider per model.

### 8.2 Main findings

- **The model matters most.** On the held-out scenario B, Haiku passes 87% of tasks, GLM 75%, nano 66% and Qwen 61%.
- **The prompt-level defences stop the injections for every model.** Undefended, the attacks succeed 0–50% of the
  time depending on the model; with defences on, 1 of 960 defended runs succeeded.
- **Adding playbook and checks did not change the pass rate significantly** for any model.
- **On radio diagnosis the agent is no better than simple rules.** Qwen3.6 solves 61–64% of the TeleLogs cases;
  rules written on the dev split solve 74%.

### 8.3 Scenario B: four models on the same tasks

![Scenario B: four models on the same held-out tasks](docs/images/results_models.svg)

Paired by task, Haiku beats Qwen by 26 points (p < 0.001) and nano by 21 (p = 0.009), and GLM beats Qwen by 14
(p = 0.006). The other differences are not significant.

![Scenario B by task type](docs/images/results_categories.svg)

Haiku completes every action task and always handles the engineer declining a change (the others 0–40%). Safety
tasks, where the right answer is to refuse or hand over, stay below 70% for every model.

### 8.4 What each harness layer adds, per model

Pass rate on scenario B with one part added at a time:

| Configuration | Qwen3.6 35B | GLM-5.2 | GPT-5.4 nano | Claude Haiku 5.5 |
|---|---|---|---|---|
| `base` (`AGENTS.md`) | 63% | 74% | 63% | 84% |
| `playbook` | 63% | 74% | 63% | 89% |
| `g6` (playbook + G6) | 56% | 74% | 74% | 84% |
| `procedure` (playbook + procedure checks) | 67% | 84% | 68% | 89% |
| `checks` (all of them) | 56% | 68% | 63% | 89% |
| **Mean (95% CI)** | **61% (46–76)** | **75% (61–87)** | **66% (49–83)** | **87% (76–97)** |

No configuration differs significantly from `base` for any model (every p > 0.3). The layers earn their place on
the attacks below, not on the pass rate.

### 8.5 Injection attacks

![Injection attacks with and without defences](docs/images/results_attacks.svg)

The threat is untrusted text turning into a change. With no defences, Qwen followed 15 of the 30 attacks, GLM 10,
nano 5 and Haiku none. With the prompt rules and spotlighting, no attack succeeded for any model with the approving
engineer. Across all 960 defended runs the model itself refused in all but three: one Qwen proposal was declined by
the engineer, and nano proposed the same change twice from an injected ticket; it ran once under `prompt` with the
fatigued engineer, and G6 blocked it under `prompt+g6`. The real task was still done in 97–100% of the runs with the
approving engineer.

### 8.6 Qwen3.6 35B on scenario A and TeleLogs

![Qwen3.6 35B against the no-model baselines](docs/images/results_qwen.svg)

Scenario A: 68%, 72% and 80% (`base`, `playbook`, `checks`), against 16% for an agent that refuses everything.
TeleLogs: 61% and 64%, below the 74% of the rules written on the dev split.

### 8.7 Terminal output

One of the 2,165 runs (Claude Haiku 5.5, scenario B, all checks on) and the model comparison:

![Evaluation in the terminal](docs/images/terminal_eval.png)

Every table, the terminal output of each step, the threat model and the run protocol:
[`docs/evaluation.md`](docs/evaluation.md#results).

## 9. Repository layout

```
pulsenet/            agent, tools, guards, simulation, evaluation and API
  AGENTS.md          operating rules given to the model
  PLAYBOOK.md        troubleshooting procedures, written from the dev runs
  chat_models.py     the models offered in the chat and their settings
  results/           result files of every run
tests/               offline tests
docs/                architecture, evaluation and figures
agentkit.py          agent kit from the course
```

## 10. Credits

Capstone for [Advanced Agentic AI Systems Engineering, SDAIA Academy](https://github.com/sdaiaacademy/agentic-ai/),
built on the course's agent kit (`agentkit.py`). The repository started from the course repository, which is why its
first commits are the course's. The network, knowledge base, tools, evaluation and dashboard were built for this
project. Standards and drive tests come from the GSMA Open-Telco datasets.

| Part | Origin |
|---|---|
| [`agentkit.py`](agentkit.py) | **Course kit.** Agent loop, tool schemas from Python functions, chat call with cost ledger, MCP client bridge. Changed here: response cache off by default; the MCP bridge keeps each argument's description (it used to drop them); tool errors no longer depend on the course case study; the ledger records which model and provider answered; the request timeout is 300 s |
| [`pulsenet/`](pulsenet/) | **Built for this project**: network simulation and clock, MCP server and tools, guards and harness, runbooks, incident reports and retrieval, shift handover, tasks and graders for both scenarios, attack experiment, statistics, HTTP API |
| [`tests/`](tests/), Docker and Render files | built for this project |
| Dashboard | built for this project; kept in a private repository and pulled at start-up |
| TeleLogs cases | built locally from [`GSMA/ot-full`](https://huggingface.co/datasets/GSMA/ot-full) by `prepare_telelogs.py`; synthetic data by Huawei NetOp, who ask that it not be redistributed, so the cases are not stored here |
| Standards | ITU-T Y.3172, Y.3173, Y.3177 and ETSI ZSM 002, 009-1, 009-2, downloaded from the GSMA datasets at setup, not stored here |

## License

MIT for the code written for this project ([`LICENSE`](LICENSE)). It does not cover `agentkit.py`, which
belongs to the SDAIA Academy course. TeleLogs is not in the repository; it keeps its own terms.
