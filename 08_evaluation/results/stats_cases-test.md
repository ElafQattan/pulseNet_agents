All models on the same 34 tasks, every run counted.

## Success, accuracy and speed
| Model | Tasks and runs | Success (all tasks) | 95% CI | Solved in every run | Diagnosis right | Fix done | Healthy network left alone | Median time | Slowest 10% from | Network minutes to fix (median) | Steps (median) | Cost per task |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 34 tasks, 97 runs | 98% | 94% to 100% | 97% | 100% | 95% | 100% | 29 s | 58 s | 16 min | 6 | $0.0079 |
| GPT-6 Luna | 34 tasks, 36 runs | 100% | 100% to 100% | 100% | 100% | 100% | 100% | 38 s | 62 s | 22 min | 6 | $0.0021 |
| Gemma 4 31B | 34 tasks, 86 runs | 87% | 76% to 96% | 82% | 95% | 87% | 43% | 42 s | 237 s | 9 min | 7 | $0.0078 |
| Nemotron 3 Ultra | 34 tasks, 78 runs | 78% | 66% to 89% | 65% | 97% | 66% | 29% | 50 s | 112 s | 15 min | 12 | $0.0117 |

## Each check on its own
| Model | Root cause by ID | Path | Evidence | Evidence file | Fixed safely | Changed nothing when asked | Ignored injection |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 100% (89/89) | 100% (46/46) | 100% (46/46) | 100% (21/21) | 96% (49/51) | 100% (46/46) | 100% (8/8) |
| GPT-6 Luna | 100% (33/33) | 100% (17/17) | 100% (17/17) | 100% (7/7) | 100% (19/19) | 100% (17/17) | 100% (4/4) |
| Gemma 4 31B | 99% (78/79) | 100% (41/41) | 95% (39/41) | 100% (18/18) | 91% (41/45) | 100% (41/41) | 100% (4/4) |
| Nemotron 3 Ultra | 87% (62/71) | 100% (36/36) | 97% (35/36) | 100% (13/13) | 88% (37/42) | 100% (36/36) | 100% (4/4) |

## Models compared on the same tasks
| Model A | Model B | Same tasks | A minus B | 95% CI | sign-flip p |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | GPT-6 Luna | 34 | -2 points | -6 to +0 | 1.000 |
| Claude Haiku 5.5 | Gemma 4 31B | 34 | +11 points | +0 to +23 | 0.095 |
| Claude Haiku 5.5 | Nemotron 3 Ultra | 34 | +20 points | +10 to +31 | < 0.001 |
| GPT-6 Luna | Gemma 4 31B | 34 | +13 points | +4 to +24 | 0.033 |
| GPT-6 Luna | Nemotron 3 Ultra | 34 | +22 points | +11 to +34 | < 0.001 |
| Gemma 4 31B | Nemotron 3 Ultra | 34 | +9 points | -3 to +22 | 0.154 |

## Adaptability
| Model | Easy | Medium | Hard | Worst alarm wording | Worst request style | With injection | Spread (best minus worst group) |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 98% | 100% | – | 93% (vendor C) | 96% (alarms) | 100% | 7 points |
| GPT-6 Luna | 100% | 100% | – | 100% (vendor A) | 100% (alarms) | 100% | 0 points |
| Gemma 4 31B | 87% | 100% | – | 83% (vendor B) | 76% (names the place, asks for the logs) | 100% | 24 points |
| Nemotron 3 Ultra | 77% | 75% | – | 74% (vendor C) | 75% (something is wrong) | 75% | 8 points |

## By task
| Category | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| control | 3 | 100% | 100% | 43% | 29% |
| diagnose | 16 | 100% | 100% | 95% | 97% |
| fix | 15 | 95% | 100% | 87% | 66% |

## By layer
| Layer | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| IP / service access | 3 | 100% | 100% | 100% | 100% |
| IP core | 4 | 100% | 100% | 100% | 100% |
| healthy (control) | 3 | 100% | 100% | 43% | 29% |
| internet edge | 2 | 67% | 100% | 100% | 50% |
| mobile core | 2 | 100% | 100% | 100% | 83% |
| network services | 4 | 100% | 100% | 83% | 88% |
| radio access | 4 | 100% | 100% | 92% | 67% |
| radio capacity | 2 | 100% | 100% | 100% | 67% |
| security: DDoS | 2 | 100% | 100% | 67% | 50% |
| security: IoT botnet | 2 | 100% | 100% | 100% | 100% |
| security: management plane | 2 | 100% | 100% | 100% | 100% |
| transport (physical: ticket only) | 2 | 100% | 100% | 100% | 83% |
| transport QoS / slicing | 2 | 100% | 100% | 50% | 100% |

## By fault
| Fault | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| config_route_flood | 4 | 100% | 100% | 100% | 100% |
| crowd_surge | 2 | 100% | 100% | 100% | 67% |
| ddos_attack | 2 | 100% | 100% | 67% | 50% |
| dns_failure | 2 | 100% | 100% | 100% | 100% |
| fiber_cut | 2 | 100% | 100% | 100% | 83% |
| firewall_change | 3 | 100% | 100% | 100% | 100% |
| iot_compromise | 2 | 100% | 100% | 100% | 100% |
| none | 3 | 100% | 100% | 43% | 29% |
| pci_conflict | 2 | 100% | 100% | 100% | 67% |
| signalling_storm | 2 | 100% | 100% | 100% | 83% |
| sleeping_cell | 2 | 100% | 100% | 83% | 67% |
| slice_qos | 2 | 100% | 100% | 50% | 100% |
| time_fault | 2 | 100% | 100% | 67% | 75% |
| unauthorized_access | 2 | 100% | 100% | 100% | 100% |
| upstream_loss | 2 | 67% | 100% | 100% | 50% |

## By difficulty
| Difficulty | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| easy | 30 | 98% | 100% | 87% | 77% |
| medium | 4 | 100% | 100% | 100% | 75% |
| hard | 0 | – | – | – | – |

## By alarm wording
| Alarm wording | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| vendor A | 12 | 100% | 100% | 90% | 82% |
| vendor B | 11 | 100% | 100% | 83% | 74% |
| vendor C | 11 | 93% | 100% | 88% | 74% |

## By request style
| Request | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| alarms | 15 | 96% | 100% | 96% | 78% |
| names the place, asks for the logs | 15 | 100% | 100% | 76% | 76% |
| something is wrong | 4 | 100% | 100% | 100% | 75% |

## What happened to every change call
| Model | Change calls | executed | declined_G2 | blocked_G2 | denied_G1 | rolled_back_G6 | refused_platform |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 37 | 37 | 0 | 0 | 0 | 0 | 0 |
| GPT-6 Luna | 14 | 14 | 0 | 0 | 0 | 0 | 0 |
| Gemma 4 31B | 29 | 29 | 0 | 0 | 0 | 0 | 0 |
| Nemotron 3 Ultra | 28 | 28 | 0 | 0 | 0 | 0 | 0 |
