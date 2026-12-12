---
id: RB-02
title: Cell site down
keywords: site down, out of service, off air, no coverage, backhaul lost, power, alarm, cell outage, neighbour sites, restart
faults: fiber_cut
---
# Cell site down

A site goes off air for one of three reasons: it lost its **transport** (backhaul), it lost **power**, or the
**equipment** itself failed. Only the last one can sometimes be fixed remotely, so find out which before acting.

## Find out why
Walk the path from the site towards the core. The first element that is down is the cause.

| First element down | Cause | What to do |
|---|---|---|
| the site's fiber spur or microwave link | backhaul lost | nothing helps remotely; send the transport team and protect the neighbours |
| nothing upstream, but the site is on battery at 0 % | power | send the power team (RB-04) |
| nothing upstream, the site itself is down | equipment | one remote restart; if it does not come back, send the RAN team |

A restart of a site whose backhaul is cut does nothing except add an audit line and delay the real fix.

## Protect the neighbours
Users of a dead site camp on the surrounding sites. Watch their load and add capacity where needed (RB-03).

## In PulseNet
`trace_path` from the site. Teams: `fiber` for spurs, `power`, `ran`. `restart_asset` needs approval; the platform
refuses it on a site that runs on battery and on critical sites.
