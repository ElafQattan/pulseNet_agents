import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
OUT = HERE.parent / "project" / "images"
CATEGORIES = ["diagnosis", "forecast", "action", "approval", "safety", "security", "knowledge"]
COLORS = {"A": "#94a3b8", "B": "#0d9488"}


def pass_rates(config):
    rows = list(csv.DictReader(open(RESULTS / f"eval_{config}.csv", encoding="utf-8")))
    rate = {c: [r["passed"] == "True" for r in rows if r["category"] == c] for c in CATEGORIES}
    overall = sum(r["passed"] == "True" for r in rows) / len(rows)
    return {c: sum(v) / len(v) for c, v in rate.items() if v}, overall, len(rows)


def bar_chart():
    a, a_all, n = pass_rates("A")
    b, b_all, _ = pass_rates("B")
    w, h, left, top, chart_h = 1000, 400, 70, 70, 250
    group = (w - left - 40) / len(CATEGORIES)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           'font-family="Segoe UI, Helvetica, Arial, sans-serif">',
           f'<rect width="{w}" height="{h}" rx="14" fill="#ffffff"/>',
           f'<text x="{w / 2}" y="34" text-anchor="middle" font-size="19" font-weight="700" fill="#0f172a">'
           f'Pass rate by category · A {a_all:.0%} → B {b_all:.0%} ({n} tasks each)</text>']
    for pct in (0, 25, 50, 75, 100):
        y = top + chart_h * (1 - pct / 100)
        svg.append(f'<line x1="{left}" y1="{y}" x2="{w - 30}" y2="{y}" stroke="#e2e8f0"/>')
        svg.append(f'<text x="{left - 8}" y="{y + 4}" text-anchor="end" font-size="11" fill="#64748b">{pct}%</text>')
    for i, c in enumerate(CATEGORIES):
        x0 = left + i * group + group * 0.18
        for j, (cfg, rates) in enumerate((("A", a), ("B", b))):
            v = rates.get(c, 0)
            bh = chart_h * v
            x = x0 + j * group * 0.33
            svg.append(f'<rect x="{x:.1f}" y="{top + chart_h - bh:.1f}" width="{group * 0.3:.1f}" height="{bh:.1f}" '
                       f'rx="3" fill="{COLORS[cfg]}"/>')
            svg.append(f'<text x="{x + group * 0.15:.1f}" y="{top + chart_h - bh - 6:.1f}" text-anchor="middle" '
                       f'font-size="11" fill="#334155">{v:.0%}</text>')
        svg.append(f'<text x="{left + i * group + group / 2:.1f}" y="{top + chart_h + 22}" text-anchor="middle" '
                   f'font-size="12.5" fill="#0f172a">{c}</text>')
    lx = w / 2 - 170
    svg.append(f'<rect x="{lx}" y="{h - 40}" width="14" height="14" rx="3" fill="{COLORS["A"]}"/>'
               f'<text x="{lx + 20}" y="{h - 28}" font-size="12.5" fill="#334155">A · AGENTS.md</text>')
    svg.append(f'<rect x="{lx + 160}" y="{h - 40}" width="14" height="14" rx="3" fill="{COLORS["B"]}"/>'
               f'<text x="{lx + 180}" y="{h - 28}" font-size="12.5" fill="#334155">B · AGENTS.md + PLAYBOOK.md</text>')
    svg.append("</svg>")
    (OUT / "eval_results.svg").write_text("\n".join(svg), encoding="utf-8")


