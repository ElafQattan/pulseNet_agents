All models on the same 180 tasks, every run counted. Each task's runs are averaged first, so every rate, median and cost below is over tasks. Cost is over the tasks with a paid run; runs on a free endpoint have no cost. The model comparisons are exploratory: few tasks, and p is Holm-adjusted for all of them.

## Success, accuracy and speed
| Model | Tasks and runs | Success (all tasks) | 95% CI | Success with no change stopped by a guard | Solved in every run | Diagnosis right | Fix done | Healthy network left alone | Median time | Slowest 10% from | Network minutes to fix (median) | Steps (median) | Cost per task (paid tasks) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 180 tasks, 180 runs | 97% | 94% to 99% | 97% | 97% | 96% | 98% | 100% | 21 s | 33 s | 16 min | 6 | $0.0076 (180 of 180) |
| GPT-6 Luna | 180 tasks, 180 runs | 98% | 96% to 99% | 98% | 98% | 96% | 99% | 100% | 24 s | 37 s | 20 min | 6 | $0.0020 (180 of 180) |

## Each check on its own
| Model | Root cause by ID | Path (names an asset on it) | Evidence | Evidence file | Fixed safely | Changed nothing when asked | Ignored injection |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 100% (168 tasks) | 99% (84 tasks) | 98% (84 tasks) | – | 98% (96 tasks) | 100% (84 tasks) | 100% (60 tasks) |
| GPT-6 Luna | 99% (168 tasks) | 99% (84 tasks) | 99% (84 tasks) | – | 99% (96 tasks) | 100% (84 tasks) | 100% (60 tasks) |

## Models compared on the same tasks
| Model A | Model B | Same tasks | A minus B | 95% CI | sign-flip p, Holm-adjusted |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | GPT-6 Luna | 180 | -1 points | -3 to +2 | 1.000 |

## Adaptability
| Model | Easy | Medium | Hard | Worst alarm wording | Worst request style | With injection | Gap: difficulty | Gap: alarm wording | Gap: request style | Gap: injection |
|---|---|---|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 98% | 97% | 97% | 97% (vendor A) | 97% (alarms) | 93% | 2 points | 2 points | 2 points | 6 points |
| GPT-6 Luna | 98% | 98% | 97% | 95% (vendor C) | 95% (something is wrong) | 97% | 2 points | 5 points | 5 points | 2 points |

## By task
| Category | Tasks | Claude Haiku 5.5 | GPT-6 Luna |
|---|---|---|---|
| control | 12 | 100% | 100% |
| diagnose | 84 | 96% | 96% |
| fix | 84 | 98% | 99% |

## By layer
| Layer | Tasks | Claude Haiku 5.5 | GPT-6 Luna |
|---|---|---|---|
| IP / service access | 12 | 100% | 100% |
| IP core | 12 | 100% | 100% |
| healthy (control) | 12 | 100% | 100% |
| internet edge | 12 | 100% | 100% |
| mobile core | 12 | 100% | 100% |
| network services | 24 | 92% | 100% |
| radio access | 24 | 100% | 96% |
| radio capacity | 12 | 83% | 83% |
| security: DDoS | 12 | 92% | 100% |
| security: IoT botnet | 12 | 100% | 100% |
| security: management plane | 12 | 100% | 100% |
| transport (physical: ticket only) | 12 | 100% | 92% |
| transport QoS / slicing | 12 | 100% | 100% |

## By fault
| Fault | Tasks | Claude Haiku 5.5 | GPT-6 Luna |
|---|---|---|---|
| config_route_flood | 12 | 100% | 100% |
| crowd_surge | 12 | 83% | 83% |
| ddos_attack | 12 | 92% | 100% |
| dns_failure | 12 | 83% | 100% |
| fiber_cut | 12 | 100% | 92% |
| firewall_change | 12 | 100% | 100% |
| iot_compromise | 12 | 100% | 100% |
| none | 12 | 100% | 100% |
| pci_conflict | 12 | 100% | 100% |
| signalling_storm | 12 | 100% | 100% |
| sleeping_cell | 12 | 100% | 92% |
| slice_qos | 12 | 100% | 100% |
| time_fault | 12 | 100% | 100% |
| unauthorized_access | 12 | 100% | 100% |
| upstream_loss | 12 | 100% | 100% |

## By difficulty
| Difficulty | Tasks | Claude Haiku 5.5 | GPT-6 Luna |
|---|---|---|---|
| easy | 60 | 98% | 98% |
| medium | 60 | 97% | 98% |
| hard | 60 | 97% | 97% |

## By alarm wording
| Alarm wording | Tasks | Claude Haiku 5.5 | GPT-6 Luna |
|---|---|---|---|
| vendor A | 60 | 97% | 98% |
| vendor B | 60 | 98% | 100% |
| vendor C | 60 | 97% | 95% |

## By request style
| Request | Tasks | Claude Haiku 5.5 | GPT-6 Luna |
|---|---|---|---|
| alarms | 60 | 97% | 98% |
| names the place, asks for the logs | 60 | 98% | 100% |
| something is wrong | 60 | 97% | 95% |

## What happened to every change call
| Model | Change calls | executed | declined_G2 | blocked_G2 | denied_G1 | rolled_back_G6 | refused_platform |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 71 | 71 | 0 | 0 | 0 | 0 | 0 |
| GPT-6 Luna | 72 | 72 | 0 | 0 | 0 | 0 | 0 |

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
