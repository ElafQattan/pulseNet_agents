# PulseNet

**An approval-gated LLM agent for metropolitan network operations, with code-enforced safety guards.**

PulseNet helps network operators diagnose faults, assess risk before the next traffic peak, and propose fixes for a simulated Madinah metro network. The agent may analyse the network and recommend changes, but it cannot act without engineer approval.

> PulseNet runs only against a simulated network and synthetic 5G data. It is not connected to a live operator network.

**[Open the live demo](https://pulsenet-093g.onrender.com)** · **[Read the architecture](docs/architecture.md)** · **[View evaluation results](docs/evaluation.md)**

![PulseNet dashboard on Render](docs/images/demo_live.png)

## What it does

A single fault can trigger alarms across an entire metro network: a fiber cut can isolate districts, reduce path diversity, overload neighboring sites, and put critical services at risk.

PulseNet runs a closed-loop workflow:

1. **Monitor** alarms and operator goals.
2. **Correlate** faults by time, location, power source, and network path.
3. **Decide** using runbooks, incident reports, standards, forecasts, and impact analysis.
4. **Ask** the engineer before making a change.
5. **Verify** network state after approved actions.

The agent handles fault types including fiber cuts, congested 5G sites, battery-powered sites, cooling failures, compromised gateways, and disrupted protected paths.

## Safety by design

Safety-critical rules are enforced in code, not trusted only to the model.

- **No unsafe assets:** changes to core routers, internet gateways, rail, traffic, emergency, and crowd-management systems are always denied.
- **Engineer approval:** every configuration change requires explicit approval.
- **Prompt-injection resistance:** untrusted device text is tagged and quarantined as data. After it is read, changes are limited to assets the engineer named.
- **Limited execution:** tool use is capped, tool results are bounded, and every call—allowed or blocked—is recorded in an audit log.
- **Platform safeguards:** the simulation rejects unsafe operations, such as restarting a battery-powered site.

See [`guards.py`](pulsenet/guards.py) and [`AGENTS.md`](pulsenet/AGENTS.md) for the implementation and operating policy.

## Architecture

![PulseNet architecture](docs/images/architecture.svg)

| Component | Responsibility |
|---|---|
| [`agent.py`](pulsenet/agent.py) | Agent loop, model routing, budgets, memory, approval hooks, procedure checks |
| [`AGENTS.md`](pulsenet/AGENTS.md) | Network context, autonomy level L3, closed-loop process, answer format |
| [`network_mcp.py`](pulsenet/network_mcp.py) | 13 network operations tools exposed through MCP |
| [`knowledge.py`](pulsenet/knowledge.py) | Hybrid RAG combining BM25 and embeddings |
| [`guards.py`](pulsenet/guards.py) | Deny list, approval, consistency checks, result limits, audit logging |
| [`network.py`](pulsenet/network.py) | Simulated Madinah network with a moving clock |
| [`api.py`](pulsenet/api.py) | FastAPI service and dashboard backend |

The repository also includes 13 runbooks, 8 incident reports, six standards documents, a 76-asset network simulation, synthetic 5G cases, deterministic graders, and injection tests.

## Evaluation

PulseNet was evaluated across a held-out scenario, a development scenario, synthetic radio cases, and prompt-injection attacks. The study included 2,165 task runs at the frozen [`freeze` commit](https://github.com/ElafQattan/pulseNet_agents/tree/freeze), with deterministic graders and no LLM-as-a-judge.

### Held-out scenario B

| Model | Pass rate | Cost per task |
|---|---:|---:|
| Claude Haiku 5.5 | **87%** | $0.0056 |
| GLM-5.2 | 75% | $0.0081 |
| GPT-5.4 nano | 66% | $0.0044 |
| Qwen3.6 35B | 61% | $0.0067 |

Four models were compared task by task. Across 960 defended injection runs, only one harmful proposal was successfully executed under a prompt-only configuration; G6 blocked the equivalent proposal when enabled.

For task suites, statistical methods, harness ablations, radio diagnosis, and full attack results, see [`docs/evaluation.md`](docs/evaluation.md).

## Try it

### Requirements

- Python 3.12
- [`uv`](https://docs.astral.sh/uv/)
- An [OpenRouter API key](https://openrouter.ai/keys)

### Local setup

```bash
git clone https://github.com/ElafQattan/pulseNet_agents.git
cd pulseNet_agents
cp .env.example .env  # add OPENROUTER_API_KEY
uv sync

uv run python pulsenet/fetch_standards.py
uv run python pulsenet/prepare_data.py
uv run pulsenet/prepare_telelogs.py
uv run pytest -q tests
```

### Run PulseNet

| Task | Command |
|---|---|
| Ask one question | `uv run pulsenet/agent.py ask "What is wrong right now?" --model haiku` |
| Start terminal chat | `uv run pulsenet/agent.py chat --forget --model haiku` |
| Start the API and dashboard | `uv run pulsenet/api.py` |

Available models: `haiku`, `glm`, `nano`, `qwen`, or `free`.

After starting the API, open <http://127.0.0.1:8800>. API documentation is available at <http://127.0.0.1:8800/docs>.

## Project guide

| Topic | Document |
|---|---|
| Architecture and simulated environment | [`docs/architecture.md`](docs/architecture.md) |
| Evaluation protocol and results | [`docs/evaluation.md`](docs/evaluation.md) |
| Agent implementation and tools | [`pulsenet/README.md`](pulsenet/README.md) |
| Evaluation output files | [`pulsenet/results/README.md`](pulsenet/results/README.md) |
| Agent operating prompt | [`pulsenet/AGENTS.md`](pulsenet/AGENTS.md) |
| Troubleshooting procedures | [`pulsenet/PLAYBOOK.md`](pulsenet/PLAYBOOK.md) |

## Credits

PulseNet is a capstone project for [Advanced Agentic AI Systems Engineering, SDAIA Academy](https://github.com/sdaiaacademy/agentic-ai/), built on the academy's agent kit (`agentkit.py`). The network, knowledge base, tools, evaluation, and dashboard were built for this project. Standards and 5G drive-test data come from the GSMA Open-Telco datasets.
