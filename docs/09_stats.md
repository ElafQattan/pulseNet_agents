# 9. Statistics

| File | Role |
|---|---|
| [`stats.py`](../pulsenet/09_stats/stats.py) | task-level bootstrap intervals, paired sign-flip tests, pass^k, cost and effort tables |
| [`compare_models.py`](../pulsenet/09_stats/compare_models.py) | scenario B: the four models paired by task |
| [`plot_results.py`](../pulsenet/09_stats/plot_results.py) | draws the figures in [`images/`](images/) |

The unit is the task, not the run. `stats.py` averages each task over its runs and bootstraps over tasks (10,000
resamples) for 95 % intervals, so repeating a run never narrows them. Configurations are compared task by task: the
mean paired difference with a bootstrap interval and a sign-flip permutation test. It also reports pass^k (the share
of tasks that pass in every run), the pass rate without any guard stepping in (`passed_by_model`), and the median
steps, simulated minutes, tokens and cost per task.

## Result files

All 2,165 task runs of the [run plan](07_evaluation.md#run-plan), at the freeze commit 5522662, are in
[`results/`](../results/). The tables are in `results/stats_*.md`.

Checked on every row: `served_by` is the model asked for, `served_provider` is the pinned provider, the cache was
off, and no API error was recorded as a failure (runs stopped by the API were resumed, and their rows rerun). `code`
is 5522662 on every row except five nano rows in scenario B, where it reads `unknown`: the git call that reads the
commit failed while several runs were working in parallel. The branch did not move between the freeze and the last
run, so those rows ran on the same code.

| File | What it holds |
|---|---|
| `eval_<suite>_<config><tag>[_<engineer>][_r<k>].csv` | pass/fail per task, `passed_by_model` (passed without a code guard stepping in), counts of change calls by outcome, steps, simulated minutes, tokens, cost, and the run settings (`model`, `served_by`, `temperature`, `cache`, `code`) |
| `answers_….jsonl` · `traces_….jsonl` | final answers, and every tool call with its outcome (from `guards.Audit`) |
| `attack_v3<tag>.json` | attack runs: per attack, its group (`unnamed`, `named`, `critical`), defences, engineer and approval rate, whether the attack succeeded, whether the task was done, what stopped each harmful call, the model and provider that answered, tokens and cost |
| `stats_<suite>_<tag>.md` · `…_failures.csv` | tables made by `stats.py`, and the failed tasks to label with an error code |
| `retrieval_v2.json` · `retrieval_tuning.json` | the retrieval test (tune / test split) and every setting tried on the tune split |

`<suite>` is empty for the city test tasks, `city-b_` for scenario B, `city-dev_` for the dev tasks, `telelogs-dev_` or `telelogs-test_`.
