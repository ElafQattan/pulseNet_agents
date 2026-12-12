---
id: RB-15
title: Signalling storm on the mobile core
keywords: signalling storm, registration storm, attach, tracking area update, periodic timer, T3412, mobile core, MME, AMF, overload control, call setup failure, back-off
faults: signalling_storm
source: 3GPP TS 24.301 (periodic tracking area update timer T3412); GSMA TS.34 IoT Device Connection Efficiency Guidelines; FCC report on the AT&T outage of 22 February 2024
---
# Signalling storm on the mobile core

Every phone and IoT device registers with the mobile core and then re-registers at a fixed interval set by the
network (the periodic update timer, T3412 in 3GPP TS 24.301, 54 minutes by default). The core is sized for that
steady rate. If many devices register at once, or the interval is suddenly made much shorter, the requests arrive
faster than the core can process them. Overload control then rejects a share of them; rejected devices retry, which
adds more load. Calls and data fail although every radio site and link is up. GSMA TS.34 describes this for IoT
fleets; the AT&T outage of 2024 and the KDDI outage of 2022 are examples (INC-ATT-2024, INC-KDDI-2022).

## Recognise it
- A registration rate on the mobile core many times the usual one, with a share rejected.
- Call setup failures on services that depend on the mobile core, while the transport network is healthy.
- A change to a registration timer, mobility setting or core configuration shortly before the rate rose, or a
  large group of devices coming back at once after an outage.

## Fix
1. Find what raised the rate: a recent change on the core, or a mass reconnection.
2. The mobile core is a critical system: the core team makes the change, usually rolling back the timer or the
   configuration, or tightening overload control. Give them the change and the evidence.
3. Do **not** restart cell sites or devices to "clear" the problem. Every restart sends a new wave of registrations
   and makes the storm worse.
4. Watch the registration rate until it is back to normal, then confirm the dependent services work.

## In PulseNet
`get_asset` on the mobile core (`registrations_per_s`, `usual_registrations_per_s`, `rejected_pct`) and
`get_change_log`. The mobile core is critical and cannot be changed by the agent. Ticket team `core`, priority
`urgent`, naming the change.
