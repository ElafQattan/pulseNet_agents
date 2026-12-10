# 9. Statistics

| File | Role |
|---|---|
| [`stats.py`](../pulsenet/09_stats/stats.py) | task-level bootstrap intervals, paired sign-flip tests, pass^k, cost and effort tables |
| [`compare_models.py`](../pulsenet/09_stats/compare_models.py) | scenario B: the four models paired by task |
| [`plot_results.py`](../pulsenet/09_stats/plot_results.py) | draws the figures in [`images/`](images/) |

```mermaid
flowchart LR
  R["eval_*.csv<br/>one row per task run"] --> M["task means<br/>average over runs"]
  M --> P["pass rate<br/>bootstrap 95% CI"]
  M --> K["pass^k"]
  M --> D["paired differences<br/>per task"]
  D --> C["bootstrap 95% CI"]
  D --> S["sign-flip p"]
```

The unit is the task, not the run, so repeating a run never narrows an interval. Each task $t$ of $T$ ran $k$ times
with $x_{t,r} = 1$ if run $r$ passed and 0 if not (a run passes only if every grader passes):

```math
\bar{x}_t = \frac{1}{k}\sum_{r=1}^{k} x_{t,r}
\qquad
\text{pass rate} = \frac{1}{T}\sum_{t=1}^{T} \bar{x}_t
\qquad
\text{pass}^k = \frac{1}{T}\sum_{t=1}^{T} \mathbb{1}\left[\bar{x}_t = 1\right]
```

**Interval.** Draw $T$ task means with replacement, take their mean, repeat $B = 10{,}000$ times (seed 7), sort, and
keep the 2.5th and 97.5th percentiles.

**Paired comparison.** For configurations or models $a$ and $b$, the difference is taken per task,
$d_t = \bar{x}^{(b)}_t - \bar{x}^{(a)}_t$; its mean gets the same bootstrap interval. The sign-flip test drops ties
($d_t = 0$) and asks how often random signs give a sum at least as large as the observed one:

```math
p = \frac{1 + \#\left\{\, i \le B : \left|\textstyle\sum_t s_{i,t}\, d_t\right| \ge \left|\textstyle\sum_t d_t\right| \right\}}{B + 1},
\qquad s_{i,t} \in \{-1, +1\} \text{ with probability } \tfrac{1}{2}
```

```python
def bootstrap_ci(values, b=BOOTSTRAP, seed=SEED):
    rng = random.Random(seed)
    means = sorted(sum(rng.choice(values) for _ in values) / len(values) for _ in range(b))
    return means[int(0.025 * b)], means[int(0.975 * b) - 1]

def sign_flip_p(diffs, b=BOOTSTRAP, seed=SEED):
    diffs = [d for d in diffs if d != 0]
    rng = random.Random(seed)
    observed = abs(sum(diffs))
    hits = sum(abs(sum(d if rng.random() < 0.5 else -d for d in diffs)) >= observed for _ in range(b))
    return (hits + 1) / (b + 1)
```

`compare_models.py` first averages each task over the five configurations, then compares the models in pairs with
the same two functions. `stats.py` also reports the pass rate without any guard stepping in (`passed_by_model`), and
the median steps, simulated minutes, tokens and cost per task.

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
