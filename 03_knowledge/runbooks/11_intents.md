---
id: RB-11
title: Operator intents and how to meet them
keywords: intent, goals, targets, SLA, availability, protection, utilisation, temperature, battery, compliance, intent-based
faults: 
---
# Operator intents and how to meet them

An intent states **what** the operator wants, not how to get it (intent-based management, as in ITU-T Y.3172 and
the TM Forum intent model). The agent picks the actions; the engineer approves them. The five intents below are the
ones most mobile operators track in some form.

| Intent | Goal | Typical fix when violated |
|---|---|---|
| INT-1 | every cell site in service | restore the site (RB-02), relieve neighbours (RB-03) |
| INT-2 | two independent paths (no shared duct) per district; no backbone link above 70 % at the evening peak | backup path over another duct (RB-01), forecast (RB-12) |
| INT-3 | edge data center inlet at or below 27 C | migrate workloads, repair cooling (RB-06) |
| INT-4 | no cell site runs out of battery during a power outage | energy saving, generator (RB-04) |
| INT-5 | critical services reachable over protected paths and working | restore protection (RB-01), fix what they depend on (RB-14 to RB-17), inform the owner (RB-07) |

## In PulseNet
`check_intents` lists each intent with met or not met and why.
