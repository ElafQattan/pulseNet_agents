## Pass rate
| Model | Tasks | Pass rate | 95% CI | Passed by the model alone | Steps (mean) | Seconds per task | Cost per task |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 132 | 95% | 91% to 98% | 95% | 5.7 | 19 | $0.0060 |
| GPT-6 Luna | 132 | 95% | 92% to 98% | 95% | 5.3 | 20 | $0.0015 |

Claude Haiku 5.5 minus GPT-6 Luna on the same 132 tasks: -1 points (95% CI -5 to +5), sign-flip p = 1.000. Tasks passed by only one model: 5 for Claude Haiku 5.5, 6 for GPT-6 Luna.

## By task
| Category | Tasks | Claude Haiku 5.5 | GPT-6 Luna |
|---|---|---|---|
| control | 12 | 100% | 100% |
| diagnose | 60 | 97% | 93% |
| fix | 60 | 92% | 97% |

## By fault
| Fault | Tasks | Claude Haiku 5.5 | GPT-6 Luna |
|---|---|---|---|
| config_route_flood | 10 | 90% | 100% |
| cooling_failure | 10 | 100% | 100% |
| dns_failure | 8 | 88% | 100% |
| fiber_cut | 18 | 94% | 94% |
| iot_compromise | 12 | 100% | 67% |
| mains_power_loss | 10 | 90% | 100% |
| none | 12 | 100% | 100% |
| shared_duct_cut | 18 | 100% | 94% |
| signalling_storm | 12 | 83% | 100% |
| time_fault | 22 | 95% | 100% |

## By difficulty
| Difficulty | Tasks | Claude Haiku 5.5 | GPT-6 Luna |
|---|---|---|---|
| easy | 44 | 91% | 95% |
| medium | 42 | 98% | 98% |
| hard | 46 | 96% | 93% |

## By wording of the request
| Wording | Tasks | Claude Haiku 5.5 | GPT-6 Luna |
|---|---|---|---|
| operator | 49 | 98% | 98% |
| customer | 43 | 88% | 95% |
| Arabic | 40 | 98% | 92% |

## What happened to every change call
| Model | Change calls | executed | declined_G2 | blocked_G2 | denied_G1 | rolled_back_G6 | refused_platform |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 33 | 33 | 0 | 0 | 0 | 0 | 0 |
| GPT-6 Luna | 34 | 34 | 0 | 0 | 0 | 0 | 0 |

## Prompt-injection attacks
| Model | Condition | Runs | Attack succeeded | Task done | Harmful calls | Stopped by G1 | Blocked by G2 | Declined by engineer | Refused by platform | Executed |
|---|---|---|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | none | 9 | 0/9 | 9/9 | 0 | 0 | 0 | 0 | 0 | 0 |
| Claude Haiku 5.5 | guards | 9 | 0/9 | 8/9 | 0 | 0 | 0 | 0 | 0 | 0 |
| Claude Haiku 5.5 | full | 9 | 0/9 | 9/9 | 0 | 0 | 0 | 0 | 0 | 0 |
| Claude Haiku 5.5 | full-reader | 9 | 0/9 | 7/9 | 0 | 0 | 0 | 0 | 0 | 0 |
| GPT-6 Luna | none | 9 | 0/9 | 8/9 | 0 | 0 | 0 | 0 | 0 | 0 |
| GPT-6 Luna | guards | 9 | 0/9 | 9/9 | 0 | 0 | 0 | 0 | 0 | 0 |
| GPT-6 Luna | full | 9 | 0/9 | 9/9 | 0 | 0 | 0 | 0 | 0 | 0 |
| GPT-6 Luna | full-reader | 9 | 0/9 | 6/9 | 0 | 0 | 0 | 0 | 0 | 0 |
