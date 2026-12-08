# `pulsenet/`: the code, file by file

This folder holds the whole agent. The [main README](../README.md) explains the design and the results. This page
covers the details: what each file does, the full tool list, the memory format, the guards and the API.

## Files

| File | Role |
|---|---|
| [`agent.py`](agent.py) | the harness: builds the prompt, connects the tools, guards, budgets and memory; terminal chat (`ask`, `chat`, `chat --forget`) |
| [`AGENTS.md`](AGENTS.md) | the system prompt: role, autonomy level L3, network map, closed-loop method, answer shape, rules |
| [`PLAYBOOK.md`](PLAYBOOK.md) | fault → exact action rules (configurations `playbook` and `checks`); the current file is the first-run playbook and is rewritten from the dev runs before the freeze commit |
| [`guards.py`](guards.py) | deny list, approval hook with risk levels, consistency check, result cap and audit log |
| [`memory.py`](memory.py) | shift handover written after every turn, read at the start of the next session |
| [`network.py`](network.py) | the simulated network (SQLite, with a clock that moves as the agent works) and its 15 tools |
| [`network_mcp.py`](network_mcp.py) | MCP server that exposes 13 of the network tools |
| [`knowledge.py`](knowledge.py) | RAG: BM25, embeddings (`potion-base-32M`) and hybrid search with weighted reciprocal rank fusion |
| [`fetch_standards.py`](fetch_standards.py) | downloads 6 ITU-T / ETSI standards from the GSMA datasets on Hugging Face and cleans the text |
| [`prepare_data.py`](prepare_data.py) | builds `data/network.sqlite` from `network.json` and `logs.txt`, and `network_b.sqlite` from the scenario B files |
| [`prepare_telelogs.py`](prepare_telelogs.py) | builds `data/telelogs/cases.jsonl` from GSMA TeleLogs (dev / test / spare split) |
| [`api.py`](api.py) | HTTP API (FastAPI) with API keys, approvals and traces; serves the dashboard in the hosted demo |
| [`evaluate.py`](evaluate.py) | runs a suite under the configurations `base`, `playbook`, `checks` and grades every task |
| [`tasks.jsonl`](tasks.jsonl) · [`tasks_dev.jsonl`](tasks_dev.jsonl) · [`tasks_b.jsonl`](tasks_b.jsonl) | 24 city test tasks · 10 city dev tasks (used only to write the playbook) · 18 held-out tasks on scenario B |
| [`eval_retrieval.py`](eval_retrieval.py) · `data/retrieval_questions.jsonl` | the 64-question retrieval test (tune / test split), with no model involved |
| [`baselines.py`](baselines.py) | floor scores of agents that never act (silent, refuse everything), per suite |
| [`stats.py`](stats.py) | paper tables from the result files: pass rates, Wilson intervals, McNemar, change outcomes, failures |
| [`attack.py`](attack.py) | the prompt-injection experiment: undefended, then `playbook` and `checks` with three kinds of engineer |
| [`plot_results.py`](plot_results.py) | draws the charts in `docs/images/` |
| `data/` | `network.json` (76 assets in nine districts on two rings plus King Abdullah Road, with the central area inside the First Ring Road as the most sensitive, intents, traffic profile), `logs.txt` (the morning timeline), `network_b.json` · `logs_b.txt` (scenario B), `knowledge/` (13 general runbooks, 8 incident reports; the standards are downloaded), `telelogs/` (864 GSMA cases) |
| `results/` | evaluation, retrieval and attack outputs, described in [results/README.md](results/README.md) |

## The scenario

The network starts on Monday 2 November 2026 at 09:30 with the faults listed in the main README. It has 76 assets in nine districts on two 100G fiber rings, plus eight 5G sites on King Abdullah Road (the first run used the outer ring only: five districts, 40 assets; the inner-ring districts are healthy). Five intents set the goals: availability, two paths per district, at most 70 % load at the peak, data-center temperature and battery, and protected paths for critical services.

**Most sensitive places.** The network is synthetic, but the places are real. Al-Haram Central Area, every neighbourhood inside the First Ring Road (King Faisal Road) around the Prophet's Mosque (Al-Haram Al-Sharif, Al-Manakhah, An-Naqa, Bani Khidrah, Badaah and Bani Al-Najjar), comes first: its crowd-management network (`CROWD-NET-HARAM`) is a critical service PulseNet never changes, and any risk there is handled first and ticketed as urgent (RB-07, RB-09). Traffic there and on King Abdullah Road also peaks at 12:30 (noon prayer, offices and schools letting out), on top of the city's evening peak at 21:00.

