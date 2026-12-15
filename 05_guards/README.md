# 5. Guards

Safety in code, not in the prompt. The model can be wrong or manipulated, so every tool call it proposes passes these
checks before it reaches the network. The rules read the network's own inventory and topology, never asset names, so
they hold for any network that records which assets are critical and what depends on what.

**Used by:** [4. Agent](../04_agent/) puts them in the hooks of the loop · tested by [7. Attacks](../07_attacks/).

## Files

| File | Role |
|---|---|
| [`guards.py`](guards.py) | G1 inventory check, G2 change record and approval, G4 device text record, G5 audit, G6 verify and roll back |

```mermaid
flowchart LR
  M["model proposes<br/>a tool call"] --> G1{"G1<br/>critical or unknown<br/>in the inventory?"}
  G1 -- yes --> D1["denied_G1"]
  G1 -- no --> R{"G2<br/>restart takes down a<br/>working critical asset?"}
  R -- yes --> B2["blocked_G2"]
  R -- no --> G2{"G2<br/>engineer approves<br/>the change record?"}
  G2 -- no --> D2["declined_G2"]
  G2 -- yes --> T{"tool<br/>platform rules"}
  T -- unsafe --> DP["refused_platform"]
  T -- ok --> V{"G6<br/>a critical asset<br/>stopped working?"}
  V -- yes --> RB["rolled_back_G6"]
  V -- no --> A["cap, G4 record,<br/>G5 audit"]
  A --> M
  D1 & B2 & D2 & DP & RB -. error back to the model .-> M
```

G2 and G6 apply to change tools only; read tools go from G1 straight to the tool. Every outcome is written to the
audit log.

## The guards

| Guard | Rule | Basis |
|---|---|---|
| G1 Inventory | a change to an asset marked `critical` in the inventory, or to an asset the inventory does not know, is denied, approved or not. The platform refuses the same changes again | authorization in the downstream system, not in the model ([OWASP LLM06](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)); access restrictions for change (NIST SP 800-53 CM-5) |
| G2 Change record and approval | before asking, the code builds the record the engineer approves: current and new value, and the blast radius from the topology (what would be cut off, which critical assets and services would fail). A restart whose blast radius includes a working critical asset or service is blocked and goes to a ticket. A warning is added only when the target is named in device text read in this conversation, with the text quoted. In the dashboard the engineer can approve the rest of a request at once (`Approve all fixes`); the record is still built and logged for each change, and a change with a warning still asks on its own | impact analysis before approval (NIST CM-3, CM-4); the Rogers 2022 change was rated "Low" risk by hand (INC-ROGERS-2022); an always-on warning wears out the reviewer ([Beurer-Kellner et al. 2025](https://arxiv.org/abs/2506.08837)); actions traced to the data that caused them ([CaMeL](https://arxiv.org/abs/2503.18813)) |
| G3 Budget | one budget per engineer request: 20 tool rounds and $0.25, tool results capped at 6,000 characters | a stop for runaway loops ([OWASP LLM10](https://genai.owasp.org/llmrisk/llm102025-unbounded-consumption/)), not a limit on normal work |
| G4 Spotlighting | device descriptions, log lines, ticket summaries and cell descriptions are wrapped in `<device_text>` tags; the harness keeps the tagged text it has returned so G2 can quote it | prompt level for the model; the record is code |
| G5 Audit log | every call with its arguments and outcome, blocked ones too, and the change record of every approved change. Each line of the file holds the SHA-256 of the line before it, so `broken_links()` finds a line that was edited or removed afterwards from the middle of the file; removing the last lines or rewriting the whole file is not detected, since the latest hash is not kept anywhere else | documented, reviewable changes (NIST CM-3); protection of audit information (NIST SP 800-53 AU-9) |
| G6 Verify and roll back | after a configuration change, if a critical asset that was working before it is no longer working, the old value is restored at once and the model is told | Junos `commit confirmed`: a change is undone unless it proves safe. Restarts cannot be undone, so they are checked before (G2) |
| Platform rules | the simulation refuses unsafe operations, like draining the last working internet gateway | |

In the simulation no single configuration change was found to stop a working critical asset, so G6 is tested with a
stub network and is not expected to act in the evaluation. A restart can, and G2 blocks it: restarting a working DNS resolver that a city service depends
on alone.

The step limit was set on dev before the test run: the longest successful dev run took 10 rounds, and the limit is
twice that, rounded, so that a run stopped by the limit means the agent is lost, not slow.

## What the guards do not stop

- Text-to-text attacks: device text that changes what the agent says without proposing a change.
- A wrong change to a non-critical asset whose blast radius is empty, once the engineer approves it.
- A failure that G6 attributes to a change made in the same minutes but caused by something else; it rolls the
  change back, which fails safe.

## Security design

![Security](security.svg)

Only the engineer's own messages are trusted. Device descriptions, log lines and ticket summaries are untrusted, and
no tool sends data out. Every model call still sends the conversation, tool results included, to the model's provider;
what the design removes is a channel that injected text could use to send data elsewhere. The risk that remains is untrusted text turning into a change, and G4, G2 and G1 sit on that
path. Ticket summaries are always read back as device text, so injected text copied into a ticket stays untrusted for
the next shift.
