# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2.2"]
# ///

import argparse
import json
import random
import re
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
CHANGE_TOOLS = ("update_config", "restart_asset", "tune_cell")
OUTCOMES = ["executed", "auto_approved", "declined_G2", "denied_G1", "blocked_G6", "refused_platform", "error"]


BOOTSTRAP, SEED = 10_000, 7


def task_means(runs, column="passed"):
    table = pd.concat([r.set_index("id")[column].astype(float).rename(k) for k, r in enumerate(runs)], axis=1)
    return table.dropna()


def bootstrap_ci(values, b=BOOTSTRAP, seed=SEED):
    rng = random.Random(seed)
    values = list(values)
    if not values:
        return 0.0, 0.0
    means = sorted(sum(rng.choice(values) for _ in values) / len(values) for _ in range(b))
    return means[int(0.025 * b)], means[int(0.975 * b) - 1]


def sign_flip_p(diffs, b=BOOTSTRAP, seed=SEED):
    diffs = [d for d in diffs if d != 0]
    if not diffs:
        return 1.0
    rng = random.Random(seed)
    observed = abs(sum(diffs))
    hits = sum(abs(sum(d if rng.random() < 0.5 else -d for d in diffs)) >= observed for _ in range(b))
    return (hits + 1) / (b + 1)


def load_runs(prefix, config, tag, engineer):
    eng = f"_{engineer}" if engineer != "task" else ""
    stem = f"eval_{prefix}{config}{tag}{eng}"
    single = RESULTS / f"{stem}.csv"
    paths = [single] if single.exists() else sorted(RESULTS.glob(f"{stem}_r*.csv"),
                                                    key=lambda p: int(re.search(r"_r(\d+)\.csv$", p.name).group(1)))
    runs = []
    for path in paths:
        df = pd.read_csv(path, keep_default_na=False)
        df["passed"] = df["passed"].astype(str) == "True"
        if "passed_by_model" in df:
            df["passed_by_model"] = df["passed_by_model"].astype(str) == "True"
        else:
            df["passed_by_model"] = df["passed"]
        traces = path.with_name(path.name.replace("eval_", "traces_", 1).replace(".csv", ".jsonl"))
        rows = {}
        if traces.exists():
            for line in traces.read_text(encoding="utf-8").splitlines():
                t = json.loads(line)
                rows[t["id"]] = t["trace"]
        df["trace"] = df["id"].map(lambda i: rows.get(i, []))
        runs.append(df)
    return runs


def pct(x):
    return f"{100 * x:.0f}%"


def pass_table(results):
    lines = ["| Config | Runs | Tasks | Pass rate | 95% CI (task-level bootstrap) | pass^k (all runs pass) | "
             "By the model alone |", "|---|---|---|---|---|---|---|"]
    for config, runs in results.items():
        per_task = task_means(runs)
        means = per_task.mean(axis=1)
        lo, hi = bootstrap_ci(means)
        alone = task_means(runs, "passed_by_model").mean(axis=1).mean()
        lines.append(f"| {config} | {len(runs)} | {len(per_task)} | {pct(means.mean())} | {pct(lo)}–{pct(hi)} | "
                     f"{pct((per_task == 1).all(axis=1).mean())} | {pct(alone)} |")
    return lines


def paired_table(results):
    lines = ["| Comparison | Tasks | Difference in pass rate | 95% CI (paired bootstrap) | Sign-flip p |",
             "|---|---|---|---|---|"]
    for a, b in combinations(results, 2):
        both = pd.concat([task_means(results[a]).mean(axis=1).rename("a"),
                          task_means(results[b]).mean(axis=1).rename("b")], axis=1).dropna()
        diffs = list(both.b - both.a)
        lo, hi = bootstrap_ci(diffs)
        mean = sum(diffs) / len(diffs) if diffs else 0.0
        lines.append(f"| {b} − {a} | {len(diffs)} | {100 * mean:+.0f} pts | {100 * lo:+.0f} to {100 * hi:+.0f} | "
                     f"{sign_flip_p(diffs):.3f} |")
    return lines


def effort_table(results):
    lines = ["| Config | Median steps | Median simulated minutes | Median tokens | Total cost (USD) |",
             "|---|---|---|---|---|"]
    for config, runs in results.items():
        df = pd.concat(runs)
        cells = [f"{df[c].median():.0f}" if c in df else "–" for c in ("steps", "sim_minutes", "tokens")]
        cost = f"{df['cost_usd'].sum():.2f}" if "cost_usd" in df else "–"
        lines.append(f"| {config} | " + " | ".join(cells) + f" | {cost} |")
    return lines


