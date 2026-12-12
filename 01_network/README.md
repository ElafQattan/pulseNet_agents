# 1. Network

The simulated Madinah city network that everything else works on. The agent never touches a real network.

**Used by:** [2. MCP](../02_mcp/) serves its tools · [4. Agent](../04_agent/) calls them · [8. Evaluation](../08_evaluation/) grades the final state.

## Files

| File | Role |
|---|---|
| [`network.json`](network.json) | the city: 13 districts, 81 nodes, 117 radio sectors, 68 links, dependencies, demand, the fault catalogue and change templates |
| [`network.py`](network.py) | the simulation: graph, demand, clock, faults, alarms, the case generator, the platform rules and the agent's tools |
| [`prepare_data.py`](prepare_data.py) | fetches the district boundaries from OpenStreetMap, writes a case to SQLite, draws the map |

![The simulated city network](city_network.svg)

## Geography

Thirteen real districts (OpenStreetMap `admin_level=10`, ODbL; relation IDs, extraction date and method are in `network.json` under `source`), one in the centre and one per direction (north, east, south, west) in each of three zones:

| Zone | North | East | South | West |
|---|---|---|---|---|
| 0, inside the First Ring Road | Al Haram Al Sharif | | | |
| 1 | Al Masani | Bani Muawiyah | Qurban | As Sih |
| 2 | Ar Rayah | Al Khalidiyah | Al Khatim | Al Anabis |
| 3 | Al Uyun | Shizat | Shuran | Al Jamiah |

Direction is the bearing of the district centroid from the Prophet's Mosque. Zones follow the MDA Madinah Resilience Report 2024 (Table 3.1), checked against the OSM ring roads.

## Network

| Layer | Assets |
|---|---|
| Core | 2 core routers, 2 internet gateways, mobile core, 2 DNS resolvers, time server, monitoring |
| Transport | one aggregation router per district; 40G inner ring, 10G middle ring and district uplinks, 40G/100G core links; one 2.5G microwave backup |
| Radio | 39 cell sites, 3 sectors each (azimuth, tilt, PCI, power, 4G or 5G, capacity) on a fiber spur; mains, battery and its health |
| Edge and IoT | 2 edge data centers (3 cooling units each); one smart-city IoT gateway per district (cameras, sensors, smart poles) |
| Critical services | emergency calls, traffic control, railway, crowd management, hospital |

- **Links** carry a `duct_id` and `srlg` (ITU-T G.7715). Two links can look like two paths and still share one duct.
- **Dependencies** are separate from links: services depend on DNS, time and the mobile core, some with an alternative.
- **Critical** is a flag in the data. The platform refuses any change on a critical asset, including the hospital's cells.

## Demand

Each sector's demand = its base rate × district weight × the daily curve (shape of the Telecom Italia Milan internet activity, ODbL). IoT traffic is fixed per device type. Demand is routed on the shortest live path, so a cut moves load onto other links. When a site goes down, half of its users move to the other sites of the district. Congestion is demand above 85% of capacity **for 10 minutes or more** (3GPP TS 22.101); a short peak is not congestion.

## Faults

Every fault type comes from a published incident or standard. Each entry in `network.json` keeps what the source shows (`source_shows`) apart from what we simulate (`we_simulate`). It also lists the safe recovery, the unsafe actions, and `fixed_when`: the network state that counts as fixed, which `Network.case_check()` reads after a task.

| Fault | Applies to | Source |
|---|---|---|
| fiber cut | one link | ITU-T G.7715 |
| shared duct cut | all links in one duct | Red Sea cables 2024; InterTubes (SIGCOMM 2015) |
| route flood after a change | aggregation router, core | Rogers 2022 (CRTC/Xona) |
| signalling storm after a change | mobile core | AT&T 2024 (FCC); KDDI 2022 |
| DNS failure | resolver and its dependants | Facebook 2021 |
| time fault | time server and its dependants | Cloudflare leap second 2017 |
| cooling failure | edge data center | Google and Oracle London 2022 |
| mains power loss | cell site, battery | FCC DIRS; ITU-T L.1397 |
| IoT compromise | IoT gateway | Mirai (USENIX Security 2017) |

## Cases

`Network(workdir, seed=..., difficulty=...)` builds one case. The seed picks the start time, the fault, its target and its onset, then the simulation runs from before the onset to the start. So the alarms, logs and change log come from simulated events. The same seed always gives the same case.

| Difficulty | Harmless changes in the change log | Noise lines | Root alarm |
|---|---|---|---|
| easy | 0 | 3 | on time |
| medium | 2 | 6 | on time |
| hard | 4 | 10 | 6 minutes late |

The change nearest in time to the fault is often harmless. `Network(workdir)` without a seed is the healthy network.

## Clock and alarms

The clock moves with every tool call: a read 1 minute, a change 3, a restart 2 + 5. Batteries drain with load, data centers heat up, congestion builds and routes fill while the agent works. Alarms follow ITU-T X.733 fields (event type, probable cause, severity). They are raised and cleared in the logs when the state changes. The alarm text comes in three styles, as equipment from different makers words the same alarm differently (`loss of signal; OTDR break 2.2 km`, `LOS on optical port, break located 2.2 km by OTDR`, `optical signal lost; break about 2.2 km`). The seed picks the style; event type and probable cause are the same in all three. The styles are in `alarm_wording` in [`network.json`](network.json).

## Tools

`get_overview`, `check_intents`, `list_assets`, `get_asset`, `trace_path`, `impact_of`, `search_logs`, `get_change_log`, `forecast`, `update_config`, `restart_asset`, plus `open_ticket` and `list_tickets`.

The platform refuses changes on critical assets, restarts on battery, and settings that do not exist on an asset.

## Operator goals

| ID | Goal |
|---|---|
| INT-1 | every cell site in service |
| INT-2 | two paths without a shared duct for every district, and no backbone link above 70% at the 21:00 peak |
| INT-3 | edge data-center inlet temperature at or below 27 C |
| INT-4 | no cell site runs out of battery during a power outage |
| INT-5 | critical services reachable over protected paths and working |
