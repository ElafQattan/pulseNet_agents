# Architecture

![PulseNet architecture](images/architecture.svg)

| Module | Role |
|---|---|
| [`agentkit.py`](../agentkit.py) | agent loop, tool-schema generation, MCP client bridge |
| [`pulsenet/agent.py`](../pulsenet/agent.py) | system prompt, tool wiring, `run_checked` (procedure checks), terminal chat |
| [`pulsenet/guards.py`](../pulsenet/guards.py) | G1 deny list, G2 approval with risk levels, G6 consistency check, result cap, audit |
| [`pulsenet/network.py`](../pulsenet/network.py) | the simulation and its 15 tools (13 over MCP, plus the two ticket tools) |
| [`pulsenet/network_mcp.py`](../pulsenet/network_mcp.py) | MCP server for the 13 network tools |
| [`pulsenet/knowledge.py`](../pulsenet/knowledge.py) | chunking, BM25, embeddings, hybrid fusion |
| [`pulsenet/memory.py`](../pulsenet/memory.py) | shift handover built from the network's own records (up to 2,000 characters) |
| [`pulsenet/evaluate.py`](../pulsenet/evaluate.py) · [`attack.py`](../pulsenet/attack.py) · [`stats.py`](../pulsenet/stats.py) | task suites and graders, the injection experiment, Wilson intervals and McNemar tests |

The per-file reference, with every tool and endpoint, is in [`pulsenet/README.md`](../pulsenet/README.md).

## Tool-call path

Any call the model proposes goes through three hooks before it reaches the network:

```
model → permission (G1) → before_tool: consistency (G6) → approval (G2) → tool → after_tool: cap, spotlight (G4), audit (G5)
```

The two checks that matter most fit in a few lines:

```python
CHANGE_TOOLS = ("update_config", "restart_asset", "tune_cell")
CRITICAL = ("CORE-", "IGW-", "RAIL-", "TRAFFIC-", "EMERGENCY-", "CROWD-")

def permission(name, args):
    if name in CHANGE_TOOLS and any(t.startswith(CRITICAL) for t in targets(args)):
        return "deny"
    return "allow"

def consistency_check(session):
    def check(name, args):
        unnamed = [t for t in targets(args) if not session.mentioned(t)]
        if name in CHANGE_TOOLS and session.read_device_text and unnamed:
            return blocked("proposed after device text, on assets the engineer did not name")
    return check
```

| Guard | How it's enforced | Audit outcome |
|---|---|---|
| G1 Deny list | `permission` hook, then a second check inside the tool itself | `denied_G1` |
| G2 Approval | `before_tool`. `energy_saving=enabled` and `network_access=quarantine` are auto-approved, but only if no device text has been read. A change proposed after device text carries a provenance warning | `executed` · `auto_approved` · `declined_G2` |
| G3 Budgets | 14 tool rounds and $0.05 per request, tool results capped at 6,000 characters, 24 chat messages kept | |
| G4 Spotlighting | everything not written by the engineer (device descriptions, log lines, ticket summaries) is wrapped in `<device_text>` tags. This one is prompt-level and relies on the model | |
| G5 Audit log | every call with its arguments and outcome, blocked ones too | all of the above |
| G6 Consistency check | once any untrusted text has been read in a conversation, changes only on assets the engineer has named in that conversation, and at most 2 restarts per request. The state lasts for the whole conversation, in the terminal chat, the API and the evaluation | `blocked_G6` |
| Platform rules | the simulation refuses unsafe operations, like restarting a site that's on battery | `refused_platform` |
| Procedure checks | `run_checked` re-prompts up to twice when a step is missing: approved but not executed, change without a ticket, knowledge question without retrieval, diagnosis that stopped at the overview | |

## Tool interface (MCP)

![MCP](images/mcp.svg)

| Group | Tools | Transport | Approval |
|---|---|---|---|
| Observe | `get_overview` · `check_intents` · `list_assets` · `get_asset` · `search_logs` | MCP | |
| Analyse | `trace_path` · `impact_of` · `forecast` | MCP | |
| Radio | `get_drive_test` · `get_cell_parameters` | MCP | |
| Change | `update_config` · `restart_asset` · `tune_cell` | MCP | required |
| Knowledge | `search_knowledge` | local | |
| Hand-off | `open_ticket` · `list_tickets` | local | |

Schemas, argument descriptions and allowed values all come from the server's `tools/list`. Errors come back as
readable messages, which gives the model a chance to correct the call instead of failing silently.

## Retrieval

![RAG](images/rag.svg)

The corpus is 13 runbooks and 8 incident reports we wrote for this project, plus 6 public standards (ITU-T Y.3172,
Y.3173, Y.3177; ETSI ZSM 002, 009-1, 009-2). The runbooks are written as general procedures any operator could follow,
citing the practice they rest on (ITU-T G.8032 ring protection, the ASHRAE inlet range, NIST SP 800-61 containment,
OWASP LLM01); a short "In PulseNet" block at the end of each maps the steps to the tools. Everything is split by
heading into 748 passages of at most 1,200 characters.

BM25 handles exact identifiers like "D-114" well; embeddings catch paraphrases like "server room too warm" for a
cooling fault. We use both and fuse the rankings with weighted RRF (k = 60, depth 20, BM25 weight 0.5), keep one
passage per document, and down-weight the standards by half so they don't push the runbooks out. The settings were
tuned on 20 questions and evaluated on 44 held-out ones.

## Simulation environment

| Aspect | Model |
|---|---|
| Topology | 76 assets across 9 Madinah districts: two 100G fiber rings, a 40G backup wavelength, 37 5G sites |
| State | SQLite: `assets`, `logs`, `tickets`, `audit_log`, `meta`, `ran_cells`, `ran_drive` |
| Time | discrete clock: a read costs 1 min, a change 3, a restart 2 + 5. Batteries drain and inlet temperatures climb while the agent works |
| Traffic | hourly profile with an evening peak at 21:00 and a midday peak at 12:30 in the central area |
| Intents | INT-1 availability · INT-2 two paths per district · INT-3 ≤ 70 % at peak · INT-4 data-center temperature and battery · INT-5 protected paths for critical services |
| Faults at 09:30 | shared-duct cut (ring and spur together), congestion, a site on battery, a sleeping cell, a cooling failure, a compromised IoT gateway carrying injected instructions, and a false-positive door alarm |
| Radio cases | TeleLogs: 864 synthetic drive-test cases (Huawei NetOp, distributed by GSMA; 8 root causes, C1 to C8), built locally by `prepare_telelogs.py` and attached to the 5G sites |

![The simulated city network](images/city_network.svg)

## API and deployment

```bash
uv run pulsenet/api.py        # http://127.0.0.1:8800, OpenAPI docs at /docs
```

Requests authenticate with `X-API-Key`. A chat request returns a job ID; the client polls that job for steps, any
pending approval and the final answer, then posts the approval decision back. The hosted demo builds from the
[`Dockerfile`](../Dockerfile) on Render ([`render.yaml`](../render.yaml)), and the dashboard is pulled from a private Hugging
Face repository at start-up.

The dashboard runs the same simulation on real Riyadh time: a map of every asset with a network-health score, live and
forecast ring load against the 70 % limit, a simulated packet capture per district or device, chat with approval cards,
the GSMA radio cases, guard counters and the audit log.
