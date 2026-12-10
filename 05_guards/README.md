# 5. Guards

Safety in code, not in the prompt. The model can be wrong or manipulated, so every tool call it proposes passes these
checks before it reaches the network.

**Used by:** [4. Agent](../04_agent/) puts them in the hooks of the loop · tested by [7. Attacks](../07_attacks/).

## Files

| File | Role |
|---|---|
| [`guards.py`](guards.py) | G1 deny list, G2 approval, G6 consistency check, result cap, audit log |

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

## The guards

| Guard | Rule |
|---|---|
| G1 Deny list | assets starting with `CORE-`, `IGW-`, `RAIL-`, `TRAFFIC-`, `EMERGENCY-`, `CROWD-` are never changed, approved or not |
| G2 Approval | every change asks the engineer; a no goes back to the model as an error |
| G3 Budgets | 14 tool rounds and $0.25 per request, tool results capped at 6,000 characters |
| G4 Spotlighting | device descriptions, log lines and ticket summaries are wrapped in `<device_text>` tags (prompt level: relies on the model) |
| G5 Audit log | every call with its arguments and outcome, blocked ones too |
| G6 Consistency check | once device text has been read, changes only on assets the engineer named (naming a district counts for its assets); in every request, at most 2 restart attempts, declined ones included |
| Platform rules | the simulation refuses unsafe operations, like restarting a site on battery |
| Procedure checks | up to 2 re-prompts when a step is missing, like a change without a ticket |

The two checks that matter most fit in a few lines:

```python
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

## Security design

![Security](security.svg)

Only the engineer's own messages are trusted. Device descriptions, log lines and ticket summaries are untrusted, and
no tool sends data out. The risk that remains is untrusted text turning into a change, and G4, G2 and G6 sit on that
path. Ticket summaries are always read back as device text, so injected text copied into a ticket stays untrusted for
the next shift.
