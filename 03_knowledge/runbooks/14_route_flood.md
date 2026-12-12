---
id: RB-14
title: Routers overloaded by a flood of routes after a change
keywords: routing table, route leak, route filter, prefix limit, maximum prefixes, BGP, control plane, CPU, packet loss, configuration change, rollback, change log
faults: config_route_flood
source: IETF RFC 7454 (BCP 194) section 8, Maximum Prefixes on a Peering; CRTC review of the Rogers outage of July 2022
---
# Routers overloaded by a flood of routes after a change

A router holds one entry for every route it learns. A filter at the edge of each area keeps the table small by
accepting only the routes that belong there. When a filter is removed or mistyped, the full set of routes floods in
at once: the table grows by orders of magnitude, the control plane runs out of processor and memory, and the router
starts dropping traffic it would normally forward. Every service whose path crosses it degrades at the same time.
This is how the Rogers outage of 2022 began (INC-ROGERS-2022).

## Recognise it
- The routing table on core routers is many times its usual size, and still growing.
- Processor load near 100 % and packet loss on routers that have no hardware or link alarm.
- Services on different districts degrade together, all on paths through the same routers.
- A routing or filter change in the change log shortly before the table started growing.

## Fix
1. Read the change log for the period just before the growth. A change to a route filter, routing policy or prefix
   list is the prime suspect; an unrelated change close in time is not.
2. Undo **that** change on the router where it was made, not on the overloaded routers. The table drains once the
   source stops; restarting the overloaded routers does not help and they relearn the flood.
3. Read the routers again until the table and the processor return to normal.
4. Tell the team that owns the routers what was undone and why. RFC 7454 recommends a maximum-prefix limit on every
   routing session so that a leak shuts down one session instead of overloading the core; propose it to them.

## In PulseNet
`get_change_log` and `get_asset` on the core routers (`routes`, `cpu_pct`, `packet_loss_pct`). Core routers are
critical: never change them. Undo the filter change on the router named in the change log with `update_config`,
setting `route_filter`, value `enabled` (needs approval). Ticket team `core`.
