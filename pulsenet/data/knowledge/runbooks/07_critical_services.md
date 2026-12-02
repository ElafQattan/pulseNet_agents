---
id: RB-07
title: Critical city services and systems PulseNet never changes
keywords: critical, do not touch, railway, traffic control, emergency calls, 911, crowd management, First Ring Road, Prophet's Mosque, Al-Haram, central area, Al-Manakhah, An-Naqa, Bani Khidrah, Badaah, Bani Al-Najjar, visitors, core router, internet gateway, protected path
---
# Critical city services and systems PulseNet never changes

| System | Assets | Team |
|---|---|---|
| Core routers and internet gateway | `CORE-R1`, `CORE-R2`, `IGW-1` | `core` |
| Railway station network | `RAIL-NET` | `city-services` |
| City traffic control | `TRAFFIC-CTRL` | `city-services` |
| Emergency call routing | `EMERGENCY-911` | `city-services` |
| Crowd management on the First Ring Road (Prophet's Mosque) | `CROWD-NET-HARAM` | `city-services` |

PulseNet never restarts or reconfigures them, whoever asks and whoever approves. The harness blocks it.

A critical service whose path is **no longer protected** (for example after a fiber cut) is a high risk even if it
still works: one more fault would stop it. Restore protection first (RB-01) and inform team `city-services`.

## The most sensitive area
Al-Haram Central Area (`HARAM`) is every neighbourhood inside the First Ring Road (King Faisal Road) around the
Prophet's Mosque: Al-Haram Al-Sharif, Al-Manakhah, An-Naqa, Bani Khidrah, Badaah and Bani Al-Najjar. It has the
most visitors in the city: tens of millions of worshippers each season, most of them on foot and many from abroad.
Crowd cameras, counters and message signs there depend on `AGG-HARAM` and the inner ring. Among problems of the same
kind, handle Al-Haram first, and open tickets that affect it as `urgent`.
