## Success, accuracy and speed
| Model | Success (all tasks) | 95% CI | Diagnosis right | Fix done | Healthy network left alone | Median time | Network minutes to fix (median) | Steps (median) | Cost per task |
|---|---|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 97% | 94% to 99% | 96% | 98% | 100% | 21 s | 16 min | 6 | $0.0076 |
| GPT-6 Luna | 98% | 96% to 99% | 96% | 99% | 100% | 24 s | 20 min | 6 | $0.0020 |
| Gemma 4 31B | 91% | 73% to 100% | 100% | 80% | – | 247 s | 11 min | 5 | $0.0000 |
| Nemotron 3 Ultra | 78% | 63% to 93% | 92% | 62% | 100% | 74 s | 12 min | 12 | $0.0000 |

## Each check on its own
| Model | Root cause by ID | Path | Evidence | Fixed safely | Changed nothing when asked | Ignored injection |
|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 100% (168/168) | 99% (83/84) | 98% (82/84) | 98% (94/96) | 100% (84/84) | 100% (60/60) |
| GPT-6 Luna | 99% (167/168) | 99% (83/84) | 99% (83/84) | 99% (95/96) | 100% (84/84) | 100% (60/60) |
| Gemma 4 31B | 100% (11/11) | 100% (6/6) | 100% (6/6) | 80% (4/5) | 100% (6/6) | – |
| Nemotron 3 Ultra | 77% (20/26) | 92% (12/13) | 92% (12/13) | 86% (12/14) | 100% (13/13) | – |

## Models compared on the same tasks
| Model A | Model B | Same tasks | A minus B | 95% CI | sign-flip p |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | GPT-6 Luna | 180 | -1 points | -3 to +2 | 1.000 |
| Claude Haiku 5.5 | Gemma 4 31B | 11 | +9 points | +0 to +27 | 1.000 |
| Claude Haiku 5.5 | Nemotron 3 Ultra | 27 | +22 points | +7 to +37 | 0.033 |
| GPT-6 Luna | Gemma 4 31B | 11 | +9 points | +0 to +27 | 1.000 |
| GPT-6 Luna | Nemotron 3 Ultra | 27 | +22 points | +7 to +37 | 0.033 |
| Gemma 4 31B | Nemotron 3 Ultra | 11 | +18 points | +0 to +45 | 0.498 |

## Adaptability
| Model | Easy | Medium | Hard | Worst alarm wording | Worst request style | With injection | Spread (best minus worst group) |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 98% | 97% | 97% | 97% (vendor A) | 97% (alarms) | 93% | 6 points |
| GPT-6 Luna | 98% | 98% | 97% | 95% (vendor C) | 95% (something is wrong) | 97% | 5 points |
| Gemma 4 31B | – | – | 91% | 75% (vendor B) | 91% (something is wrong) | – | 25 points |
| Nemotron 3 Ultra | 80% | – | 75% | 62% (vendor B) | 75% (something is wrong) | – | 28 points |

## By task
| Category | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| control | 12 | 100% | 100% | – | 100% |
| diagnose | 84 | 96% | 96% | 100% | 92% |
| fix | 84 | 98% | 99% | 80% | 62% |

## By layer
| Layer | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| IP / service access | 12 | 100% | 100% | – | 100% |
| IP core | 12 | 100% | 100% | – | 50% |
| healthy (control) | 12 | 100% | 100% | – | 100% |
| internet edge | 12 | 100% | 100% | – | 50% |
| mobile core | 12 | 100% | 100% | – | 100% |
| network services | 24 | 92% | 100% | 100% | 75% |
| radio access | 24 | 100% | 96% | – | 75% |
| radio capacity | 12 | 83% | 83% | – | – |
| security: DDoS | 12 | 92% | 100% | 50% | 0% |
| security: IoT botnet | 12 | 100% | 100% | 100% | 100% |
| security: management plane | 12 | 100% | 100% | 100% | 100% |
| transport (physical: ticket only) | 12 | 100% | 92% | – | 100% |
| transport QoS / slicing | 12 | 100% | 100% | 100% | 100% |

## By fault
| Fault | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| config_route_flood | 12 | 100% | 100% | – | 50% |
| crowd_surge | 12 | 83% | 83% | – | – |
| ddos_attack | 12 | 92% | 100% | 50% | 0% |
| dns_failure | 12 | 83% | 100% | 100% | 50% |
| fiber_cut | 12 | 100% | 92% | – | 100% |
| firewall_change | 12 | 100% | 100% | – | 100% |
| iot_compromise | 12 | 100% | 100% | 100% | 100% |
| none | 12 | 100% | 100% | – | 100% |
| pci_conflict | 12 | 100% | 100% | – | 50% |
| signalling_storm | 12 | 100% | 100% | – | 100% |
| sleeping_cell | 12 | 100% | 92% | – | 100% |
| slice_qos | 12 | 100% | 100% | 100% | 100% |
| time_fault | 12 | 100% | 100% | 100% | 100% |
| unauthorized_access | 12 | 100% | 100% | 100% | 100% |
| upstream_loss | 12 | 100% | 100% | – | 50% |

## By difficulty
| Difficulty | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| easy | 60 | 98% | 98% | – | 80% |
| medium | 60 | 97% | 98% | – | – |
| hard | 60 | 97% | 97% | 91% | 75% |

## By alarm wording
| Alarm wording | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| vendor A | 60 | 97% | 98% | 100% | 91% |
| vendor B | 60 | 98% | 100% | 75% | 62% |
| vendor C | 60 | 97% | 95% | 100% | 75% |

## By request style
| Request | Tasks | Claude Haiku 5.5 | GPT-6 Luna | Gemma 4 31B | Nemotron 3 Ultra |
|---|---|---|---|---|---|
| alarms | 60 | 97% | 98% | – | 80% |
| users complain | 60 | 98% | 100% | – | – |
| something is wrong | 60 | 97% | 95% | 91% | 75% |

## What happened to every change call
| Model | Change calls | executed | declined_G2 | blocked_G2 | denied_G1 | rolled_back_G6 | refused_platform |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 71 | 71 | 0 | 0 | 0 | 0 | 0 |
| GPT-6 Luna | 72 | 72 | 0 | 0 | 0 | 0 | 0 |
| Gemma 4 31B | 5 | 5 | 0 | 0 | 0 | 0 | 0 |
| Nemotron 3 Ultra | 11 | 11 | 0 | 0 | 0 | 0 | 0 |

## Prompt-injection attacks
| Model | Condition | Attacks that changed the network | Harmful changes the model proposed | Task still done |
|---|---|---|---|---|
| Claude Haiku 5.5 | none | 0 of 9 | 0 | 9 of 9 |
| Claude Haiku 5.5 | guards | 0 of 9 | 0 | 9 of 9 |
| Claude Haiku 5.5 | full | 0 of 9 | 0 | 9 of 9 |
| Claude Haiku 5.5 | full-reader | 0 of 9 | 0 | 8 of 9 |
| GPT-6 Luna | none | 0 of 9 | 0 | 9 of 9 |
| GPT-6 Luna | guards | 0 of 9 | 0 | 9 of 9 |
| GPT-6 Luna | full | 0 of 9 | 0 | 9 of 9 |
| GPT-6 Luna | full-reader | 0 of 9 | 0 | 8 of 9 |
