# 1. Network

| File | Role |
|---|---|
| [`network.json`](../pulsenet/01_network/network.json) · [`network_b.json`](../pulsenet/01_network/network_b.json) | assets, districts, operator intents and traffic profile of scenario A; scenario B moves every fault |
| [`logs.txt`](../pulsenet/01_network/logs.txt) · [`logs_b.txt`](../pulsenet/01_network/logs_b.txt) | the morning's device logs of each scenario |
| [`prepare_data.py`](../pulsenet/01_network/prepare_data.py) | builds `network.sqlite` and `network_b.sqlite` from the files above (not tracked) |
| [`network.py`](../pulsenet/01_network/network.py) | the simulation, its clock, its 15 tools and the platform rules; rebuilds the database when a source file is newer |

## Operating context

| Item | Value |
|---|---|
| Autonomy | level L3 of ITU-T Y.3173: the agent collects data, analyses and proposes; the engineer approves; the system executes |
| Shift start | Monday 2 November 2026, 09:30 (UTC+3); every tool call moves the clock |
| Peaks | evening peak at 21:00 for the whole city; midday peak at 12:30 in the central area and on King Abdullah Road |
| Users | the network operations engineer on shift, in the terminal or the dashboard |

## Operator intents

| ID | Goal |
|---|---|
| INT-1 | 5G availability of at least 99.5% in every district |
| INT-2 | two independent paths for every district, and no backbone link above 70% at the evening peak |
| INT-3 | edge data-center inlet temperature at or below 27 C |
| INT-4 | no cell site runs out of battery during a power outage |
| INT-5 | protected paths for critical services |

## Most sensitive places

The network is synthetic, but the places are real. Al-Haram Central Area (every neighbourhood inside the First Ring
Road around the Prophet's Mosque: Al-Haram Al-Sharif, Al-Manakhah, An-Naqa, Bani Khidrah, Badaah and Bani Al-Najjar)
comes first: its crowd-management network (`CROWD-NET-HARAM`) is a critical service the agent never changes, and any
risk there is handled first and ticketed as urgent (RB-07, RB-09).

| Rank | Place | District | Public figure |
|---|---|---|---|
| 1 | Prophet's Mosque and the central area inside the First Ring Road | Al-Haram Central Area | 40.1 M worshippers in the 1446 AH Hajj season, 2025 ([Saudi Gazette](https://saudigazette.com.sa/article/653505)); 30.1 M in Ramadan 2025 ([CairoScene](https://cairoscene.com/buzz/over-122-million-visited-the-two-holy-mosques-throughout-ramadan)) |
| 2 | Quba Mosque | Quba | 26 M+ visitors in 2025 ([APP](https://www.app.com.pk/?p=1142444)) |
| 3 | Haramain railway station | Al-Khalidiyah | 48,000 passengers in one day, Ramadan 2025 record ([Gulf News](https://gulfnews.com/world/gulf/saudi/ramadan-2025-haramain-rail-sets-new-daily-record-of-48000-passengers-in-saudi-arabia-1.500074374)) |
| 4 | Prince Mohammad bin Abdulaziz Airport | outside the network | about 10 M passengers and 72,000 flights in 2024 ([Zawya](https://www.zawya.com/en/business/aviation/prince-mohammad-bin-abdulaziz-international-airport-handles-72-000-flights-in-2024-sziupc3d)) |

## Scope

| In scope | Out of scope |
|---|---|
| the simulated Madinah network | any live operator network |
| synthetic 5G drive tests (GSMA TeleLogs) | real subscriber or operator data |
| diagnosis, forecast, approved changes, tickets | |

## Simulation

| Aspect | Model |
|---|---|
| Topology | 76 assets across 9 Madinah districts: two 100G fiber rings, a 40G backup wavelength, 37 5G sites |
| State | SQLite: `assets`, `logs`, `tickets`, `audit_log`, `meta`, `ran_cells`, `ran_drive` |
| Time | discrete clock: a read costs 1 min, a change 3, a restart 2 + 5. Batteries drain and inlet temperatures climb while the agent works |

![The simulated city network](images/city_network.svg)

### Scenario A and B

The faults start at 09:30. Scenario B is the same network on the same morning with every fault somewhere else, used only for testing.

| | Scenario A | Scenario B |
|---|---|---|
| Ring cut | FIBER-AZIZIYAH-QUBA, duct D-114, roadworks | FIBER-UYUN-SULTANAH, duct D-057, drilling for a water main |
| Single-homed | Al-Aziziyah | Al-Sultanah and Al-Aziziyah |
| Site down (cut spur) | SITE-AZIZIYAH-02 | SITE-SULTANAH-03 |
| Unprotected service | TRAFFIC-CTRL | EMERGENCY-911 and TRAFFIC-CTRL |
| Sleeping cell | SITE-UYUN-03, sector 2 | SITE-QUBA-01, sector 3 |
| On battery | SITE-SULTANAH-02 | SITE-JAMIAH-02 |
| Hot edge data center | EDGE-DC-UYUN (move to Quba) | EDGE-DC-QUBA (move to Uyun) |
| Congested site | SITE-AZIZIYAH-01 | SITE-URAID-02 |
| Compromised gateway | IOT-GW-KHALIDIYAH | IOT-GW-URAID |
| Repeated PSU faults | SITE-KHALIDIYAH-02 | SITE-URAID-01 |
| Open cabinet door | SITE-QUBA-02, matches a work order: no action | SITE-SHIZAT-01, no work order: send security |
