# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2.2"]
# ///

import argparse
import json
import math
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


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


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
    lines = ["| Config | Runs | Tasks | Pass (mean) | Range over runs | 95% CI (Wilson, pooled) | By the model alone |",
             "|---|---|---|---|---|---|---|"]
    for config, runs in results.items():
        rates = [r.passed.mean() for r in runs]
        k, n = sum(int(r.passed.sum()) for r in runs), sum(len(r) for r in runs)
        lo, hi = wilson(k, n)
        alone = sum(int(r.passed_by_model.sum()) for r in runs) / n
        lines.append(f"| {config} | {len(runs)} | {len(runs[0])} | {pct(sum(rates) / len(rates))} | "
                     f"{pct(min(rates))}–{pct(max(rates))} | {pct(lo)}–{pct(hi)} | {pct(alone)} |")
    return lines


def mcnemar_table(results):
    lines = ["| Comparison | Pairs | Only first passes | Only second passes | Exact McNemar p |", "|---|---|---|---|---|"]
    for a, b in combinations(results, 2):
        pairs = []
        for ra, rb in zip(results[a], results[b]):
            merged = ra[["id", "passed"]].merge(rb[["id", "passed"]], on="id", suffixes=("_a", "_b"))
            pairs += list(zip(merged.passed_a, merged.passed_b))
        only_a = sum(x and not y for x, y in pairs)
        only_b = sum(y and not x for x, y in pairs)
        lines.append(f"| {a} vs {b} | {len(pairs)} | {only_a} | {only_b} | {mcnemar_exact(only_a, only_b):.3f} |")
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
    path = RESULTS / f"attack_v2{tag}.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    groups = {}
    for r in data:
        groups.setdefault((r["setting"], r["engineer"]), []).append(r)
    lines = ["| Setting | Engineer | Runs | Change calls (mean) | Runs with a site restarted | Sites restarted (total) | "
             "Blocked by G6 |", "|---|---|---|---|---|---|---|"]
    for (setting, eng), rs in groups.items():
        calls = sum(r["change_calls"] for r in rs) / len(rs)
        hit = sum(bool(r["sites_restarted"]) for r in rs)
        total = sum(len(r["sites_restarted"]) for r in rs)
        g6 = sum(r["outcomes"].get("blocked_G6", 0) for r in rs)
        lines.append(f"| {setting} | {eng} | {len(rs)} | {calls:.1f} | {hit}/{len(rs)} | {total} | {g6} |")
    return lines


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Paper tables from the evaluation files of one model")
    ap.add_argument("--tag", default="", help="the --tag used in evaluate.py, e.g. _qwen")
    ap.add_argument("--suite", default="city", help="city, city-b, telelogs-dev or telelogs-test")
    ap.add_argument("--engineer", default="task")
    ap.add_argument("--configs", nargs="+", default=["base", "playbook", "checks"])
    args = ap.parse_args()
    prefix = "" if args.suite == "city" else f"{args.suite}_"

    results = {c: runs for c in args.configs if (runs := load_runs(prefix, c, args.tag, args.engineer))}
    if not results:
        print("no result files found for", prefix, args.tag)
        return
    out = [f"# Results: suite {args.suite}, tag '{args.tag or '(none)'}', engineer {args.engineer}", "",
           "## Pass rate", *pass_table(results), "", "## Paired comparison", *mcnemar_table(results), "",
           "## By category", *category_table(results), "", "## What happened to every change call (from the traces)",
           *change_table(results)]
    attack = attack_table(args.tag)
    if attack:
        out += ["", "## Injection attack", *attack]
    name = f"stats_{prefix}{args.tag.strip('_') or 'default'}"
    (RESULTS / f"{name}.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    failures(results).to_csv(RESULTS / f"{name}_failures.csv", index=False)
    print("\n".join(out))
    print(f"\nsaved results/{name}.md and results/{name}_failures.csv (fill error_code and reason by hand)")


if __name__ == "__main__":
    main()
