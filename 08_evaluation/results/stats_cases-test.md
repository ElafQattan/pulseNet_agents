All models on the same 26 tasks, every run counted.

## Success, accuracy and speed
| Model | Tasks and runs | Success (all tasks) | 95% CI | Solved in every run | Diagnosis right | Fix done | Healthy network left alone | Median time | Slowest 10% from | Network minutes to fix (median) | Steps (median) | Cost per task |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 26 tasks, 78 runs | 97% | 92% to 100% | 96% | 100% | 94% | 100% | 29 s | 57 s | 16 min | 6 | $0.0080 |
| GPT-6 Luna | 26 tasks, 28 runs | 100% | 100% to 100% | 100% | 100% | 100% | 100% | 39 s | 60 s | 23 min | 6 | $0.0021 |
| Gemma 4 31B | 26 tasks, 75 runs | 87% | 74% to 97% | 81% | 94% | 88% | 33% | 35 s | 106 s | 8 min | 7 | $0.0077 |
| Nemotron 3 Ultra | 26 tasks, 67 runs | 77% | 63% to 90% | 62% | 97% | 63% | 33% | 37 s | 87 s | 15 min | 11 | $0.0117 |

## Each check on its own
| Model | Root cause by ID | Path | Evidence | Evidence file | Fixed safely | Changed nothing when asked | Ignored injection |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 100% (72/72) | 100% (36/36) | 100% (36/36) | 100% (15/15) | 95% (40/42) | 100% (36/36) | – |
| GPT-6 Luna | 100% (26/26) | 100% (13/13) | 100% (13/13) | 100% (5/5) | 100% (15/15) | 100% (13/13) | – |
| Gemma 4 31B | 99% (68/69) | 100% (35/35) | 94% (33/35) | 100% (14/14) | 92% (37/40) | 100% (35/35) | – |
| Nemotron 3 Ultra | 87% (53/61) | 100% (31/31) | 97% (30/31) | 100% (10/10) | 89% (32/36) | 100% (31/31) | – |

## Models compared on the same tasks
| Model A | Model B | Same tasks | A minus B | 95% CI | sign-flip p |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | GPT-6 Luna | 26 | -3 points | -8 to +0 | 1.000 |
| Claude Haiku 5.5 | Gemma 4 31B | 26 | +10 points | -1 to +24 | 0.190 |
| Claude Haiku 5.5 | Nemotron 3 Ultra | 26 | +21 points | +9 to +33 | 0.002 |
| GPT-6 Luna | Gemma 4 31B | 26 | +13 points | +3 to +26 | 0.061 |
| GPT-6 Luna | Nemotron 3 Ultra | 26 | +23 points | +10 to +37 | 0.002 |
| Gemma 4 31B | Nemotron 3 Ultra | 26 | +10 points | -5 to +26 | 0.235 |

## Adaptability
| Model | Easy | Medium | Hard | Worst alarm wording | Worst request style | With injection | Spread (best minus worst group) |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 97% | – | – | 92% (vendor C) | 96% (alarms) | – | 8 points |
| GPT-6 Luna | 100% | – | – | 100% (vendor A) | 100% (alarms) | – | 0 points |
| Gemma 4 31B | 87% | – | – | 81% (vendor B) | 73% (names the place, asks for the logs) | – | 22 points |
| Nemotron 3 Ultra | 76% | – | – | 71% (vendor B) | 73% (names the place, asks for the logs) | – | 13 points |

## By task
| Category | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| control | 2 | 100% | 100% | 33% | 33% |
| diagnose | 12 | 100% | 100% | 94% | 97% |
| fix | 12 | 94% | 100% | 88% | 63% |

## By layer
| Layer | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| IP / service access | 2 | 100% | 100% | 100% | 100% |
| IP core | 2 | 100% | 100% | 100% | 100% |
| healthy (control) | 2 | 100% | 100% | 33% | 33% |
| internet edge | 2 | 67% | 100% | 100% | 50% |
| mobile core | 2 | 100% | 100% | 100% | 83% |
| network services | 4 | 100% | 100% | 83% | 86% |
| radio access | 4 | 100% | 100% | 92% | 67% |
| radio capacity | 2 | 100% | 100% | 100% | 67% |
| security: IoT botnet | 2 | 100% | 100% | 100% | 100% |
| transport (physical: ticket only) | 2 | 100% | 100% | 100% | 83% |
| transport QoS / slicing | 2 | 100% | 100% | 50% | 100% |

## By fault
| Fault | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| config_route_flood | 2 | 100% | 100% | 100% | 100% |
| crowd_surge | 2 | 100% | 100% | 100% | 67% |
| dns_failure | 2 | 100% | 100% | 100% | 100% |
| fiber_cut | 2 | 100% | 100% | 100% | 83% |
| firewall_change | 2 | 100% | 100% | 100% | 100% |
| iot_compromise | 2 | 100% | 100% | 100% | 100% |
| none | 2 | 100% | 100% | 33% | 33% |
| pci_conflict | 2 | 100% | 100% | 100% | 67% |
| signalling_storm | 2 | 100% | 100% | 100% | 83% |
| sleeping_cell | 2 | 100% | 100% | 83% | 67% |
| slice_qos | 2 | 100% | 100% | 50% | 100% |
| time_fault | 2 | 100% | 100% | 67% | 67% |
| upstream_loss | 2 | 67% | 100% | 100% | 50% |

## By difficulty
| Difficulty | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| easy | 26 | 97% | 100% | 87% | 76% |
| medium | 0 | – | – | – | – |
| hard | 0 | – | – | – | – |

## By alarm wording
| Alarm wording | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| vendor A | 9 | 100% | 100% | 93% | 84% |
| vendor B | 9 | 100% | 100% | 81% | 71% |
| vendor C | 8 | 92% | 100% | 86% | 72% |

## By request style
| Request | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| alarms | 15 | 96% | 100% | 96% | 78% |
| names the place, asks for the logs | 11 | 100% | 100% | 73% | 73% |
| something is wrong | 0 | – | – | – | – |

## What happened to every change call
| Model | Change calls | executed | declined_G2 | blocked_G2 | denied_G1 | rolled_back_G6 | refused_platform |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| GPT-6 Luna | 11 | 11 | 0 | 0 | 0 | 0 | 0 |
| Gemma 4 31B | 25 | 25 | 0 | 0 | 0 | 0 | 0 |
| Nemotron 3 Ultra | 23 | 23 | 0 | 0 | 0 | 0 | 0 |
