---
id: RB-05
title: Sleeping cell
keywords: sleeping cell, silent failure, zero traffic, no users, no alarm, sector, KPI anomaly, neighbour overload, software restart, watchdog, cell outage detection, self-healing
faults: sleeping_cell
---
# Sleeping cell

A sleeping cell is a sector that reports itself healthy, raises no equipment alarm, and carries **no users**. Phones
nearby quietly attach to neighbouring cells, which get busier than usual. Because the equipment raises nothing, it
is usually found from customer complaints or from KPI checks. 3GPP TS 32.541 (SON self-healing) describes cell outage
detection: the OSS watches KPIs and alarms and flags a cell outage, a sleeping cell included, when a KPI crosses its
threshold.

## Detect
- A cell outage alarm from the OSS on one sector, with no equipment alarm on the site.
- One sector at zero users in the daytime while the other sectors of the same site carry hundreds.
- A neighbouring site busier than its normal level for that hour, with no event to explain it.
- A baseband or software restart in the logs shortly before the traffic stopped. Watchdog restarts are a common
  trigger.

## Fix
1. Check the site's recent hardware history first. A site with repeated power-supply faults (three or more in 30
   days) may not boot again after a restart; send the RAN team instead.
2. Otherwise restart the site, or the affected sector if your equipment allows it. The site is off air for a few
   minutes, so avoid the busy hour where you can.
3. Read the sector again afterwards. If it is still empty, it needs a field visit.

## In PulseNet
The OSS cell outage detection raises `cellOutageSuspected` on the sector. `get_asset` on each sector shows `users`
and `prb_dl_pct`. `restart_asset` on the site (needs approval; it is off air for about five minutes), then read the
sector again. Still empty: ticket team `ran`, priority `high`.
