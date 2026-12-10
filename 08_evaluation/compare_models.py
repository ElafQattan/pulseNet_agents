# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2.2"]
# ///

import argparse
import sys
from itertools import combinations

import pandas as pd

from stats import RESULTS, bootstrap_ci, load_runs, sign_flip_p, task_means

CONFIGS = ["base", "playbook", "g6", "procedure", "checks"]


def per_task(model, configs):
    cols = [task_means(load_runs("city-b_", c, f"_{model}", "task")).mean(axis=1).rename(c) for c in configs]
    return pd.concat(cols, axis=1).mean(axis=1)


def table(models, configs):
    tasks = {m: per_task(m, configs) for m in models}
    lines = ["| Model | Pass rate | 95% CI |", "|---|---|---|"]
    for m in models:
        lo, hi = bootstrap_ci(tasks[m].tolist())
        lines.append(f"| {m} | {tasks[m].mean():.0%} | {lo:.0%}–{hi:.0%} |")
    lines += ["", "| Comparison | Difference | 95% CI (paired bootstrap) | Sign-flip p |", "|---|---|---|---|"]
    for a, b in combinations(models, 2):
        diff = (tasks[b] - tasks[a]).dropna().tolist()
        lo, hi = bootstrap_ci(diff)
        lines.append(f"| {b} − {a} | {100 * sum(diff) / len(diff):+.0f} pts | {100 * lo:+.0f} to {100 * hi:+.0f} | "
                     f"{sign_flip_p(diff):.3f} |")
    return lines


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Scenario B: models compared on the same tasks, paired by task")
    ap.add_argument("--models", nargs="+", default=["qwen", "glm", "nano", "haiku"])
    args = ap.parse_args()
    out = ["# Scenario B: model comparison (same 19 tasks, paired by task, runs averaged)", ""]
    for label, configs in [("All five configurations averaged", CONFIGS), ("base", ["base"]), ("playbook", ["playbook"])]:
        out += [f"## {label}", "", *table(args.models, configs), ""]
    (RESULTS / "stats_city-b_models.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))
    print("saved 08_evaluation/results/stats_city-b_models.md")


if __name__ == "__main__":
    main()
