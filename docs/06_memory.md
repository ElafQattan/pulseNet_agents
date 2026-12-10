# 6. Memory

| File | Role |
|---|---|
| [`memory.py`](../pulsenet/06_memory/memory.py) | shift handover written after every turn, read at the start of the next session |

`memory.py` builds the handover from the network's records, not the chat, capped at 2,000 characters. `chat` continues
from it; `chat --forget` clears it and resets the network.

```text
## Handover from the previous session
Changes applied: BACKUP-WAVE-1: state=enabled
Open tickets: TCK-0001 FIBER-AZIZIYAH-QUBA (fiber, urgent)
Intents still violated: INT-1 by SITE-AZIZIYAH-02, SITE-UYUN-03; INT-3 by EDGE-DC-UYUN; INT-4 by SITE-SULTANAH-02
```