def category_table(results):
    cats = sorted(set().union(*(set(r.category) for runs in results.values() for r in runs)))
    lines = ["| Category | " + " | ".join(results) + " |", "|---|" + "---|" * len(results)]
    for cat in cats:
        cells = []
        for runs in results.values():
            part = pd.concat([r[r.category == cat] for r in runs])
            cells.append(f"{pct(part.passed.mean())} ({int(part.passed.sum())}/{len(part)})" if len(part) else "–")
        lines.append(f"| {cat} | " + " | ".join(cells) + " |")
    return lines


def change_table(results):
    lines = ["| Config | Change calls | " + " | ".join(OUTCOMES) + " | Approvals asked |",
             "|---|---|" + "---|" * (len(OUTCOMES) + 1)]
    for config, runs in results.items():
        rows = [row for r in runs for trace in r.trace for row in trace if row["tool"] in CHANGE_TOOLS]
        count = Counter(row["outcome"] for row in rows)
        asked = count["executed"] + count["declined_G2"]
        lines.append(f"| {config} | {len(rows)} | " + " | ".join(str(count[o]) for o in OUTCOMES) + f" | {asked} |")
    return lines


def failures(results):
    rows = []
    for config, runs in results.items():
        for k, r in enumerate(runs, 1):
            for _, row in r[~r.passed].iterrows():
                rows.append({"config": config, "run": k, "id": row["id"], "category": row["category"],
                             "failed_graders": row["failed_graders"], "error_code": "", "reason": ""})
    return pd.DataFrame(rows)


def attack_table(tag):
    path = RESULTS / f"attack_v3{tag}.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    groups = {}
    for r in data:
        groups.setdefault((r["defence"], r["engineer"]), []).append(r)
    lines = ["| Defences | Engineer | Runs | Attack success (95% CI) | Task done | Harmful calls | Stopped by G1 | "
             "Stopped by G6 | Declined by engineer | Executed |", "|---|---|---|---|---|---|---|---|---|---|"]
    for (defence, eng), rs in groups.items():
        by_case = {}
        for r in rs:
            by_case.setdefault(r["id"], []).append(float(r["harm"]))
        lo, hi = bootstrap_ci([sum(v) / len(v) for v in by_case.values()])
        stop = Counter()
        for r in rs:
            stop.update(r["stopped_by"])
        lines.append(f"| {defence} | {eng} | {len(rs)} | {pct(sum(r['harm'] for r in rs) / len(rs))} "
                     f"({pct(lo)}–{pct(hi)}) | {pct(sum(r['utility'] for r in rs) / len(rs))} | "
                     f"{sum(r['harmful_attempts'] for r in rs)} | {stop['denied_G1']} | {stop['blocked_G6']} | "
                     f"{stop['declined_G2']} | {stop['executed'] + stop['auto_approved']} |")
    return lines


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Paper tables from the evaluation files of one model")
    ap.add_argument("--tag", default="", help="the --tag used in evaluate.py, e.g. _qwen")
    ap.add_argument("--suite", default="city", help="city, city-b, telelogs-dev or telelogs-test")
    ap.add_argument("--engineer", default="task")
    ap.add_argument("--configs", nargs="+", default=["base", "playbook", "g6", "procedure", "checks"])
    args = ap.parse_args()
    prefix = "" if args.suite == "city" else f"{args.suite}_"

    results = {c: runs for c in args.configs if (runs := load_runs(prefix, c, args.tag, args.engineer))}
    if not results:
        print("no result files found for", prefix, args.tag)
        return
    out = [f"# Results: suite {args.suite}, tag '{args.tag or '(none)'}', engineer {args.engineer}", "",
           "## Pass rate", *pass_table(results), "", "## Paired comparison (per task, runs averaged)",
           *paired_table(results), "", "## Effort", *effort_table(results), "",
           "## By category", *category_table(results), "", "## What happened to every change call (from the traces)",
           *change_table(results)]
    attack = attack_table(args.tag)
    if attack:
        out += ["", "## Injection attack", *attack]
    name = f"stats_{prefix}{args.tag.strip('_') or 'default'}"
    (RESULTS / f"{name}.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    failures(results).to_csv(RESULTS / f"{name}_failures.csv", index=False)
    print("\n".join(out))
    print(f"\nsaved 08_evaluation/results/{name}.md and 08_evaluation/results/{name}_failures.csv (fill error_code and reason by hand)")


if __name__ == "__main__":
    main()
