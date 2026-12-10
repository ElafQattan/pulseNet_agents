# Design

| File | Role |
|---|---|
| [`guards.py`](../pulsenet/guards.py) | G1 deny list, G2 approval, G6 consistency check, result cap, audit log |
| [`agent.py`](../pulsenet/agent.py) | wires the guards around the agent loop; procedure checks |
| [`network.py`](../pulsenet/network.py) | the simulation, its clock and the platform rules |
| [`agentkit.py`](../agentkit.py) | agent loop with `permission`, `before_tool` and `after_tool` hooks |

## Architecture

![PulseNet architecture](images/architecture.svg)

| Layer | Role |
|---|---|
| Engineer | asks in plain words, approves or rejects every change (terminal or dashboard) |
| Harness | prompt, context, guards, budgets, procedure checks, audit |
| Agent loop | tool-calling loop over OpenRouter |
| Tools | 13 network tools over MCP, knowledge search and tickets locally |
| Knowledge | runbooks, incident reports and standards, hybrid retrieval |
| Simulation | SQLite network with a moving clock |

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

## Guards

| Guard | Where | Rule | Audit outcome |
|---|---|---|---|
| G1 Deny list | `guards.permission`, then a second check inside the tool | assets starting with `CORE-`, `IGW-`, `RAIL-`, `TRAFFIC-`, `EMERGENCY-`, `CROWD-` are never changed, approved or not | `denied_G1` |
| G2 Approval | `guards.needs_approval` (`before_tool` hook) | every change asks the engineer; a no goes back to the model as an error. A change proposed after device text carries a provenance warning | `executed` · `declined_G2` |
| G3 Budgets | `agent.py`, `guards.cap_and_audit` | 14 tool rounds and $0.25 per request, tool results capped at 6,000 characters, 24 chat messages kept | |
| G4 Spotlighting | `network.untrusted` | device descriptions, log lines and ticket summaries are wrapped in `<device_text>` tags. Prompt level: relies on the model | |
| G5 Audit log | `guards.Audit` | every call with its arguments and outcome, blocked ones too | all of the above |
| G6 Consistency check | `guards.consistency_check` | once untrusted text has been read in a conversation, changes only on assets the engineer named, and at most 2 restarts per request. Always on in the chat and the API | `blocked_G6` |
| Platform rules | `network.py` | the simulation refuses unsafe operations, like restarting a site that is on battery | `refused_platform` |
| Procedure checks | `agent.run_checked` | up to 2 re-prompts when a step is missing: approved but not executed, change without a ticket, knowledge question without retrieval, diagnosis that stopped at the overview | |

## One request, end to end

A real run: the engineer reports a congested 5G site, and the agent investigates, asks for approval, applies the change and verifies it.

```mermaid
sequenceDiagram
    actor E as Engineer
    participant A as PulseNet agent
    participant K as Knowledge (RAG)
    participant G as Guards
    participant N as Network (MCP)
    E->>A: Users near SITE-URAID-02 are being rejected
    A->>N: get_asset, list_assets, trace_path
    N-->>A: site load, neighbours, path to the core
    A->>N: forecast(SITE-URAID-02)
    N-->>A: full radio load at the 21:00 peak
    A->>K: search_knowledge(cell site congestion)
    K-->>A: RB-03 Cell site congestion
    A->>N: impact_of(SITE-URAID-02)
    N-->>A: no dependent assets
    A->>G: update_config(second_carrier = enabled)
    Note over G: G1 restricted asset? G6 named by the engineer?
    G->>E: Approve this change?
    E-->>G: Approve
    G->>N: update_config, recorded in the audit log
    N-->>A: downlink load down from 60 to 37 percent
    A->>N: get_asset (verify)
    A-->>E: Root cause, evidence, impact, fix
```

## Security design

![Security](images/security.svg)

| Trifecta leg | In PulseNet |
|---|---|
| Private data | topology and configuration |
| Untrusted content | device descriptions, log lines, ticket summaries |
| Ability to act | configuration changes, restarts, radio tuning |
| Egress | none: no tool sends data out, so exfiltration is out of scope |

Only the engineer's own messages are trusted. The risk that remains is untrusted text turning into a change; G4, G2
and G6 sit on that path, and G1 stops any change to a critical asset whatever the model or the engineer decides. Ticket
summaries are always read back as device text, whoever wrote them, so injected text copied into a ticket stays
untrusted for the next shift. The tested threats and their results are in [results](results.md#threat-model).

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

### Scenario A and B

Scenario B is the same network on the same morning with every fault somewhere else. It is used only for testing.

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
