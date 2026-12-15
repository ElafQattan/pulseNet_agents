# 9. Interface

How an engineer uses PulseNet: the terminal, an HTTP API and a web dashboard, hosted as a public demo.

**Uses:** [4. Agent](../04_agent/) · [5. Guards](../05_guards/) · [6. Memory](../06_memory/) · [1. Network](../01_network/) for the dashboard data.

## Files

| File | Role |
|---|---|
| [`api.py`](api.py) | HTTP API (FastAPI): chat jobs, approvals, network data, traffic, history, evidence files and the evaluation results; serves the dashboard from `ui/` when that folder is there (it is not in Git; `start.sh` downloads it), and otherwise opens `/docs` |
| [`start.sh`](start.sh) | on the server: downloads the dashboard from a private Hugging Face repository, then starts the API |
| [`../Dockerfile`](../Dockerfile) · [`../render.yaml`](../render.yaml) | the image and the Render service of the [demo](https://pulsenet-093g.onrender.com) |
| [`.env.example`](.env.example) | every environment variable, with its purpose |

```mermaid
sequenceDiagram
    participant D as Dashboard
    participant API as api.py
    participant A as Agent
    D->>API: POST /v1/chat (message, model)
    API-->>D: job ID
    API->>A: run in the background
    loop until the job is done
        D->>API: GET /v1/jobs/{id}
        API-->>D: steps, pending approval, answer
    end
    D->>API: POST /v1/jobs/{id}/approval
    API->>A: approved or rejected
```

## How it works

- **Terminal:** `04_agent/agent.py ask` or `chat`; the engineer types `y` at each approval.
- **API:** every request needs an `X-API-Key` header. A chat returns a job ID; the client polls it and posts the approval back. Approvals time out after 300 s. An approval can also cover the rest of the request (`Approve all fixes` in the dashboard): the later changes of that request then run without asking, except a change whose target is named in device text, which still asks on its own. Each job is saved as a trace. Every endpoint is listed at `/docs` (OpenAPI).
- **Dashboard:** six pages.
  - *Live network:* the map of Madinah with the boundaries of its 20 districts from OpenStreetMap and the airport, every device and link
    coloured by its state, the incidents with what caused what, the alarms, the five operator intents and the tickets
    the field teams work on.
  - *Agent:* the chat. The engineer picks the model (Claude Haiku 5.5, GPT-6 Luna, Gemma 4 31B, Nemotron 3 Ultra or the
    free model) and quick or deep thinking; approval cards show the change record and any device-text warning; the side
    lists the open problems to ask about and the earlier requests.
  - *Traffic:* link utilisation, load by district, the gateways and core, the traffic flows through any asset, the daily
    demand curve and trends of alarms and traffic, one sample each network minute.
  - *Logs & evidence:* every log line (search by text, asset and level), the change history, every agent action, the
    tickets, the evidence files (saved by the agent or by the engineer from the page) and every conversation with its
    tool calls.
  - *Results:* the evaluation tables, the charts, and the output of every run: the console lines, each task's result,
    and its request, tool calls and final answer.
  - *Safety:* the closed loop, the guards and how often each acted.

  The dashboard only shows what the network and the result files report; it does not compute problems of its own.
- **Demo network:** each start or reset builds a new live incident from the current time (seeds from 20,000, outside
  dev, test and the attacks): two or three problems at once, one of them a chain where one problem causes the next
  ([1. Network](../01_network/#cases)). The network keeps running: every 12 network minutes, while it has fewer than 30
  alarms, a new problem starts in a district that has none, and a field team repairs every ticket the agent opened about
  5 minutes earlier. A fix the engineer approves takes effect at once, so the alarms clear as the agent works.
- **Hosting:** Render builds from the `Dockerfile` (free plan, 512 MB). The public demo uses a free model, and the paid
  models are off there. It searches the knowledge base with BM25, because the embedding and reranking models did not fit in
  512 MB next to the API; locally the default hybrid search is used.
  It accepts the default key `dev-key-1` on purpose, so anyone can try it: the most a visitor can do is use the free model,
  approve changes on the simulated network, or reset it. A private deployment sets its own keys in `PULSENET_API_KEYS`.

![Agent page: a change waiting for approval, with its change record and blast radius](images/demo_chat_approval.png)

![Safety page: the closed loop and the guards, with how often each acted](images/demo_safety.png)


## Environment variables

| Variable | Purpose |
|---|---|
| `OPENROUTER_API_KEY` | every model call (required) |
| `AGENT_MODEL` · `AGENT_FALLBACKS` | the free model and its backups |
| `PULSENET_PAID_MODELS` | lets the chat use the paid models (`1` locally, `0` on Render) |
| `PULSENET_RETRIEVAL` | knowledge search method: `hybrid` (default), `rerank`, `dense` or `bm25` (Render) |
| `PULSENET_API_KEYS` | keys the API accepts (default `dev-key-1`) |
| `AGENT_CACHE` | replays identical model requests from disk (default `0`) |
| `HF_TOKEN` | read token for the private dashboard repository; without it the API runs with no dashboard, unless `09_interface/ui/` is already there |

`.env` is git-ignored; no key is stored in the code or on GitHub.
