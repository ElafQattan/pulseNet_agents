---
id: RB-01
title: Fiber cut on a backbone ring
keywords: fiber cut, loss of signal, LOS, ring, backbone, protection switch, single-homed, roadworks, excavation, duct, OTDR, shared risk, SRLG, backup link, leased wavelength
faults: fiber_cut, shared_duct_cut
---
# Fiber cut on a backbone ring

Most metro and regional backbones are built as rings so that every node has two ways to the core. When a span is cut,
ring protection (for example ITU-T G.8032 on Ethernet rings, or SNCP/MSP on optical transport) moves the traffic the
other way round in under 50 ms. Users rarely notice. The real damage is quieter: the nodes behind the cut now have
**one path only**, and the spans that took over carry the load of both directions.

## Confirm it is a physical cut
1. Loss of signal at **both ends** of the same span at the same second points to the fiber, not to the equipment.
2. An OTDR trace gives the distance to the fault. Match it against the duct route.
3. Look for a cause nearby: roadworks, excavation, drilling or a vehicle hitting a cabinet, reported shortly before.
4. Check **shared-risk links** (a shared risk link group, SRLG): every other fiber in the same duct or trench was cut
   at the same moment. Spurs to cell sites often share the backbone duct, so a site that drops at the same second
   as the ring span is a victim of the same cut, not a separate fault.

## Restore protection and capacity
1. Forecast the spans that now carry the extra traffic up to the next busy hour. A common planning rule is to keep
   backbone links below 70 % at peak so that a single failure never overloads them.
2. If they will cross that line, or a district is left single-homed, bring in protection that runs over a
   **different duct**: a standby or leased backup link, a microwave bypass, or rerouting over another ring.
3. Send the fiber team: span, duct, distance to fault and the location of the works. A splice usually takes hours.
4. Leave the routers alone. Protection already worked; restarting or reconfiguring them adds risk and fixes nothing.

## In PulseNet
`get_asset` and `search_logs` to confirm; `trace_path` for victims and for whether a district still has a second
path outside the duct; `forecast` the links that took over at the evening peak. Microwave links (`list_assets`, kind
`microwave`) run outside the fiber ducts; enable one with `update_config`, setting `state`, value `enabled` (needs
approval). Ticket team `fiber`, priority `urgent`, naming the link, duct and OTDR distance.
