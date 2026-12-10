# 10. Interface

| File | Role |
|---|---|
| [`api.py`](../pulsenet/10_interface/api.py) | HTTP API (FastAPI): chat jobs, approvals, network data; serves the dashboard from `ui/` |
| [`Dockerfile`](../Dockerfile) | image for the hosted demo: installs, downloads the standards and TeleLogs, builds the networks |
| [`render.yaml`](../render.yaml) | Render service definition |
| [`deploy/start.sh`](../deploy/start.sh) | pulls the dashboard from a private Hugging Face repository at start-up, then starts the API |
| [`.env.example`](../.env.example) | every environment variable, with its purpose |

## Environment variables

| Variable | Purpose | Default |
|---|---|---|
| `OPENROUTER_API_KEY` | every model call | required |
| `AGENT_MODEL` · `AGENT_FALLBACKS` | the free model and its backups (at most 3 models per request) | see `.env.example` |
| `PULSENET_PAID_MODELS` | lets the chat use the paid models (off on Render, so the public demo uses the free model) | `1` locally, `0` on Render |
| `PULSENET_API_KEYS` | keys the API accepts in `X-API-Key` | `dev-key-1` |
| `AGENT_CACHE` | replays identical model requests from disk | `0` |
| `HF_TOKEN` | read token for the private dashboard repository (Render only) | none |

`.env` is git-ignored; no key is stored in the code or on GitHub.

## Terminal

![PulseNet in the terminal](images/terminal_chat.png)

The engineer answered `y` at the approval; `…` marks lines left out.

## API

Every request needs an `X-API-Key` header. A chat request returns a job ID; the client polls the job for steps, any
pending approval and the answer, then posts the approval decision back.

| Endpoint | Purpose |
|---|---|
| `GET /health` | liveness check |
| `GET /v1/models` | the models the chat can use, the default, and the tokens and cost so far |
| `POST /v1/chat` | send a message, with an optional `model` and `thinking` (`quick` or `deep`); returns a job ID |
| `GET /v1/jobs/{id}` | steps so far, a pending approval if any, the answer, and its model, tokens, cost and time |
| `POST /v1/jobs/{id}/approval` | approve or reject the pending change (times out after 300 s); `all: true` approves the rest of the request, except changes proposed after device text |
| `GET /v1/jobs` | the latest requests, so any client can see a change waiting for approval |
| `GET /v1/alarms` · `/v1/intents` · `/v1/audit` | network state and the audit log |
| `GET /v1/assets` · `/v1/logs` · `/v1/tickets` · `/v1/meta` | data for the dashboard (readings carry small live noise, never stored) |
| `POST /v1/reset` | puts the network back to Monday 09:30 |
| `GET /v1/clock` | the network clock; the dashboard network runs on real Riyadh time (the evaluation keeps 09:30 on 2 November 2026) |
| `GET /v1/radio/cases` · `POST /v1/radio/load` · `GET /v1/radio` | GSMA TeleLogs practice cases (dev split only) for the Radio Lab page |
| `POST /v1/tickets/{id}/close` | the engineer closes a ticket; recorded in the audit log |

Each job is saved as a trace in `artifacts/pulsenet/traces.jsonl`.

## Dashboard

| Page | What it shows |
|---|---|
| Live | terrain map of Madinah with the real district outlines (OpenStreetMap), the core, the district routers and every device, districts coloured by health; a network-health score (the share of seven areas that pass) and one line per failing area |
| Traffic | live ring load over the last three minutes and the 24-hour forecast against the 70% limit, with the midday and evening peaks; every district and its devices; a simulated packet capture that follows the selected district or device |
| Agent | the chat, with the model and thinking choice; its steps and the approval card (*Approve all fixes* for software changes); model, tokens and cost under every answer. *Proof* adds a packet-capture snapshot for the assets in the answer; *report* adds a printable technical report of every problem |
| Radio Lab | GSMA drive-test practice cases: route, speed, cells, and the agent's answer against GSMA's |
| Safety | the closed loop, the guards and how often each acted, every change and ticket from the audit log |

![Traffic page](images/demo_traffic.png)

![Agent chat waiting for approval](images/demo_chat_approval.png)

![Agent answer after the approval](images/demo_chat_answer.png)

## Hosting

The [demo](https://pulsenet-093g.onrender.com) builds from the `Dockerfile` on Render (free plan). At start-up `deploy/start.sh` downloads the dashboard
files from the private Hugging Face repository with `HF_TOKEN`, and `api.py` serves them from `/ui`. A dashboard-only
change therefore needs a redeploy.
