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
- **Dashboard:** Live map of Madinah with district health, Traffic with the 24-hour forecast, the Agent chat with approval cards, Radio Lab with GSMA drive tests, and Safety with every change and ticket from the audit log.
- **Hosting:** Render builds from the `Dockerfile` (free plan). The public demo uses a free model; the paid models are off there.
  It accepts the default key `dev-key-1` on purpose, so anyone can try it: the most a visitor can do is use the free model,
  approve changes on the simulated network, or reset it. A private deployment sets its own keys in `PULSENET_API_KEYS`.

![PulseNet in the terminal](images/terminal_chat.png)

![Agent chat waiting for approval](images/demo_chat_approval.png)

![Agent answer after the approval](images/demo_chat_answer.png)

![Traffic page](images/demo_traffic.png)

## Environment variables

| Variable | Purpose |
|---|---|
| `OPENROUTER_API_KEY` | every model call (required) |
| `AGENT_MODEL` · `AGENT_FALLBACKS` | the free model and its backups |
| `PULSENET_PAID_MODELS` | lets the chat use the paid models (`1` locally, `0` on Render) |
| `PULSENET_API_KEYS` | keys the API accepts (default `dev-key-1`) |
| `AGENT_CACHE` | replays identical model requests from disk (default `0`) |
| `HF_TOKEN` | read token for the private dashboard repository (Render only) |

`.env` is git-ignored; no key is stored in the code or on GitHub.