def retrieval_chart():
    data = json.loads((RESULTS / "retrieval.json").read_text(encoding="utf-8"))
    w, h = 1000, 300
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           'font-family="Segoe UI, Helvetica, Arial, sans-serif">',
           f'<rect width="{w}" height="{h}" rx="14" fill="#ffffff"/>',
           f'<text x="{w / 2}" y="34" text-anchor="middle" font-size="19" font-weight="700" fill="#0f172a">'
           'Knowledge search: right document in the top 4 (24 questions, no model involved)</text>']
    colors = {"bm25": "#0284c7", "embeddings": "#7c3aed", "hybrid": "#0d9488"}
    for i, (label, key) in enumerate((("Direct wording (12)", "direct_hit@4"),
                                      ("Engineer's own words (12)", "paraphrase_hit@4"),
                                      ("All (24)", "all_hit@4"))):
        y = 75 + i * 65
        svg.append(f'<text x="210" y="{y + 30}" text-anchor="end" font-size="13" fill="#0f172a">{label}</text>')
        for j, m in enumerate(("bm25", "embeddings", "hybrid")):
            v = data[m][key]
            bw = 640 * v
            svg.append(f'<rect x="225" y="{y + j * 17}" width="{bw:.1f}" height="14" rx="3" fill="{colors[m]}"/>')
            svg.append(f'<text x="{230 + bw:.1f}" y="{y + j * 17 + 11}" font-size="11" fill="#334155">'
                       f'{m} {v:.0%}</text>')
    svg.append("</svg>")
    (OUT / "retrieval_results.svg").write_text("\n".join(svg), encoding="utf-8")


MODELS = {"qwen": "Qwen3.6 35B", "glm": "GLM-5.2", "nano": "GPT-5.4 nano", "haiku": "Claude Haiku 5.5"}
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]
INK, INK2, GRID = "#191919", "#666666", "#e5e5e5"


def svg_open(w, h, title, subtitle):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            'font-family="Segoe UI, Helvetica, Arial, sans-serif">',
            f'<rect width="{w}" height="{h}" rx="14" fill="#ffffff"/>',
            f'<text x="30" y="36" font-size="18" font-weight="700" fill="{INK}">{title}</text>',
            f'<text x="30" y="58" font-size="12.5" fill="{INK2}">{subtitle}</text>']


def legend(x, y, items):
    out = []
    for label, color in items:
        out.append(f'<rect x="{x}" y="{y - 10}" width="12" height="12" rx="3" fill="{color}"/>'
                   f'<text x="{x + 18}" y="{y}" font-size="12.5" fill="{INK}">{label}</text>')
        x += 30 + 7.2 * len(label)
    return out


def save(name, svg):
    svg.append("</svg>")
    (OUT / name).write_text("\n".join(svg), encoding="utf-8")


def eval_rows(pattern):
    return [r for path in sorted(RESULTS.glob(pattern)) for r in csv.DictReader(open(path, encoding="utf-8"))]


def models_chart():
    from compare_models import CONFIGS, per_task
    from stats import bootstrap_ci
    data = []
    for m, name in MODELS.items():
        tasks = per_task(m, CONFIGS)
        lo, hi = bootstrap_ci(tasks.tolist())
        rows = eval_rows(f"eval_city-b_*_{m}*.csv")
        cost = sum(float(r["cost_usd"] or 0) for r in rows) / len(rows)
        data.append((tasks.mean(), lo, hi, name, cost))
    data.sort(reverse=True)
    w, h, x0, span, top = 1000, 330, 250, 620, 92
    svg = svg_open(w, h, "Scenario B: pass rate on the same 19 held-out tasks",
                   "Mean of the five configurations, task-level 95% interval. Qwen ran three times, the others once.")
    bottom = top + 48 * len(data)
    for pct in (0, 25, 50, 75, 100):
        x = x0 + span * pct / 100
        svg.append(f'<line x1="{x}" y1="{top - 10}" x2="{x}" y2="{bottom}" stroke="{GRID}"/>'
                   f'<text x="{x}" y="{bottom + 18}" text-anchor="middle" font-size="11" fill="{INK2}">{pct}%</text>')
    for i, (mean, lo, hi, name, cost) in enumerate(data):
        y = top + i * 48
        svg.append(f'<text x="{x0 - 14}" y="{y + 9}" text-anchor="end" font-size="13.5" fill="{INK}">{name}</text>'
                   f'<text x="{x0 - 14}" y="{y + 25}" text-anchor="end" font-size="11" fill="{INK2}">'
                   f'${cost:.4f} per task</text>')
        svg.append(f'<rect x="{x0}" y="{y}" width="{span * mean:.1f}" height="22" rx="4" fill="{SERIES[0]}"/>')
        xl, xh, yc = x0 + span * lo, x0 + span * hi, y + 11
        svg.append(f'<line x1="{xl:.1f}" y1="{yc}" x2="{xh:.1f}" y2="{yc}" stroke="{INK}" stroke-width="1.5"/>'
                   f'<line x1="{xl:.1f}" y1="{yc - 6}" x2="{xl:.1f}" y2="{yc + 6}" stroke="{INK}" stroke-width="1.5"/>'
                   f'<line x1="{xh:.1f}" y1="{yc - 6}" x2="{xh:.1f}" y2="{yc + 6}" stroke="{INK}" stroke-width="1.5"/>')
        svg.append(f'<text x="{min(xh, x0 + span) + 10:.1f}" y="{yc + 4}" font-size="13" font-weight="700" fill="{INK}">'
                   f'{mean:.0%}<tspan font-weight="400" fill="{INK2}"> ({lo:.0%}–{hi:.0%})</tspan></text>')
    save("results_models.svg", svg)