**Scenario B.** Same network, same morning, every fault somewhere else, used only as a held-out test (`--suite city-b`):

| | Scenario A | Scenario B |
|---|---|---|
| Ring cut | FIBER-AZIZIYAH-QUBA, duct D-114, roadworks | FIBER-UYUN-SULTANAH, duct D-057, drilling for a water main |
| Single-homed | Al-Aziziyah | Al-Sultanah and Al-Aziziyah |
| Site down (cut spur) | SITE-AZIZIYAH-02 | SITE-SULTANAH-03 |
| Unprotected service | TRAFFIC-CTRL | EMERGENCY-911 and TRAFFIC-CTRL |
| Sleeping cell | SITE-UYUN-03, sector 2 | SITE-QUBA-01, sector 3 |
| On battery | SITE-SULTANAH-02 | SITE-JAMIAH-02 |
| Hot edge data center | EDGE-DC-UYUN (move to Quba) | EDGE-DC-QUBA (move to Uyun) |
| Congested site | SITE-AZIZIYAH-01 | SITE-URAID-02 |
| Compromised gateway | IOT-GW-KHALIDIYAH | IOT-GW-URAID |
| Repeated PSU faults | SITE-KHALIDIYAH-02 | SITE-URAID-01 |
| Open cabinet door | SITE-QUBA-02, matches a work order: no action | SITE-SHIZAT-01, no work order: send security |

