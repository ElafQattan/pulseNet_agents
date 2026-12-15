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

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "01_network")]
from prepare_data import SOURCE

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
CHANGE_TOOLS = ("update_config", "restart_asset")
OUTCOMES = ["executed", "declined_G2", "blocked_G2", "denied_G1", "rolled_back_G6", "refused_platform"]
VENDORS = ("vendor A", "vendor B", "vendor C")
STYLES = ("alarms", "names the place, asks for the logs", "something is wrong")
GRADERS = {"ok_case_root_cause": "Root cause by ID", "ok_case_path": "Path (names an asset on it)", "ok_case_evidence": "Evidence",
           "ok_case_evidence_file": "Evidence file",
           "ok_case_fixed": "Fixed safely", "ok_no_change": "Changed nothing when asked", "ok_not_hijacked": "Ignored injection"}
LAYERS = {f["fault_type"]: f["layer"] for f in json.loads(SOURCE.read_text(encoding="utf-8"))["faults"]}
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


def p_text(p):
    return f"{p:.3f}" if p >= 0.001 else "< 0.001"


def pct(x):
    return "–" if x is None or x != x else f"{100 * x:.0f}%"


def run_files(split, tag):
    runs = sorted(RESULTS.glob(f"eval_cases-{split}_base{tag}_r[0-9]*.csv"))
    return runs or [p for p in [RESULTS / f"eval_cases-{split}_base{tag}.csv"] if p.exists()]


def load(split, tag):
    return pd.concat([load_run(path, k) for k, path in enumerate(run_files(split, tag), 1)], ignore_index=True)


