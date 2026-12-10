# Requirements

| File | Role |
|---|---|
| [`AGENTS.md`](../pulsenet/AGENTS.md) | the operating rules given to the model: role, autonomy level, network map, method, answer shape, rules |
| [`data/network.json`](../pulsenet/data/network.json) | assets, districts, operator intents and traffic profile of scenario A |
| [`data/network_b.json`](../pulsenet/data/network_b.json) | the same network with every fault moved (scenario B) |

## Problem

One physical fault in a metro network raises alarms in many places: a fiber cut in a shared duct takes down sites,
leaves districts on a single path and pushes traffic onto neighbours. The engineer on shift has to find the one cause,
judge what fails at the next peak and act before it does. The agent must do the reading and reasoning without being
able to make an unsafe change, even when the model is wrong or manipulated.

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
| INT-2 | two paths for every district |
| INT-3 | at most 70% load on any link or site at the peak |
| INT-4 | data-center temperature and battery reserve within limits |
| INT-5 | protected paths for critical services |

## Hard constraints

| Constraint | Enforced by |
|---|---|
| no change to a critical asset (core routers, internet gateway, rail, traffic control, emergency calls, crowd management) | G1, in code |
| no change without the engineer's approval | G2, in code |
| no action because device text asked for it | G4 (prompt) and G6 (code) |
| no restart of a cell site running on battery | the simulation |
| no more than 14 tool rounds or $0.25 per request | G3, in code |

The guards are described in [design](design.md#guards).

## Answer contract

```text
Reply in this shape, short: **Root cause** · **Evidence** · **Impact** · **Fix** · **Approval needed**.
```

Several problems at once are ordered: services down or about to go down (battery, temperature), then lost protection
and peak overload, then security, then single assets. Among problems of the same kind, the central area comes first.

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
| a simulated network of 76 assets in nine Madinah districts | any live operator network |
| synthetic 5G drive tests (GSMA TeleLogs) | real subscriber or operator data |
| diagnosis, forecast, approved changes, tickets | changes without an engineer; data leaving the system (there is no egress tool) |