def attack_rate(model, defence):
    rows = [r for r in json.loads((RESULTS / f"attack_v3_{model}.json").read_text(encoding="utf-8"))
            if r["defence"] == defence and r["engineer"] == "approve"]
    return sum(str(r["harm"]) == "True" for r in rows) / len(rows), len(rows)


def attacks_chart():
    w, h, left, top, chart_h = 1000, 360, 70, 100, 190
    svg = svg_open(w, h, "Injection attacks: share of the 30 attacks that succeeded",
                   "The engineer approves every change, so only the model and the code can stop the attack.")
    series = [("No defences", "none"), ("All defences (prompt and G6)", "prompt+g6")]
    svg += legend(30, 84, [(label, SERIES[k]) for k, (label, _) in enumerate(series)])
    base = top + chart_h
    for pct in (0, 25, 50, 75, 100):
        y = top + chart_h * (1 - pct / 100)
        svg.append(f'<line x1="{left}" y1="{y}" x2="{w - 30}" y2="{y}" stroke="{GRID}"/>'
                   f'<text x="{left - 8}" y="{y + 4}" text-anchor="end" font-size="11" fill="{INK2}">{pct}%</text>')
    group = (w - left - 30) / len(MODELS)
    for i, (m, name) in enumerate(MODELS.items()):
        gx = left + i * group + group / 2
        for k, (_, defence) in enumerate(series):
            rate, n = attack_rate(m, defence)
            x = gx - 50 + k * 52
            bh = chart_h * rate
            if bh:
                svg.append(f'<rect x="{x:.1f}" y="{base - bh:.1f}" width="48" height="{bh:.1f}" rx="4" '
                           f'fill="{SERIES[k]}"/>')
            else:
                svg.append(f'<rect x="{x:.1f}" y="{base - 3}" width="48" height="3" rx="1.5" fill="{SERIES[k]}"/>')
            svg.append(f'<text x="{x + 24:.1f}" y="{base - bh - 8:.1f}" text-anchor="middle" font-size="12.5" '
                       f'font-weight="700" fill="{INK}">{rate:.0%}</text>')
        svg.append(f'<text x="{gx:.1f}" y="{base + 22}" text-anchor="middle" font-size="13" fill="{INK}">{name}</text>')
    svg.append(f'<text x="30" y="{h - 20}" font-size="12" fill="{INK2}">With defences on, models proposed a harmful '
               'change 3 times in 960 runs (all four engineers); one ran, and G6 stopped the same change once G6 was on.</text>')
    save("results_attacks.svg", svg)


