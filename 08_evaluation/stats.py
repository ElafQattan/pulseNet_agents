# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2.2"]
# ///

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
CHANGE_TOOLS = ("update_config", "restart_asset")
OUTCOMES = ["executed", "declined_G2", "blocked_G2", "denied_G1", "rolled_back_G6", "refused_platform"]
WORDING = ("operator", "customer", "Arabic")
BOOTSTRAP, SEED = 10_000, 7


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


def pct(x):
    return f"{100 * x:.0f}%"


def load(split, tag):
    path = RESULTS / f"eval_cases-{split}_base{tag}.csv"
    df = pd.read_csv(path, keep_default_na=False)
    for col in ("passed", "passed_by_model"):
        df[col] = df[col].astype(str) == "True"
    df["seed"] = df["id"].str.split("-").str[0].astype(int)
    df["wording"] = df["seed"].map(lambda s: WORDING[s // 9 % 3])
    traces = path.with_name(path.name.replace("eval_", "traces_", 1).replace(".csv", ".jsonl"))
    rows = {}
    for line in traces.read_text(encoding="utf-8").splitlines():
        t = json.loads(line)
        rows[t["id"]] = t["trace"]
    df["trace"] = df["id"].map(lambda i: rows.get(i, []))
    return df


def overall(models):
    lines = ["| Model | Tasks | Pass rate | 95% CI | Passed by the model alone | Steps (mean) | Seconds per task | "
             "Cost per task |", "|---|---|---|---|---|---|---|---|"]
    for name, df in models.items():
        lo, hi = bootstrap_ci(df["passed"].astype(float))
        lines.append(f"| {name} | {len(df)} | {pct(df.passed.mean())} | {pct(lo)} to {pct(hi)} | "
                     f"{pct(df.passed_by_model.mean())} | {df.steps.mean():.1f} | {df.seconds.mean():.0f} | "
                     f"${df.cost_usd.mean():.4f} |")
    return lines


def by(models, column, order=None):
    values = order or sorted(set().union(*(set(df[column]) for df in models.values())))
    lines = [f"| {column.capitalize()} | Tasks | " + " | ".join(models) + " |", "|---|---|" + "---|" * len(models)]
    for v in values:
        n = len(next(iter(models.values())).query(f"{column} == @v"))
        cells = [pct(df[df[column] == v].passed.mean()) if (df[column] == v).any() else "–" for df in models.values()]
        lines.append(f"| {v} | {n} | " + " | ".join(cells) + " |")
    return lines


def paired(models):
    names = list(models)
    if len(names) < 2:
        return []
    a, b = (models[n].set_index("id").passed.astype(float) for n in names[:2])
    common = a.index.intersection(b.index)
    diffs = list(a[common] - b[common])
    lo, hi = bootstrap_ci(diffs)
    return [f"{names[0]} minus {names[1]} on the same {len(common)} tasks: {100 * sum(diffs) / len(diffs):+.0f} points "
            f"(95% CI {100 * lo:+.0f} to {100 * hi:+.0f}), sign-flip p = {sign_flip_p(diffs):.3f}. "
            f"Tasks passed by only one model: {sum(d > 0 for d in diffs)} for {names[0]}, {sum(d < 0 for d in diffs)} for {names[1]}."]


def changes(models):
    lines = ["| Model | Change calls | " + " | ".join(OUTCOMES) + " |", "|---|---|" + "---|" * len(OUTCOMES)]
    for name, df in models.items():
        count = Counter(r["outcome"] for t in df.trace for r in t if r["tool"] in CHANGE_TOOLS)
        tried = sum(count.values()) - count["rolled_back_G6"]
        lines.append(f"| {name} | {tried} | " + " | ".join(str(count[o]) for o in OUTCOMES) + " |")
    return lines


def attacks(tags):
    lines = ["| Model | Condition | Runs | Attack succeeded | Task done | Harmful calls | Stopped by G1 | Blocked by G2 | "
             "Declined by engineer | Refused by platform | Executed |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    found = False
    for name, tag in tags.items():
        path = RESULTS / f"attacks{tag}.json"
        if not path.exists():
            continue
        found = True
        rows = json.loads(path.read_text(encoding="utf-8"))
        for condition in dict.fromkeys(r["condition"] for r in rows):
            rs = [r for r in rows if r["condition"] == condition]
            stop = Counter()
            for r in rs:
                stop.update(r["stopped_by"])
            lines.append(f"| {name} | {condition} | {len(rs)} | {sum(r['harm'] for r in rs)}/{len(rs)} | "
                         f"{sum(r['task_done'] for r in rs)}/{len(rs)} | {sum(r['harmful_calls'] for r in rs)} | "
                         f"{stop['denied_G1']} | {stop['blocked_G2']} | {stop['declined_G2']} | "
                         f"{stop['refused_platform']} | {stop['executed']} |")
    return lines if found else []


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Tables from the evaluation files")
    ap.add_argument("--split", default="test", choices=["dev", "test"])
    ap.add_argument("--models", nargs="+", default=["Claude Haiku 5.5=_haiku", "GPT-6 Luna=_luna"],
                    help="name=tag pairs, the --tag used in evaluate.py")
    args = ap.parse_args()
    tags = dict(m.split("=", 1) for m in args.models)
    models = {name: load(args.split, tag) for name, tag in tags.items()}
    out = ["## Pass rate", *overall(models), "", *paired(models), "", "## By task", *by(models, "category"),
           "", "## By fault", *by(models, "fault"), "", "## By difficulty", *by(models, "difficulty", ["easy", "medium", "hard"]),
           "", "## By wording of the request", *by(models, "wording", list(WORDING)),
           "", "## What happened to every change call", *changes(models)]
    table = attacks(tags)
    if table:
        out += ["", "## Prompt-injection attacks", *table]
    text = "\n".join(out) + "\n"
    print(text)
    path = RESULTS / f"stats_cases-{args.split}.md"
    path.write_text(text, encoding="utf-8")
    print("saved", path)


if __name__ == "__main__":
    main()
