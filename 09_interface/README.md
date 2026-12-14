# 9. Interface

How an engineer uses PulseNet: the terminal, an HTTP API and a web dashboard, hosted as a public demo.

**Uses:** [4. Agent](../04_agent/) · [5. Guards](../05_guards/) · [6. Memory](../06_memory/) · [1. Network](../01_network/) for the dashboard data.

## Files

| File | Role |
|---|---|
| [`api.py`](api.py) | HTTP API (FastAPI): chat jobs, approvals, network data; serves the dashboard from `ui/` |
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
- **API:** every request needs an `X-API-Key` header. A chat returns a job ID; the client polls it and posts the approval back. Approvals time out after 300 s. Each job is saved as a trace. Every endpoint is listed at `/docs` (OpenAPI).
- **Dashboard:** Live shows the map of Madinah with the 13 district boundaries from OpenStreetMap, every device and link
  coloured by its state, the alarms the network raises and the five operator intents; Agent is the chat with approval
  cards (the change record and any device-text warning); Safety shows the guards, waiting approvals and every change
  and ticket from the audit log. The dashboard only shows what the network reports; it does not compute problems of
  its own.
- **Demo network:** each start or reset builds a new live incident from the current time (seeds from 20,000, outside
  dev, test and the attacks): two or three problems at once, one of them a chain where one problem causes the next
  ([1. Network](../01_network/#cases)).
- **Hosting:** Render builds from the `Dockerfile` (free plan, 512 MB). The public demo uses a free model, and the paid
  models are off there. It searches the knowledge base with BM25, because the embedding and reranking models did not fit in
  512 MB next to the API; locally the default hybrid search is used.
  It accepts the default key `dev-key-1` on purpose, so anyone can try it: the most a visitor can do is use the free model,
  approve changes on the simulated network, or reset it. A private deployment sets its own keys in `PULSENET_API_KEYS`.

![A change waiting for approval, with its change record](images/demo_chat_approval.png)

![Safety page: the closed loop, the waiting approval and the guards](images/demo_safety.png)


## Environment variables

| Variable | Purpose |
|---|---|
| `OPENROUTER_API_KEY` | every model call (required) |
| `AGENT_MODEL` · `AGENT_FALLBACKS` | the free model and its backups |
| `PULSENET_PAID_MODELS` | lets the chat use the paid models (`1` locally, `0` on Render) |
| `PULSENET_RETRIEVAL` | knowledge search method: `hybrid` (default), `rerank`, `dense` or `bm25` (Render) |
| `PULSENET_API_KEYS` | keys the API accepts (default `dev-key-1`) |
| `AGENT_CACHE` | replays identical model requests from disk (default `0`) |
| `HF_TOKEN` | read token for the private dashboard repository (Render only) |

`.env` is git-ignored; no key is stored in the code or on GitHub.