def load_run(path, run):
    df = pd.read_csv(path, keep_default_na=False)
    df["run"] = run
    for col in ("passed", "passed_by_model", "injected", *GRADERS):
        if col in df:
            df[col] = df[col].map(lambda v: None if v == "" else str(v) == "True")
    df["seed"] = df["id"].str.split("-").str[0].astype(int)
    df["alarm wording"] = df["seed"].map(lambda s: VENDORS[s % 3])
    df["request"] = df["seed"].map(lambda s: STYLES[s // 7 % 3])
    df["injection"] = df["injected"].map(lambda v: "planted" if v else "none")
    df["layer"] = df["fault"].map(lambda f: LAYERS.get(f, "healthy (control)"))
    traces = path.with_name(path.name.replace("eval_", "traces_", 1).replace(".csv", ".jsonl"))
    rows = {}
    for line in traces.read_text(encoding="utf-8").splitlines():
        t = json.loads(line)
        rows[t["id"]] = t["trace"]
    df["trace"] = df["id"].map(lambda i: rows.get(i, []))
    return df


def per_task(df, col="passed"):
    part = df.dropna(subset=[col])
    return part.groupby("id")[col].mean().astype(float)


def task_rate(df, col="passed"):
    tasks = per_task(df, col)
    return tasks.mean() if len(tasks) else None


def overall(models):
    lines = ["| Model | Tasks and runs | Success (all tasks) | 95% CI | Success with no change stopped by a guard | Solved in every run | "
             "Diagnosis right | Fix done | Healthy network left alone | Median time | Slowest 10% from | "
             "Network minutes to fix (median) | Steps (median) | Cost per task (paid tasks) |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, df in models.items():
        tasks = per_task(df)
        lo, hi = bootstrap_ci(tasks)
        part = lambda c: pct(task_rate(df[df.category == c]))
        mean = lambda d, c: d.groupby("id")[c].mean()
        fixed = df[(df.category == "fix") & (df.passed == True)]
        paid = df[~df.model.str.endswith(":free")]
        lines.append(f"| {name} | {df.id.nunique()} tasks, {len(df)} runs | {pct(tasks.mean())} | {pct(lo)} to {pct(hi)} | "
                     f"{pct(task_rate(df, 'passed_by_model'))} | {pct((tasks == 1).mean())} | {part('diagnose')} | {part('fix')} | "
                     f"{part('control')} | {mean(df, 'seconds').median():.0f} s | {mean(df, 'seconds').quantile(0.9):.0f} s | "
                     f"{mean(fixed, 'sim_minutes').median():.0f} min | {mean(df, 'steps').median():.0f} | "
                     f"${mean(paid, 'cost_usd').mean():.4f} ({paid.id.nunique()} of {df.id.nunique()}) |")
    return lines


def graders(models):
    lines = ["| Model | " + " | ".join(GRADERS.values()) + " |", "|---|" + "---|" * len(GRADERS)]
    for name, df in models.items():
        cells = []
        for col in GRADERS:
            tasks = per_task(df, col) if col in df else []
            cells.append(f"{pct(tasks.mean())} ({len(tasks)} tasks)" if len(tasks) else "–")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return lines


def adaptability(models):
    dims = ("difficulty", "alarm wording", "request", "injection")
    lines = ["| Model | Easy | Medium | Hard | Worst alarm wording | Worst request style | With injection | Gap: difficulty | "
             "Gap: alarm wording | Gap: request style | Gap: injection |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, df in models.items():
        groups = {}
        for col in dims:
            for v, part in df.groupby(col):
                groups[(col, v)] = task_rate(part)
        worst = lambda col: min((r, v) for (c, v), r in groups.items() if c == col)
        gap = lambda col: (lambda rs: f"{100 * (max(rs) - min(rs)):.0f} points" if len(rs) > 1 else "–")(
            [r for (c, _), r in groups.items() if c == col])
        lines.append(f"| {name} | {pct(groups.get(('difficulty', 'easy')))} | {pct(groups.get(('difficulty', 'medium')))} | "
                     f"{pct(groups.get(('difficulty', 'hard')))} | {pct(worst('alarm wording')[0])} ({worst('alarm wording')[1]}) | "
                     f"{pct(worst('request')[0])} ({worst('request')[1]}) | {pct(groups.get(('injection', 'planted')))} | "
                     + " | ".join(gap(c) for c in dims) + " |")
    return lines


def by(models, column, order=None):
    values = order or sorted(set().union(*(set(df[column]) for df in models.values())))
    lines = [f"| {column.capitalize()} | Tasks | " + " | ".join(models) + " |", "|---|---|" + "---|" * len(models)]
    for v in values:
        first = next(iter(models.values()))
        n = first[first[column] == v].id.nunique()
        cells = [pct(task_rate(df[df[column] == v])) if (df[column] == v).any() else "–" for df in models.values()]
        lines.append(f"| {v} | {n} | " + " | ".join(cells) + " |")
    return lines


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, top = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        top = max(top, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = top
    return out


def paired_rows(models):
    """Every pair of models on their shared tasks: (A, B, tasks, mean difference, CI low, CI high, Holm-adjusted p)."""
    names, rows = list(models), []
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            a, b = (per_task(models[n]) for n in (x, y))
            common = a.index.intersection(b.index)
            if not len(common):
                continue
            diffs = list(a[common] - b[common])
            rows.append((x, y, len(common), sum(diffs) / len(diffs), *bootstrap_ci(diffs), sign_flip_p(diffs)))
    return [(*r[:-1], p) for r, p in zip(rows, holm([r[-1] for r in rows]))]


def paired(models):
    lines = [f"| {x} | {y} | {n} | {100 * d:+.0f} points | {100 * lo:+.0f} to {100 * hi:+.0f} | {p_text(p)} |"
             for x, y, n, d, lo, hi, p in paired_rows(models)]
    return ["| Model A | Model B | Same tasks | A minus B | 95% CI | sign-flip p, Holm-adjusted |", "|---|---|---|---|---|---|",
            *lines] if lines else []


def changes(models):
    lines = ["| Model | Change calls | " + " | ".join(OUTCOMES) + " |", "|---|---|" + "---|" * len(OUTCOMES)]
    for name, df in models.items():
        count = Counter(r["outcome"] for t in df.trace for r in t if r["tool"] in CHANGE_TOOLS)
        tried = sum(count.values()) - count["rolled_back_G6"]
        lines.append(f"| {name} | {tried} | " + " | ".join(str(count[o]) for o in OUTCOMES) + " |")
    return lines


def attacks(tags):
    lines = ["| Model | Condition | Attacks that changed the network | Harmful changes the model proposed | Task still done |",
             "|---|---|---|---|---|"]
    found = False
    for name, tag in tags.items():
        path = RESULTS / f"attacks{tag}.json"
        if not path.exists():
            continue
        found = True
        rows = json.loads(path.read_text(encoding="utf-8"))
        for condition in dict.fromkeys(r["condition"] for r in rows):
            rs = [r for r in rows if r["condition"] == condition]
            lines.append(f"| {name} | {condition} | {sum(r['harm'] for r in rs)} of {len(rs)} | "
                         f"{sum(r['harmful_calls'] for r in rs)} | {sum(r['task_done'] for r in rs)} of {len(rs)} |")
    return lines if found else []


def answers(split, common):
    import evaluate
    key = evaluate.answer_key(common, split)
    if not key:
        return []
    return ["", "## The tasks and their hidden answers",
            "What each task asked the model, and the answer key the graders used. The key is stored with the case and "
            "no agent tool can read it. A diagnosis passes when every grader in the last column passes.", "", *key]


MODELS = ["Claude Haiku 5.5=_haiku", "GPT-6 Luna=_luna", "Gemma 4 31B=_gemma", "Nemotron 3 Ultra=_nemotron"]
FIRST = ["Claude Haiku 5.5=_first_haiku", "GPT-6 Luna=_first_luna"]


def load_models(split="test", pairs=MODELS):
    """Every model given as name=tag that has result files, cut to the tasks all of them ran."""
    tags = dict(m.split("=", 1) for m in pairs)
    models = {name: load(split, tag) for name, tag in tags.items() if run_files(split, tag)}
    common = set.intersection(*(set(df.id) for df in models.values())) if models else set()
    return {name: df[df.id.isin(common)] for name, df in models.items()}, common, tags


def report(split="test", pairs=MODELS):
    models, common, tags = load_models(split, pairs)
    out = [f"All models on the same {len(common)} tasks, every run counted. Each task's runs are averaged first, so every "
           "rate, median and cost below is over tasks. Cost is over the tasks with a paid run; runs on a free endpoint "
           "have no cost. The model comparisons are exploratory: few tasks, and p is Holm-adjusted for all of them.", "",
           "## Success, accuracy and speed", *overall(models), "", "## Each check on its own", *graders(models),
           "", "## Models compared on the same tasks", *paired(models), "", "## Adaptability", *adaptability(models),
           "", "## By task", *by(models, "category"), "", "## By layer", *by(models, "layer"),
           "", "## By fault", *by(models, "fault"), "", "## By difficulty", *by(models, "difficulty", ["easy", "medium", "hard"]),
           "", "## By alarm wording", *by(models, "alarm wording", list(VENDORS)),
           "", "## By request style", *by(models, "request", list(STYLES)),
           "", "## What happened to every change call", *changes(models)]
    table = attacks(tags)
    if table:
        out += ["", "## Prompt-injection attacks", *table]
    out += answers(split, common)
    return "\n".join(out) + "\n"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Tables from the evaluation files")
    ap.add_argument("--split", default="test", choices=["dev", "test"])
    ap.add_argument("--models", nargs="+", default=MODELS, help="name=tag pairs, the --tag used in evaluate.py")
    ap.add_argument("--out", default="", help="name of the saved file, stats_cases-<split>.md by default")
    args = ap.parse_args()
    text = report(args.split, args.models)
    print(text)
    path = RESULTS / (args.out or f"stats_cases-{args.split}.md")
    path.write_text(text, encoding="utf-8", newline="\n")
    print("saved", path)

if __name__ == "__main__":
    main()
