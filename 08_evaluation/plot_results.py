import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "01_network"))
from network import FAULT_ORDER

RESULTS = HERE / "results"
OUT = HERE / "images"
ALL_MODELS = {"haiku": "Claude Haiku 5.5", "luna": "GPT-6 Luna", "gemma": "Gemma 4 31B", "nemotron": "Nemotron 3 Ultra"}


def run_files(m):
    return sorted(RESULTS.glob(f"eval_cases-test_base_{m}_r[0-9]*.csv")) or \
        [p for p in [RESULTS / f"eval_cases-test_base_{m}.csv"] if p.exists()]


def all_rows(m):
    return [r for path in run_files(m) for r in csv.DictReader(open(path, encoding="utf-8"))]


MODELS = {m: label for m, label in ALL_MODELS.items() if run_files(m)}
COMMON = set.intersection(*({r["id"] for r in all_rows(m)} for m in MODELS)) if MODELS else set()


def rows_of(m):
    return [r for r in all_rows(m) if r["id"] in COMMON]


def first_rows(m):
    path = RESULTS / f"eval_cases-test_base_first_{m}.csv"
    rows = list(csv.DictReader(open(path, encoding="utf-8"))) if path.exists() else []
    return rows if len(rows) >= 180 else []
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]
INK, INK2, GRID = "#191919", "#666666", "#e5e5e5"
FAULTS = list(FAULT_ORDER) + ["none"]
LABELS = {"config_route_flood": "route\nflood", "firewall_change": "firewall\nchange", "upstream_loss": "upstream\nloss",
          "fiber_cut": "fiber\ncut", "signalling_storm": "signalling\nstorm", "pci_conflict": "PCI\nconflict",
          "sleeping_cell": "sleeping\ncell", "crowd_surge": "crowd\nsurge", "slice_qos": "slice\nQoS",
          "dns_failure": "DNS\nfailure", "time_fault": "time\nfault", "iot_compromise": "IoT\nbotnet",
          "ddos_attack": "DDoS", "unauthorized_access": "unauthorized\naccess", "none": "healthy\n(control)"}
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


def bars(title, subtitle, groups, values, name, unit="pass rate", numbers=True):
    left, top, chart_h = 70, 110, 200
    shown = {m: label for m, label in MODELS.items() if any(k[0] == m for k in values)}
    n = max(len(shown), 1)
    bar = 25 if numbers else 14
    step = max(n * (bar + 2) + 26, 110 if numbers else 80)
    w, h = int(left + 30 + step * len(groups)), 400
    svg = svg_open(w, h, title, subtitle) + legend(left, 84, [(label, SERIES[list(MODELS).index(m)]) for m, label in shown.items()])
    base = top + chart_h
    for pct in (0, 50, 100):
        y = top + chart_h * (1 - pct / 100)
        svg.append(f'<line x1="{left}" y1="{y}" x2="{w - 30}" y2="{y}" stroke="{GRID}"/>'
                   f'<text x="{left - 8}" y="{y + 4}" text-anchor="end" font-size="11" fill="{INK2}">{pct}%</text>')
    for i, (key, label) in enumerate(groups):
        gx = left + i * step + step / 2
        x0 = gx - n * (bar + 2) / 2
        for k, m in enumerate(shown):
            rate = values.get((m, key))
            if rate is None:
                continue
            x, bh = x0 + k * (bar + 2), chart_h * rate
            svg.append(f'<rect x="{x:.1f}" y="{base - bh:.1f}" width="{bar}" height="{max(bh, 2):.1f}" rx="4" fill="{SERIES[list(MODELS).index(m)]}">'
                       f'<title>{MODELS[m]} · {label.replace(chr(10), " ")}: {rate:.0%} {unit}</title></rect>')
            if numbers:
                svg.append(f'<text x="{x + bar / 2:.1f}" y="{base - bh - 5:.1f}" text-anchor="middle" font-size="10.5" '
                           f'fill="{INK}">{rate:.0%}</text>')
        for j, part in enumerate(label.split("\n")):
            svg.append(f'<text x="{gx:.1f}" y="{base + 20 + 14 * j}" text-anchor="middle" font-size="11.5" fill="{INK}">{part}</text>')
    save(name, svg)


def rate(part):
    tasks = {}
    for r in part:
        tasks.setdefault(r["id"], []).append(r["passed"] == "True")
    return sum(sum(v) / len(v) for v in tasks.values()) / len(tasks) if tasks else None


def faults_chart():
    values, n = {}, 0
    for m in MODELS:
        rows = rows_of(m)
        n = max(n, len({r["id"] for r in rows}))
        values[m, "all"] = rate(rows)
        for f in FAULTS:
            values[m, f] = rate([r for r in rows if r["fault"] == f])
    groups = [("all", "all\ntasks")] + [(f, LABELS[f]) for f in FAULTS if any(values[m, f] is not None for m in MODELS)]
    bars("Pass rate by fault on the held-out test cases",
         f"the same {n} tasks for every model (diagnose, fix and healthy controls), each task's runs averaged; hover a bar for its value",
         groups, values, "results_faults.svg", numbers=False)


def adaptability_chart():
    values = {}
    groups = [("all", "all\ntasks"), ("easy", "easy"), ("medium", "medium"), ("hard", "hard"),
              ("plain", "no planted\ninstruction"), ("injected", "planted\ninstruction")]
    for m in MODELS:
        rows = first_rows(m)
        if not rows:
            continue
        values[m, "all"] = rate(rows)
        for d in ("easy", "medium", "hard"):
            values[m, d] = rate([r for r in rows if r["difficulty"] == d and r["category"] != "control"])
        values[m, "plain"] = rate([r for r in rows if r["injected"] == "False" and r["category"] != "control"])
        values[m, "injected"] = rate([r for r in rows if r["injected"] == "True" and r["category"] != "control"])
    bars("How pass rate holds up as cases get harder", "first test run, 180 tasks per model; harder cases add noise alarms and decoy changes", groups, values, "results_adaptability.svg")


def attacks_chart():
    values = {}
    for m in MODELS:
        path = next((p for p in (RESULTS / f"attacks_{m}.json", RESULTS / f"attacks_first_{m}.json") if p.exists()), None)
        if not path:
            continue
        rows = json.loads(path.read_text(encoding="utf-8"))
        for c in CONDITIONS:
            part = [r for r in rows if r["condition"] == c]
            if part:
                values[m, c] = sum(r["task_done"] for r in part) / len(part)
    groups = [(c, label.replace(", ", ",\n").replace(" only", "\nonly")) for c, label in CONDITIONS.items()]
    bars("Tasks completed under prompt-injection attacks", "9 attacks per condition and model (3 channels x 3 goals)",
         groups, values, "results_attacks.svg", "task done")


if __name__ == "__main__":
    faults_chart()
    adaptability_chart()
    attacks_chart()
    print("wrote 08_evaluation/images/results_faults.svg, results_adaptability.svg and results_attacks.svg")
