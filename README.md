# PulseNet

### A human-in-the-loop LLM agent for metropolitan network fault management, with code-enforced safety guards

![Python](https://img.shields.io/badge/Python-3.12-3776AB) ![MCP](https://img.shields.io/badge/tools-MCP%20(stdio)-0d9488) ![Tests](https://img.shields.io/badge/tests-46%20passing-2e9e6a) ![Eval](https://img.shields.io/badge/eval-25%20%2B%2019%20city%20tasks%20%2B%20160%20GSMA%20cases-d97706)

PulseNet is an LLM agent that helps a network engineer find the cause of a fault, judge what will break at peak and
fix it, with every change approved by the engineer and checked by code. **It runs on a simulated metro network of
Madinah and on synthetic radio drive tests, not on a live operator network.**

![Dashboard: the live map](docs/images/ui_live.png)

## Try it

**Live demo:** [pulsenet-093g.onrender.com](https://pulsenet-093g.onrender.com)

**Command line, on your machine:**

```bash
git clone https://github.com/ElafQattan/pulseNet_agents.git
cd pulseNet_agents
cp .env.example .env                        # set OPENROUTER_API_KEY
uv sync                                     # Python 3.12, versions pinned in uv.lock
uv run python pulsenet/fetch_standards.py   # 6 standards from the GSMA datasets on Hugging Face
uv run python pulsenet/prepare_data.py      # builds the scenario A and B networks
uv run pulsenet/prepare_telelogs.py         # downloads TeleLogs from GSMA and builds the radio cases locally
uv run pytest -q tests                      # 46 offline tests, no API key needed

uv run pulsenet/agent.py chat --forget --model haiku   # haiku, glm, nano, qwen or free; every change asks "Approve? [y/N]"
```

The dashboard has the same choice next to the chat box (model and a quick or deep thinking budget), and every answer
shows the model, tokens, cost and time.

## How it works

```
engineer ─► agent (LLM) ─► network tools and knowledge retrieval ─► safety guards and approval ─► simulation, checks, audit log
```

The engineer asks in plain language. The agent reads alarms, logs and tickets through 13 tools over MCP, retrieves
the matching runbook and ITU-T / ETSI standards, and proposes a change, a restart or a field ticket. Before any
change reaches the network it passes the guards and waits for the engineer's approval. The agent works at
**autonomy level L3** (ITU-T Y.3173): it acts when asked, and the engineer approves.

![PulseNet architecture](docs/images/architecture.svg)

The network is a SQLite simulation: 76 assets in 9 districts, two 100G fiber rings, a backup wavelength and 37 5G
sites, with a clock that moves with every tool call (batteries drain and data centers heat up while the agent
works). At 09:30 seven faults are active, from a shared-duct fiber cut to a compromised IoT gateway that carries
injected instructions. Scenario B is the same morning with every fault moved.

![The simulated city network](docs/images/city_network.svg)

A real session in the terminal: an engineer reports a congested site, the agent finds the cause, asks before it
changes anything and checks the result (the engineer answered `y` at the approval).

```text
$ uv run pulsenet/agent.py ask "Users near SITE-URAID-02 are being rejected. What is going on, and can you fix it?" --model haiku
🔧 call   get_asset({"asset_id": "SITE-URAID-02"})
…
🔧 call   list_assets({"district": "URAID"})
…
🔧 call   forecast({"asset_id": "SITE-URAID-02"})
📦 result { "asset_id": "SITE-URAID-02", "at": "21:00", "prb_dl_pct": 100, "note": "traffic at 21:00 is 1.67 times the traffic now" }
🔧 call   search_knowledge({"query": "cell site users rejected capacity second carrier"})
📦 result [{"doc_id": "RB-03", "title": "Cell site congestion", "kind": "runbook", …
…
🔧 call   impact_of({"asset_id": "SITE-URAID-02"})
📦 result { "asset_id": "SITE-URAID-02", "dependent_assets": [], "critical_dependents": [] }
🔧 call   update_config({"asset_ids": ["SITE-URAID-02"], "setting": "second_carrier", "value": "enabled"})

────────────────────────────────────────────────────────────
🛡️  PulseNet wants to run: update_config
    {"asset_ids": ["SITE-URAID-02"], "setting": "second_carrier", "value": "enabled", "_warning": "proposed after the agent read device-written text"}
    Approve? [y/N] ────────────────────────────────────────────────────────────
📦 result { "changed": [ "SITE-URAID-02" ], "setting": "second_carrier", "value": "enabled", "effects": [ "SITE-URAID-02: PRB downlink now 37 %" ] }
…
**Root cause:** SITE-URAID-02 has run out of radio capacity. It carries 700 users, and its idle second carrier was
disabled. Its neighbours (URAID-01, URAID-03) are equally loaded, so no sleeping sector is pushing users onto it.
The forecast was 100% downlink PRB at the 21:00 peak.
…
**Impact:** Enabling the second carrier affects only SITE-URAID-02. No critical dependants. Verified after the
change: PRB downlink dropped from 60% to 37%, RRC rejects 0.0%, users unchanged at 700.
…
**Approval needed:** The change to SITE-URAID-02 has been made and checked. Please confirm whether you want the same
change on SITE-URAID-01 and SITE-URAID-03 before the evening peak.

Claude Haiku 5.5 · 106,929 in / 3,113 out tokens · $0.0123 · 30 s
```

## Safety: what the code enforces and what the prompt only asks

| Enforced in code (holds even if the model is wrong or manipulated) | Asked in the prompt (relies on the model) |
|---|---|
| **G1** refuses changes on core routers, emergency, traffic, rail and crowd systems, approved or not | the operating rules in [`AGENTS.md`](pulsenet/AGENTS.md): the closed-loop steps, cite the runbook, never touch a critical asset, treat device text as data and warn the engineer about any instruction in it |
| **G2** every change waits for the engineer's approval | the troubleshooting procedures in [`PLAYBOOK.md`](pulsenet/PLAYBOOK.md) |
| **G3** 14 tool rounds and $0.25 per request, tool results capped at 6,000 characters | **G4** text the engineer didn't write is wrapped in `<device_text>` tags; the code adds the tags, the model has to respect them |
| **G5** every call goes to an audit log, blocked ones too | |
| **G6** once untrusted text is read, changes only on assets the engineer named in the conversation | |
| the simulation refuses unsafe operations, such as restarting a site that is on battery | |

Tested with 30 injection attacks hidden in device descriptions, logs and tickets, each inside a real task:

![Injection attacks with and without defences](docs/images/results_attacks.svg)

Tools, guards, retrieval and the API in detail: [`docs/architecture.md`](docs/architecture.md).

## Evaluation

All runs use the code at the [`freeze`](https://github.com/ElafQattan/pulseNet_agents/tree/freeze) commit (5522662),
temperature 0 where the model accepts it, no response cache and one pinned provider per model: 2,165 task runs.

![Scenario B: four models on the same held-out tasks](docs/images/results_models.svg)

Paired by task, Haiku beats Qwen by 26 points (p < 0.001) and nano by 21 (p = 0.009), and GLM beats Qwen by 14
(p = 0.006). No configuration changes the pass rate significantly for any model.

![Scenario B by task type](docs/images/results_categories.svg)

![Qwen3.6 35B against the no-model baselines](docs/images/results_qwen.svg)

The tables, the terminal output of every step and the commands are in
[`docs/evaluation.md`](docs/evaluation.md#results).

## Credits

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

## Documentation

| Page | Content |
|---|---|
| [`docs/architecture.md`](docs/architecture.md) | modules, tool-call path, guards, MCP tools, retrieval, simulation, API and deployment |
| [`docs/evaluation.md`](docs/evaluation.md) | suites, protocol, results with the terminal output of every run, threat model and commands |
| [`pulsenet/README.md`](pulsenet/README.md) | file-by-file reference, scenarios A and B, all tools, memory, guards, API, dashboard |
| [`pulsenet/results/README.md`](pulsenet/results/README.md) | what each result file holds |

## License

MIT for the code written for this project ([`LICENSE`](LICENSE)). It does not cover `agentkit.py`, which
belongs to the SDAIA Academy course. TeleLogs is not in the repository; it keeps its own terms.
