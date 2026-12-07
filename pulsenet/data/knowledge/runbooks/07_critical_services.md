---
id: RB-07
title: Critical services and systems that automation never changes
keywords: critical, do not touch, railway, traffic control, emergency calls, 911, crowd management, core router, internet gateway, protected path, First Ring Road, Prophet's Mosque, Al-Haram, central area, Al-Manakhah, An-Naqa, Bani Khidrah, Badaah, Bani Al-Najjar, visitors
---
# Critical services and systems that automation never changes

Every operator keeps a short list of systems where a mistake costs far more than any time saved: the core routers
and internet gateways, and the networks behind public-safety services (emergency call routing, traffic control,
railway signalling, crowd management). On these, an automated system reads and reports but **never restarts or
reconfigures**, whoever asks and whoever approves. Changes go to the owning team through a ticket.

| System type | Owning team |
|---|---|
| core routers, internet gateway | core |
| railway, traffic control, emergency calls, crowd management | city services |

## An unprotected critical service is already an incident
A critical service that still works but has lost its second path (after a fiber cut, for example) is one fault
away from an outage. Treat it as high risk: restore protection first (RB-01) and tell the owning team.

## Local note: the most sensitive area
In Madinah this is Al-Haram Central Area (`HARAM`): the neighbourhoods inside the First Ring Road (King Faisal Road)
around the Prophet's Mosque (Al-Haram Al-Sharif, Al-Manakhah, An-Naqa, Bani Khidrah, Badaah, Bani Al-Najjar). It has
the most visitors in the city, most of them on foot. Among problems of the same kind, handle it first.

## In PulseNet
Critical assets have `critical: true`; the harness refuses changes to them. Ticket team `core` or `city-services`.
