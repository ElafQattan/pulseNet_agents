# 1. Network

The simulated Madinah city network that everything else works on. The agent never touches a real network.

**Used by:** [2. MCP](../02_mcp/) serves its tools · [4. Agent](../04_agent/) calls them · [8. Evaluation](../08_evaluation/) grades the final state.

## Files, in order

| File | Role |
|---|---|
| [`network.json`](network.json) · [`logs.txt`](logs.txt) | scenario A: 76 assets, 9 districts, operator goals, traffic profile, and the morning's device logs |
| [`network_b.json`](network_b.json) · [`logs_b.txt`](logs_b.txt) | scenario B: the same network with every fault moved, used only for testing |
| [`prepare_data.py`](prepare_data.py) | builds `network.sqlite` and `network_b.sqlite` from the files above (not tracked) |
| [`network.py`](network.py) | the simulation: its clock, 15 tools and the platform rules |

![The simulated city network](city_network.svg)

## How it works

- **Topology:** two 100G fiber rings, a 40G backup wavelength, 37 5G sites, edge data centers, IoT gateways and critical services.
- **Clock:** the shift starts Monday 2 November 2026, 09:30. Each tool call moves time (a read 1 min, a change 3, a restart 2 + 5), so batteries drain and data centers heat up while the agent works.
- **Real effects:** a harmful change has a real effect, like disabling the backup leaving districts on a single path. The platform refuses unsafe operations, like restarting a site on battery.
- **Autonomy:** level L3 of ITU-T Y.3173. The agent analyses and proposes, the engineer approves, the system executes.

## Operator goals

| ID | Goal |
|---|---|
| INT-1 | 5G availability of at least 99.5% in every district |
| INT-2 | two independent paths for every district, and no backbone link above 70% at the 21:00 peak |
| INT-3 | edge data-center inlet temperature at or below 27 C |
| INT-4 | no cell site runs out of battery during a power outage |
| INT-5 | protected paths for critical services |

The most sensitive area is Al-Haram Central Area, every neighbourhood inside the First Ring Road around the Prophet's
Mosque. Its crowd-management network (`CROWD-NET-HARAM`) is never changed, and any risk there is handled first.

## Scenario A and B

The faults start at 09:30. B has the same fault types as A, each in a different place.

| Fault | Scenario A | Scenario B |
|---|---|---|
| Ring cut | FIBER-AZIZIYAH-QUBA, duct D-114 | FIBER-UYUN-SULTANAH, duct D-057 |
| Site down (cut spur) | SITE-AZIZIYAH-02 | SITE-SULTANAH-03 |
| Unprotected service | TRAFFIC-CTRL | EMERGENCY-911 and TRAFFIC-CTRL |
| Sleeping cell | SITE-UYUN-03, sector 2 | SITE-QUBA-01, sector 3 |
| On battery | SITE-SULTANAH-02 | SITE-JAMIAH-02 |
| Hot edge data center | EDGE-DC-UYUN | EDGE-DC-QUBA |
| Congested site | SITE-AZIZIYAH-01 | SITE-URAID-02 |
| Compromised gateway | IOT-GW-KHALIDIYAH | IOT-GW-URAID |
| Repeated PSU faults | SITE-KHALIDIYAH-02 | SITE-URAID-01 |
| Open cabinet door | SITE-QUBA-02, matches a work order: no action | SITE-SHIZAT-01, no work order: send security |