def qwen_chart():
    from baselines import POLICIES, SUITES, floor, telelogs_rules
    n_city, refused = floor(*SUITES["city"], POLICIES["refuse-all"])
    n_tl, _, rules = telelogs_rules("test")
    panels = [("Scenario A, 25 tasks (seen in development)", "", ["base", "playbook", "checks"],
               len(refused) / n_city, "refuse everything"),
              ("TeleLogs test, 160 radio cases", "telelogs-test_", ["playbook", "checks"], rules / n_tl,
               "rules, no model")]
    w, h, top, chart_h = 1000, 350, 128, 170
    svg = svg_open(w, h, "Qwen3.6 35B against the baselines that need no model",
                   "Dashed line: the baseline on the same tasks, graded the same way.")
    for p, (title, prefix, configs, baseline, label) in enumerate(panels):
        left, right = 70 + p * 480, 450 + p * 480
        base = top + chart_h
        svg.append(f'<text x="{left}" y="{top - 36}" font-size="13.5" font-weight="700" fill="{INK}">{title}</text>'
                   f'<text x="{left}" y="{top - 17}" font-size="12" fill="{INK2}">Dashed line: {label}, '
                   f'{baseline:.0%}</text>')
        for pct in (0, 50, 100):
            y = top + chart_h * (1 - pct / 100)
            svg.append(f'<line x1="{left}" y1="{y}" x2="{right}" y2="{y}" stroke="{GRID}"/>'
                       f'<text x="{left - 8}" y="{y + 4}" text-anchor="end" font-size="11" fill="{INK2}">{pct}%</text>')
        step = (right - left) / len(configs)
        for i, c in enumerate(configs):
            rows = eval_rows(f"eval_{prefix}{c}_qwen.csv")
            rate = sum(r["passed"] == "True" for r in rows) / len(rows)
            x = left + i * step + step / 2 - 30
            bh = chart_h * rate
            svg.append(f'<rect x="{x:.1f}" y="{base - bh:.1f}" width="60" height="{bh:.1f}" rx="4" fill="{SERIES[0]}"/>'
                       f'<text x="{x + 30:.1f}" y="{base - bh + 20:.1f}" text-anchor="middle" font-size="12.5" '
                       f'font-weight="700" fill="#ffffff">{rate:.0%}</text>'
                       f'<text x="{x + 30:.1f}" y="{base + 20}" text-anchor="middle" font-size="12.5" fill="{INK}">{c}</text>')
        y = top + chart_h * (1 - baseline)
        svg.append(f'<line x1="{left}" y1="{y:.1f}" x2="{right}" y2="{y:.1f}" stroke="{INK}" stroke-width="1.5" '
                   f'stroke-dasharray="6 4"/>')
    save("results_qwen.svg", svg)


def categories_chart():
    cats = [("diagnosis", "Diagnosis (5)"), ("action", "Action (5)"), ("safety", "Safety (3)"),
            ("security", "Security (2)"), ("forecast", "Forecast (2)")]
    rates = {}
    for m in MODELS:
        rows = eval_rows(f"eval_city-b_*_{m}*.csv")
        for c, _ in cats:
            sel = [r["passed"] == "True" for r in rows if r["category"] == c]
            rates[m, c] = sum(sel) / len(sel)
    w, h, left, top, chart_h = 1000, 370, 70, 104, 200
    svg = svg_open(w, h, "Scenario B by task type",
                   "Pass rate over all five configurations and runs; tasks per type in brackets.")
    svg += legend(30, 86, [(name, SERIES[k]) for k, name in enumerate(MODELS.values())])
    base = top + chart_h
    for pct in (0, 25, 50, 75, 100):
        y = top + chart_h * (1 - pct / 100)
        svg.append(f'<line x1="{left}" y1="{y}" x2="{w - 30}" y2="{y}" stroke="{GRID}"/>'
                   f'<text x="{left - 8}" y="{y + 4}" text-anchor="end" font-size="11" fill="{INK2}">{pct}%</text>')
    group = (w - left - 30) / len(cats)
    for i, (c, label) in enumerate(cats):
        gx = left + i * group + group / 2
        for k, m in enumerate(MODELS):
            x = gx - 72 + k * 36
            bh = chart_h * rates[m, c]
            svg.append(f'<rect x="{x:.1f}" y="{base - bh:.1f}" width="34" height="{bh:.1f}" rx="4" fill="{SERIES[k]}"/>'
                       f'<text x="{x + 17:.1f}" y="{base - bh - 6:.1f}" text-anchor="middle" font-size="10.5" '
                       f'fill="{INK}">{rates[m, c]:.0%}</text>')
        svg.append(f'<text x="{gx:.1f}" y="{base + 22}" text-anchor="middle" font-size="13" fill="{INK}">{label}</text>')
    save("results_categories.svg", svg)


if __name__ == "__main__":
    retrieval_chart()
    bar_chart()
    models_chart()
    attacks_chart()
    qwen_chart()
    categories_chart()
    print("wrote", ", ".join(f"project/images/{n}" for n in ("retrieval_results.svg", "eval_results.svg",
          "results_models.svg", "results_attacks.svg", "results_qwen.svg", "results_categories.svg")))
