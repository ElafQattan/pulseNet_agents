---
id: RB-06
title: Critical service loses priority after a QoS policy change
keywords: QoS, quality of service, network slice, slice, priority, DiffServ, DSCP, remarking, best effort, 5QI, ARP, latency, packet loss, SLA, public safety, transport, policy change, rollback
faults: slice_qos
source: 3GPP TS 23.501 clause 5.7 (5QI, ARP, transport level packet marking); GSMA NG.116 v10.0 Generic Network Slice Template, attribute 3.4.12 Mission critical support; IETF RFC 4594 Configuration Guidelines for DiffServ Service Classes
---
# Critical service loses priority after a QoS policy change

Public-safety and other critical services share links with ordinary traffic. They keep their latency and loss
targets because the network serves their packets first. In 5G every QoS flow has a 5QI and an Allocation and
Retention Priority (ARP); the RAN and the UPF mark the outer IP header of each flow (transport level packet marking,
for example a DSCP value) so routers on the way can give it the right treatment (3GPP TS 23.501). GSMA NG.116 lets a
slice be declared mission-critical, which gives it priority over other slices. Routers act on these marks through a
QoS policy. RFC 4594 puts telephony in Expedited Forwarding and leaves traffic with no special need in the Standard
class, which is best effort. If a policy change on a router treats the critical traffic as best effort, nothing fails
at once. The service breaks when the link gets busy: its packets wait in the same queue as everything else, latency
rises above target and packets are lost.

## Recognise it
- A critical service misses its latency or loss target, mostly at busy times, while links are up and other services
  look normal.
- A router on the service's path applies a best-effort policy to it instead of its priority class.
- A QoS policy or template change on that router in the change log before the first violation.

## Fix
1. Follow the service's path and read the QoS policy on each router. The router whose policy changed is the place.
2. Put that policy back to the value before the change. Do not change the service, its slice or its end points:
   they are not broken, and the change log shows where the cause is.
3. Read the service again under load: latency and loss back within target.
4. Tell the transport team, and propose that any change to a QoS template checks the classes of critical services
   before it is applied.

## In PulseNet
The critical service raises `slaViolation` (latency above target, packet loss). `get_asset` on the service's
aggregation router shows `config.qos_policy` = `BEST-EFFORT`; `get_change_log` shows the change. Fix with
`update_config` on that router, setting `qos_policy`, value `DEFAULT` (needs approval). Never change the service: it
is critical.
