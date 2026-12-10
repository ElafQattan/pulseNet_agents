# 6. Memory

The shift handover: what the next session needs to know, so the agent does not redo a change or open the same ticket twice.

**Used by:** [4. Agent](../04_agent/) reads it at the start of `chat` · [9. Interface](../09_interface/).

## Files

| File | Role |
|---|---|
| [`memory.py`](memory.py) | writes the handover after every turn and reads it at the start of the next session |

```mermaid
flowchart LR
  T["turn ends"] --> R["read the network's records<br/>changes, open tickets, violated goals"]
  R --> W["write the handover<br/>at most 2,000 characters"]
  W --> N["next session starts"]
  N --> P["handover added to the prompt"]
```

## How it works

The handover is built from the network's own records, not from the chat, so it holds only what really happened.
`chat` continues from it; `chat --forget` clears it and resets the network.

```text
## Handover from the previous session
Changes applied: BACKUP-WAVE-1: state=enabled
Open tickets: TCK-0001 FIBER-AZIZIYAH-QUBA (fiber, urgent)
Intents still violated: INT-1 by SITE-AZIZIYAH-02, SITE-UYUN-03; INT-3 by EDGE-DC-UYUN; INT-4 by SITE-SULTANAH-02
```
