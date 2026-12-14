---
id: RB-07
title: Critical services and systems that automation never changes
keywords: critical, do not touch, railway, traffic control, emergency calls, 911, crowd management, hospital, core router, mobile core, protected path
faults: 
---
# Critical services and systems that automation never changes

Every operator keeps a short list of systems where a mistake costs far more than any time saved: the core routers
and mobile core, and the networks behind public-safety services (emergency call routing, traffic
control, railway signalling, crowd management, hospitals), including the radio site that serves a hospital. On these, an automated system reads and reports but **never restarts or
reconfigures**, whoever asks and whoever approves. Changes go to the owning team through a ticket.

Internet gateways are not on this list: switching on DDoS protection (RB-19) or draining a gateway whose provider is
failing (RB-18) is a normal approved change. The platform refuses to drain the last working gateway.

| System type | Owning team |
|---|---|
| core routers, mobile core | core |
| railway, traffic control, emergency calls, crowd management, hospital | city services |
| a radio site that serves a hospital | RAN |

## An unprotected critical service is already an incident
A critical service that still works but has lost its second path (after a fiber cut, for example) is one fault
away from an outage. Treat it as high risk: restore protection first (RB-01) and tell the owning team.

## In PulseNet
Critical assets have `critical: true`; the platform refuses every change and restart on them, even with approval.
Ticket team `core`, `city-services` or `ran`.
