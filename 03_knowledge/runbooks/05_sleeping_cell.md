---
id: RB-05
title: Sleeping cell
keywords: sleeping cell, silent failure, zero traffic, no users, no alarm, sector, KPI anomaly, neighbour overload, software restart, watchdog
faults: 
---
# Sleeping cell

A sleeping cell is a sector that reports itself healthy, raises no alarm, and carries **no users**. Phones nearby
quietly attach to neighbouring cells, which get busier than usual. Because nothing alarms, it is usually found from
customer complaints or KPI anomaly detection rather than from the fault manager.

## Detect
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
`get_asset` on each sector shows `users` and `prb_dl_pct`. `restart_asset` on the site (needs approval; it is off air
for about five minutes), then read the sector again. Still empty: ticket team `ran`, priority `high`.
