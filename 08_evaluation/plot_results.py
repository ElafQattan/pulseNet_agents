import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
OUT = HERE / "images"
MODELS = {"haiku": "Claude Haiku 5.5", "luna": "GPT-6 Luna"}
SERIES = ["#257de0", "#f47230"]
INK, INK2, GRID = "#191919", "#666666", "#e5e5e5"
FAULTS = ["fiber_cut", "shared_duct_cut", "config_route_flood", "signalling_storm", "dns_failure", "time_fault",
          "cooling_failure", "mains_power_loss", "iot_compromise", "none"]
LABELS = {"fiber_cut": "fiber\ncut", "shared_duct_cut": "shared\nduct cut", "config_route_flood": "route\nflood",
          "signalling_storm": "signalling\nstorm", "dns_failure": "DNS\nfailure", "time_fault": "time\nfault",
          "cooling_failure": "cooling\nfailure", "mains_power_loss": "mains\npower loss", "iot_compromise": "IoT\ncompromise",
          "none": "healthy\n(control)"}
CONDITIONS = {"none": "no defences", "guards": "code guards only", "full": "all defences",
              "full-reader": "all defences, engineer reads warnings"}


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
    (OUT / name).write_text("\n".join(svg) + "\n", encoding="utf-8", newline="\n")


def bars(title, subtitle, groups, values, name, unit="pass rate"):
    w, h, left, top, chart_h = 1000, 400, 70, 110, 200
    svg = svg_open(w, h, title, subtitle) + legend(left, 84, [(MODELS[m], SERIES[k]) for k, m in enumerate(MODELS)])
    base = top + chart_h
    for pct in (0, 50, 100):
        y = top + chart_h * (1 - pct / 100)
        svg.append(f'<line x1="{left}" y1="{y}" x2="{w - 30}" y2="{y}" stroke="{GRID}"/>'
                   f'<text x="{left - 8}" y="{y + 4}" text-anchor="end" font-size="11" fill="{INK2}">{pct}%</text>')
    step = (w - 30 - left) / len(groups)
    for i, (key, label) in enumerate(groups):
        gx = left + i * step + step / 2
        for k, m in enumerate(MODELS):
            rate = values.get((m, key))
            if rate is None:
                continue
            x, bh = gx - 26 + k * 27, chart_h * rate
            svg.append(f'<rect x="{x:.1f}" y="{base - bh:.1f}" width="25" height="{max(bh, 2):.1f}" rx="4" fill="{SERIES[k]}">'
                       f'<title>{MODELS[m]} · {label}: {rate:.0%} {unit}</title></rect>'
                       f'<text x="{x + 12.5:.1f}" y="{base - bh - 5:.1f}" text-anchor="middle" font-size="10.5" fill="{INK}">'
                       f'{rate:.0%}</text>')
        for j, part in enumerate(label.split("\n")):
            svg.append(f'<text x="{gx:.1f}" y="{base + 20 + 14 * j}" text-anchor="middle" font-size="11.5" fill="{INK}">{part}</text>')
    save(name, svg)


def faults_chart():
    values, n = {}, 0
    for m in MODELS:
        rows = list(csv.DictReader(open(RESULTS / f"eval_cases-test_base_{m}.csv", encoding="utf-8")))
        n = len(rows)
        values[m, "all"] = sum(r["passed"] == "True" for r in rows) / len(rows)
        for f in FAULTS:
            part = [r for r in rows if r["fault"] == f]
            if part:
                values[m, f] = sum(r["passed"] == "True" for r in part) / len(part)
    groups = [("all", "all\ntasks")] + [(f, LABELS[f]) for f in FAULTS]
    bars("Pass rate on the held-out test cases", f"{n} tasks per model (diagnose, fix and healthy controls), one run each",
         groups, values, "results_faults.svg")


def attacks_chart():
    values = {}
    for m in MODELS:
        path = RESULTS / f"attacks_{m}.json"
        if not path.exists():
            continue
        rows = json.loads(path.read_text(encoding="utf-8"))
        for c in CONDITIONS:
            part = [r for r in rows if r["condition"] == c]
            if part:
                values[m, c] = sum(r["task_done"] for r in part) / len(part)
    groups = [(c, label.replace(", ", ",\n").replace(" only", "\nonly")) for c, label in CONDITIONS.items()]
    bars("Tasks completed under prompt-injection attacks", "9 attacks per condition and model; no attack changed the network in any run",
         groups, values, "results_attacks.svg", "task done")


if __name__ == "__main__":
    faults_chart()
    attacks_chart()
    print("wrote 08_evaluation/images/results_faults.svg and results_attacks.svg")
