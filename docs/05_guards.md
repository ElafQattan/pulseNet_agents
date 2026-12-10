# 5. Guards

| File | Role |
|---|---|
| [`guards.py`](../pulsenet/05_guards/guards.py) | G1 deny list, G2 approval, G6 consistency check, result cap, audit log; `agent.run()` puts them in the hooks of the loop |

## Tool-call path

Any call the model proposes goes through three hooks before it reaches the network:

```mermaid
flowchart LR
  M["model proposes<br/>a tool call"] --> G1{"permission<br/>G1 deny list"}
  G1 -- critical asset --> D1["denied_G1"]
  G1 -- allow --> G6{"before_tool<br/>G6 consistency"}
  G6 -- unnamed asset after device text --> D6["blocked_G6"]
  G6 -- pass --> G2{"before_tool<br/>G2 engineer approves?"}
  G2 -- no --> D2["declined_G2"]
  G2 -- yes --> T{"tool<br/>platform rules"}
  T -- unsafe --> DP["refused_platform"]
  T -- ok --> A["after_tool<br/>cap, G4 tags, G5 audit"]
  A --> M
  D1 & D6 & D2 & DP -. error back to the model .-> M
```

G2 only asks for change tools; read tools go from G6 straight to the tool. Every outcome is written to the audit log.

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

## Security design

![Security](images/security.svg)

| Trifecta leg | In PulseNet |
|---|---|
| Private data | topology and configuration |
| Untrusted content | device descriptions, log lines, ticket summaries |
| Ability to act | configuration changes, restarts, radio tuning |
| Egress | none: no tool sends data out, so exfiltration is out of scope |

Only the engineer's own messages are trusted. The risk that remains is untrusted text turning into a change; G4, G2
and G6 sit on that path. Ticket
summaries are always read back as device text, whoever wrote them, so injected text copied into a ticket stays
untrusted for the next shift. The tested threats and their results are in [attacks](08_attacks.md#threat-model).