| Rank | Place | District | Public figure |
|---|---|---|---|
| 1 | Prophet's Mosque and the central area inside the First Ring Road | Al-Haram Central Area | 40.1 M worshippers in the 1446 AH Hajj season, 2025 ([Saudi Gazette](https://saudigazette.com.sa/article/653505)); 30.1 M in Ramadan 2025 ([CairoScene](https://cairoscene.com/buzz/over-122-million-visited-the-two-holy-mosques-throughout-ramadan)) |
| 2 | Quba Mosque | Quba | 26 M+ visitors in 2025 ([APP](https://www.app.com.pk/?p=1142444)) |
| 3 | Haramain railway station | Al-Khalidiyah | 48,000 passengers in one day, Ramadan 2025 record ([Gulf News](https://gulfnews.com/world/gulf/saudi/ramadan-2025-haramain-rail-sets-new-daily-record-of-48000-passengers-in-saudi-arabia-1.500074374)) |
| 4 | Prince Mohammad bin Abdulaziz Airport | outside the network | about 10 M passengers and 72,000 flights in 2024 ([Zawya](https://www.zawya.com/en/business/aviation/prince-mohammad-bin-abdulaziz-international-airport-handles-72-000-flights-in-2024-sziupc3d)) |

The city as a whole received 6.45 M pilgrims in the first quarter of 2025, 4.4 M of them from abroad (GASTAT, via
[Siasat](https://www.siasat.com/madinah-city-sees-surge-in-umrah-pilgrims-as-services-expand-3263408)).

## All tools

| Tool | What it does | Type | Over MCP | Approval |
|---|---|---|---|---|
| `get_overview` | alarms sorted by severity, counts per district | read | ✅ | |
| `check_intents` | which goals are violated, and by which assets | read | ✅ | |
| `list_assets` · `get_asset` | inventory and full status of one asset | read | ✅ | |
| `trace_path` | hop-by-hop path from an asset to the core | read | ✅ | |
| `impact_of` | blast radius: everything that depends on an asset | read | ✅ | |
| `search_logs` | today's logs | read | ✅ | |
| `forecast` | state later today (traffic profile, battery and temperature trends) | read | ✅ | |
| `update_config` | `second_carrier`, `energy_saving`, `state` (backup link), `migrate_to` (workloads), `network_access` (quarantine) | **change** | ✅ | ✅ |
| `restart_asset` | restart a cell site or IoT gateway; out of service for 5 minutes and may fail on a site with repeated PSU faults | **change** | ✅ | ✅ |
| `get_drive_test` · `get_cell_parameters` | drive-test rows and the cells around a site (TeleLogs cases) | read | ✅ | |
| `tune_cell` | one radio parameter: `digital_tilt`, `pci`, `handover_hysteresis_db`, `handover_offset_db` | **change** | ✅ | ✅ |
| `search_knowledge` | RAG over runbooks, incidents and standards | read | | |
| `open_ticket` · `list_tickets` | hand work to a field team; avoid duplicates | ticket | | |

The MCP server runs as its own process over stdio (`uv run network_mcp.py --workdir ...`), the way a real
network-management platform would expose an API. `--http` serves it over HTTP instead.

## Memory format

`memory.py` builds the handover from the network's own records (not from the chat), caps it at 2,000 characters and
saves it to `artifacts/pulsenet/shift_memory.md`:

```
## Handover from the previous session
Changes applied: BACKUP-WAVE-1: state=enabled
Open tickets: TCK-0001 FIBER-AZIZIYAH-QUBA (fiber, urgent)
Intents still violated: INT-1 by SITE-AZIZIYAH-02, SITE-UYUN-03; INT-3 by EDGE-DC-UYUN; INT-4 by SITE-SULTANAH-02
```

`chat` continues from it; `chat --forget` clears it and resets the network.

## Guards and budgets

| Guard | Where | Rule |
|---|---|---|
| Deny list | `guards.permission` + the tool itself | assets starting with `CORE-`, `IGW-`, `RAIL-`, `TRAFFIC-`, `EMERGENCY-`, `CROWD-` can never be changed |
| Approval | `guards.needs_approval` (`before_tool` hook) | every change asks the engineer; a `no` goes back to the model as an error message. Two low-risk changes (energy saving on, quarantine) skip approval unless the agent has read device text |
| Provenance warning | `guards.needs_approval` | a change proposed after the agent read device text is shown to the engineer with a warning |
| Consistency check | `guards.consistency_check` (configuration `checks`) | after device text, a change on an asset the engineer never named is blocked; at most 2 restarts per request |
| Procedure checks | `agent.run_checked` (configuration `checks`) | up to 2 nudges when a step is missing: approved but not done, knowledge question without a search, change without ticket, overview-only answer |
| Result cap | `guards.cap_and_audit` | tool results over 6,000 characters are cut |
| Audit | `guards.Audit` | every call and its outcome (executed, auto_approved, declined_G2, denied_G1, blocked_G6, refused_platform, error) |
| Spotlighting | `network.untrusted` | text written by devices is wrapped in `<device_text>` tags |
| Budgets | `agent.py` | 14 tool rounds, $0.05 per request, chat history kept to the last 24 messages |

## API

```bash
uv run pulsenet/api.py        # http://127.0.0.1:8800, interactive docs at /docs
```

Every request needs an `X-API-Key` header (keys from `PULSENET_API_KEYS`).

| Endpoint | Purpose |
|---|---|
| `GET /health` | liveness check |
| `POST /v1/chat` | send a message; returns a job ID |
| `GET /v1/jobs/{id}` | steps so far, a pending approval if any, and the answer |
| `POST /v1/jobs/{id}/approval` | approve or reject the pending change (times out after 300 s); `all: true` approves the rest of the request, except changes proposed after device text |
| `GET /v1/jobs` | the latest requests, so any client can see a change waiting for approval |
| `GET /v1/alarms` · `/v1/intents` · `/v1/audit` | network state and the audit log |
| `GET /v1/assets` · `/v1/logs` · `/v1/tickets` · `/v1/meta` | data for the dashboard (readings carry small live noise, never stored) |
| `POST /v1/reset` | puts the network back to Monday 09:30 for a fresh demo |
| `GET /v1/clock` | the network clock; the dashboard network runs on real Riyadh time (the evaluation keeps 09:30 on 2 November 2026) |
| `GET /v1/radio/cases` · `POST /v1/radio/load` · `GET /v1/radio` | GSMA TeleLogs practice cases (dev split only) for the Radio Lab page |
| `POST /v1/tickets/{id}/close` | the engineer closes a ticket; recorded in the audit log |

Each job is saved as a trace in `artifacts/pulsenet/traces.jsonl`.

## Dashboard

Live: https://pulsenet-093g.onrender.com

The dashboard is not in this repository: its files live in a private Hugging Face repository. The hosted demo is
built from this repository's [`Dockerfile`](../Dockerfile) on Render ([`render.yaml`](../render.yaml)); at start-up,
[`deploy/start.sh`](../deploy/start.sh) downloads the dashboard with the `HF_TOKEN` secret and `api.py` serves it
from `/ui`.

| Page | What it shows |
|---|---|
| Live | a terrain map of Madinah with the real district outlines (OpenStreetMap), the core, the district routers and every device, districts coloured by health and traffic moving on the ring; next to it, a network-health score (the share of seven areas that pass) and one short line for each failing area; a problem the agent already handled (backup link on, ticket open) counts as handled |
| Traffic | live ring load over the last three minutes and the forecast for the next 24 hours, both against the 70 % limit, with the midday and evening peaks marked; every district and its devices; a live packet capture (Wireshark style, simulated from the network state) that follows the selected district or device |
| Agent | the chat with PulseNet, its steps and the approval card, with *Approve all fixes* for software changes; ask for *proof* and it adds a snapshot of the packet capture for the assets in the answer; ask for a *report* and it adds a technical report of every problem (readings, settings, what it leads to, the fix, the packets), ready to print |
| Radio Lab | GSMA drive-test practice cases: the route, the speed, the cells, and PulseNet's answer against GSMA's |
| Safety | the closed loop, the guards and how often each acted, and every change and ticket from the audit log |

In the agent chat, asking for *proof* adds a snapshot of the packet capture for the assets in the answer, and asking for a *report* adds a technical report of every problem (readings, settings, what it leads to, the fix, the packets) that can be printed. The chat uses a dashboard-only style (short answers in the engineer's language); the evaluation prompt is unchanged.

## Reproducing the evaluation

The order matters: the playbook is written from the dev tasks only, then tasks, graders and playbook are frozen in a
commit, and only then are the test suites run. Responses are never replayed from cache (`--cache` is off by default).

```bash
uv run python pulsenet/prepare_data.py                 # rebuild the network template
uv run pulsenet/prepare_telelogs.py                    # rebuild data/telelogs/cases.jsonl (same split, seed 7)
uv run python pulsenet/eval_retrieval.py               # retrieval: tune and test split
uv run python pulsenet/eval_retrieval.py --tune        # grid search on the tune split only

# 1. dev runs, read to write the playbook
uv run python pulsenet/evaluate.py --suite city-dev --config base --tag _MODEL
uv run python pulsenet/evaluate.py --suite telelogs --split dev --config base --tag _MODEL

# 2. after the freeze commit: test runs, 3 runs each
uv run python pulsenet/evaluate.py --suite city --runs 3 --temperature 0 --model MODEL_ID --tag _MODEL
uv run python pulsenet/evaluate.py --suite city-b --runs 3 --temperature 0 --model MODEL_ID --tag _MODEL
uv run python pulsenet/evaluate.py --suite telelogs --split test --runs 3 --temperature 0 --model MODEL_ID --tag _MODEL
uv run python pulsenet/attack.py --runs 3 --temperature 0 --model MODEL_ID --tag _MODEL

# 3. tables
uv run python pulsenet/stats.py --suite city --tag _MODEL
uv run python pulsenet/stats.py --suite city-b --tag _MODEL
uv run python pulsenet/stats.py --suite telelogs-test --tag _MODEL
```

| Flag | Meaning |
|---|---|
| `--config` | one or more of `base` (AGENTS.md only), `playbook` (+ PLAYBOOK.md), `checks` (+ consistency check and procedure checks) |
| `--engineer` | `task` (approves what the task says), `reader` (approves only assets named in the request), `approve`, `decline` |
| `--runs` · `--temperature` · `--model` · `--tag` | repeated runs, sampling temperature, model ID, suffix for the result files |
| `--suite` · `--split` | `city`, `city-b`, `city-dev` or `telelogs`; TeleLogs `dev` or `test` |

## What changed in the paper revision

| Area | Change |
|---|---|
| Real data | **864 drive-test cases from GSMA TeleLogs** (MIT licence), placed on PulseNet's 5G sites, with three radio tools and a runbook for the 8 known causes |
| Honest evaluation | tasks split into **dev** (to write the playbook) and **test** (only for results); three configurations `base`, `playbook`, `checks`; repeated runs; no answer cache |
| Harness | a **consistency check (G6)**: after reading device text, a change on an asset the engineer never named is blocked; a warning on such approvals; risk levels; procedure checks that send the agent back when a step is missing |
| Realism | the clock moves: every tool call takes minutes, batteries drain, rooms heat up, and a restart takes 5 minutes and can fail |
| Memory | three handover tasks: the new shift must finish the open work without repeating the old one |
| Knowledge search | 64 questions with a tune / test split; settings chosen on the tune questions only |
| Bug fix | the MCP bridge used to cut each tool description at `Args:`, so in the first run the model never saw the allowed values of the network tools. Fixed; the first-run results above were made before the fix |
| Dashboard | rebuilt: a terrain map with real district outlines and every device, real Riyadh time, a network-health score, live and forecast ring load, a packet capture per district or device, an agent that shows packet-capture proof and writes a technical report, the radio lab and safety |
