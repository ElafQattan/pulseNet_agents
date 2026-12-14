---
id: RB-03
title: Cell site congestion
keywords: congestion, slow mobile data, PRB, RRC reject, capacity, second carrier, carrier aggregation, overloaded site, too many users, busy hour
faults: crowd_surge
---
# Cell site congestion

A cell is congested when it runs out of radio resources. The two usual signs:
- downlink **PRB utilisation above about 90 %**: everyone shares fewer resource blocks and speeds collapse;
- **RRC connection rejects above about 2 %**: new users are refused outright.

## What to do
1. Check whether the load is natural (an event, the busy hour) or pushed there by a neighbour that is down or
   sleeping (RB-02, RB-05). If a neighbour is the cause, fix it too, or the problem comes back.
2. Add capacity: switch on an extra carrier or layer that is installed but idle. With 3GPP carrier aggregation the
   extra carrier serves capable phones at once; expect roughly 40 % more capacity.
3. Longer term: load balancing to neighbours, a new sector or a small cell. These are planning work, not incident
   actions.

## In PulseNet
`get_asset` on a sector shows `prb_dl_pct`, `offered_pct` and `users`; on a site, its sectors. `update_config` on
the site, setting `second_carrier`, value `enabled` (needs approval).
