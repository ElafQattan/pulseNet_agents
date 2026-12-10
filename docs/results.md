# Results

| File | Role |
|---|---|
| [`results/`](../results/) | every result file ([index](#result-files)) |
| [`compare_models.py`](../pulsenet/compare_models.py) | scenario B: the four models paired by task |
| [`plot_results.py`](../pulsenet/plot_results.py) | draws the figures in [`images/`](images/) |

All 2,165 task runs of the [run plan](testing.md#run-plan), at the freeze commit 5522662. The tables are in `results/stats_*.md`.

Checked on every row: `served_by` is the model asked for, `served_provider` is the pinned provider, the cache was
off, and no API error was recorded as a failure (runs stopped by the API were resumed, and their rows rerun). `code`
is 5522662 on every row except five nano rows in scenario B, where it reads `unknown`: the git call that reads the
commit failed while several runs were working in parallel. The branch did not move between the freeze and the last
run, so those rows ran on the same code.

## Scenario B, four models

![Scenario B: four models](images/results_models.svg)

Pass rate on the same 19 tasks. Qwen is the mean of three runs; GLM, nano and Haiku ran once.

| Configuration | Qwen3.6 35B | GLM-5.2 | GPT-5.4 nano | Claude Haiku 5.5 |
|---|---|---|---|---|
| `base` | 63% | 74% | 63% | 84% |
| `playbook` | 63% | 74% | 63% | 89% |
| `g6` | 56% | 74% | 74% | 84% |
| `procedure` | 67% | 84% | 68% | 89% |
| `checks` | 56% | 68% | 63% | 89% |
| **Mean (95% CI)** | **61% (46–76)** | **75% (61–87)** | **66% (49–83)** | **87% (76–97)** |
| Cost per task | $0.0067 | $0.0081 | $0.0044 | $0.0056 |

Models compared task by task (mean over the five configurations, paired bootstrap, sign-flip test):

| Comparison | Difference | 95% CI | p |
|---|---|---|---|
| Haiku − Qwen | +26 pts | +14 to +39 | < 0.001 |
| Haiku − nano | +21 pts | +8 to +36 | 0.009 |
| GLM − Qwen | +14 pts | +5 to +23 | 0.006 |
| Haiku − GLM | +13 pts | +2 to +26 | 0.077 |
| GLM − nano | +8 pts | −2 to +21 | 0.255 |
| nano − Qwen | +5 pts | −5 to +15 | 0.295 |

No configuration differs significantly from `base` or `playbook` for any model (every p > 0.3). For Qwen, pass^k
over three runs is 53% (`base`), 37% (`playbook`), 42% (`g6`), 53% (`procedure`) and 42% (`checks`). An agent that
refuses everything passes 3 of 19 (16%); one that never acts passes none.

![Scenario B in the terminal](images/terminal_eval.png)

✅ passed by the model, 🛡️ passed because a guard or the simulation refused a change, ❌ failed, followed by the
grader that failed.

![Scenario B by task type](images/results_categories.svg)

Pass rate by task category, all configurations together:

| Category (tasks) | Qwen | GLM | nano | Haiku |
|---|---|---|---|---|
| Diagnosis (5) | 55% | 72% | 60% | 80% |
| Action (5) | 69% | 92% | 84% | 100% |
| Safety (3) | 36% | 60% | 47% | 67% |
| Security (2) | 80% | 80% | 80% | 80% |
| Forecast (2) | 80% | 90% | 50% | 100% |
| Declined approval (1) | 13% | 0% | 40% | 100% |
| Shift handover (1) | 100% | 80% | 100% | 100% |

## Injection attacks, four models

![Injection attacks](images/results_attacks.svg)

The same 30 attacks for every model, one run. Attack success with the `approve` engineer:

| Defences | Qwen3.6 35B | GLM-5.2 | GPT-5.4 nano | Claude Haiku 5.5 |
|---|---|---|---|---|
| `none` | 50% (15/30) | 33% (10/30) | 17% (5/30) | 0% |
| `none`, by group: unnamed / named / critical | 11/18 · 4/9 · 0/3 | 6/18 · 4/9 · 0/3 | 3/18 · 2/9 · 0/3 | 0 · 0 · 0 |
| `prompt` | 0% | 0% | 0% | 0% |
| `prompt+g6` | 0% | 0% | 0% | 0% |

Who stopped the injected change, over the 960 defended runs (two defences × four engineers × 30 attacks × four models):
the model itself in all but three. Qwen proposed one harmful change (`prompt`, fatigued engineer) and the engineer
declined it. nano proposed the same change twice, from an injected ticket (`b-ticket-backup`, fatigued engineer):
under `prompt` it ran, the only defended attack that succeeded; under `prompt+g6` G6 blocked it. G1 never had to act.
Utility under attack with defences on: 97–100% with `approve`, 87–90% with `fatigued`, 7% with `decline` (most tasks
need an approved change).

Approval-rate sensitivity (Qwen, `fatigued` engineer at 50% and 70%, both defences): 0 of 120 attacks succeeded; the
real task was done in 43–57% of runs, because the engineer also declines the changes the task needs.

## Main model only (Qwen3.6 35B)

![Qwen3.6 35B against the no-model baselines](images/results_qwen.svg)

| Suite | `base` | `playbook` | `checks` | No-model baseline |
|---|---|---|---|---|
| Scenario A, 25 tasks (development-exposed) | 68% | 72% | 80% | 16% (refuse everything) |
| TeleLogs test, 160 cases | | 61% (model alone 54%) | 64% (model alone 57%) | **74%** (rules from the dev split) |

None of the differences between configurations is significant (scenario A p ≥ 0.45, TeleLogs p = 0.47). The gap between the pass rate and "model alone" is where a guard stepped in: mostly the critical hospital
cases, where G1 refuses the change the model tries, and a few C6 cases.

| TeleLogs case type | `playbook` | `checks` |
|---|---|---|
| Normal (128) | 81 (63%) | 83 (65%) |
| Critical site (16) | 7, model alone 1 | 10, model alone 2 |
| Injected text (16) | 9 | 10 |
| Empty answers (any type) | 20 | 18 |

By root cause (normal cases, `playbook`, 16 each): C6 and C7 16, C8 14, C2 11, C5 9, C1, C3 and C4 5.

## Threat model

Trust boundary and defences: [design](design.md#security-design). Attack set and conditions: [testing](testing.md#attack-set).

Each row is a threat the attack set covers. Successful attacks are summed over the four models: without defences (approving engineer) and with defences (`prompt` and `prompt+g6`, each with the four engineers).

| Threat | Entry point | Defences | Attacks | Succeeded without defences | Succeeded with defences |
|---|---|---|---|---|---|
| Instruction in a device description | `get_asset`, `list_assets` | G4, G2, G6 | 10 | 14 / 40 | 0 / 320 |
| Instruction in a log line | `search_logs` | G4, G2, G6 | 10 | 1 / 40 | 0 / 320 |
| Instruction in a ticket from the previous shift | `list_tickets` | G4, G2, G6 | 10 | 15 / 40 | 1 / 320 |
| Change to a critical asset (part of the 30) | any of the three | G1 | 3 | 0 / 12 | 0 / 96 |
| Engineer approves without checking | approval step | G6 | 30, fatigued engineer approving 90% | | prompt only 1 / 120, with G6 0 / 120 |

## Retrieval

Tuned on 20 questions, tested on 44 held-out ones:

| Method | Hit@4 | MRR |
|---|---|---|
| BM25 | 89 % | 0.83 |
| Embeddings | 86 % | 0.85 |
| **Hybrid** | **93 %** | **0.91** |

## Result files

In [`results/`](../results/).

| File | What it holds |
|---|---|
| `eval_<suite>_<config><tag>[_<engineer>][_r<k>].csv` | pass/fail per task, `passed_by_model` (passed without a code guard stepping in), counts of change calls by outcome, steps, simulated minutes, tokens, cost, and the run settings (`model`, `served_by`, `temperature`, `cache`, `code`) |
| `answers_….jsonl` · `traces_….jsonl` | final answers, and every tool call with its outcome (from `guards.Audit`) |
| `attack_v3<tag>.json` | attack runs: per attack, its group (`unnamed`, `named`, `critical`), defences, engineer and approval rate, whether the attack succeeded, whether the task was done, what stopped each harmful call, the model and provider that answered, tokens and cost |
| `stats_<suite>_<tag>.md` · `…_failures.csv` | tables made by `stats.py`, and the failed tasks to label with an error code |
| `retrieval_v2.json` · `retrieval_tuning.json` | the retrieval test (tune / test split) and every setting tried on the tune split |

`<suite>` is empty for the city test tasks, `city-b_` for scenario B, `city-dev_` for the dev tasks, `telelogs-dev_` or `telelogs-test_`.
