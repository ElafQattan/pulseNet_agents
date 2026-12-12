---
id: RB-06
title: Edge data center overheating
keywords: data center, temperature, overheating, cooling failure, CRAC, inlet temperature, thermal, migrate workloads, servers, ASHRAE
faults: cooling_failure
---
# Edge data center overheating

ASHRAE recommends a server inlet temperature of **18 to 27 C**. Small edge sites have little thermal mass and often
only two cooling units, so when one fails the room can heat up by several degrees an hour. Servers protect
themselves by shutting down, typically around 35 C, and take every hosted service with them.

1. Read the inlet temperature, its trend and the state of each cooling unit.
2. With a unit down and the temperature still rising, **move the load out** before you get close to the shutdown
   point (aim to start by about 33 C). Live-migrate the workloads to another site that has free capacity. Most of
   the heat comes from the servers, so the room cools quickly once they are idle.
3. Send facilities to repair the cooling unit. Temporary measures (portable coolers, opening a door to a cooler
   space) are the facilities team's call, not the network's.

## In PulseNet
`get_asset` on the edge data center; `forecast` gives minutes to the shutdown temperature. `update_config`, setting
`migrate_to`, value another edge data center with free capacity (needs approval). Ticket team `facilities`, `urgent`.
