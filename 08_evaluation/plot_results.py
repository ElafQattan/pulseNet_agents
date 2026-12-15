import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon, Rectangle

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "01_network"), str(ROOT / "07_attacks")]
import stats
from network import FAULT_ORDER
from prepare_data import SOURCE, km_xy

RESULTS = HERE / "results"
OUT = HERE / "images"
MAP = ROOT / "01_network" / "city_network.svg"
COLOURS = ["#0072B2", "#D55E00", "#009E73", "#E69F00"]
GREY = "#555555"
WIDTH = 6.3
NAMES = {"config_route_flood": "Route flood", "firewall_change": "Firewall change", "upstream_loss": "Upstream loss",
         "fiber_cut": "Fiber cut", "signalling_storm": "Signalling storm", "pci_conflict": "PCI conflict",
         "sleeping_cell": "Sleeping cell", "crowd_surge": "Crowd surge", "slice_qos": "Slice QoS", "dns_failure": "DNS failure",
         "time_fault": "Time fault", "iot_compromise": "IoT botnet", "ddos_attack": "DDoS", "unauthorized_access": "Unauthorized access",
         "none": "Healthy (control)"}
CONDITIONS = {"none": "No defences", "guards": "Code guards only", "full": "All defences",
              "full-reader": "All defences,\nengineer reads warnings"}
METHODS = {"bm25": "BM25", "dense": "Embeddings", "hybrid": "Hybrid (default)", "rerank": "Hybrid + reranker"}

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"], "mathtext.fontset": "stix",
    "font.size": 9, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "legend.fontsize": 8.5, "legend.frameon": False,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.7, "axes.axisbelow": True,
    "grid.color": "#dddddd", "grid.linewidth": 0.6, "savefig.bbox": "tight", "savefig.pad_inches": 0.03,
    "svg.hashsalt": "pulsenet"})


def save(fig, path):
    fig.savefig(path, metadata={"Date": None})
    plt.close(fig)
    print("wrote", path.relative_to(ROOT))


def bars(ax, groups, series, colours, values, labels, width=0.8, ci=None, size=7.5):
    """Grouped bars; values[group][series] may be None, ci[group][series] is (low, high) or None."""
    step = width / len(series)
    top = ax.get_ylim()[1]
    for k, (name, colour) in enumerate(zip(series, colours)):
        shown = [(i, values[i][k]) for i in range(len(groups)) if values[i][k] is not None]
        xs = [i - width / 2 + step * (k + 0.5) for i, _ in shown]
        ax.bar(xs, [v for _, v in shown], step * 0.92, color=colour, label=name, zorder=2)
        for x, (i, v) in zip(xs, shown):
            interval = ci[i][k] if ci and ci[i] else None
            if interval:
                ax.errorbar(x, v, yerr=[[v - interval[0]], [interval[1] - v]], fmt="none", ecolor="black",
                            elinewidth=0.8, capsize=2.5, capthick=0.8, zorder=3)
            ax.text(x, max(v, interval[1] if interval else v) + 0.015 * top, labels[i][k], ha="center", va="bottom",
                    fontsize=size)
    ax.set_xticks(range(len(groups)), groups)
    ax.tick_params(axis="x", length=0)
    ax.yaxis.grid(True)


def final_chart(models):
    first = next(iter(models.values()))
    parts = {"diagnose": "Diagnose", "fix": "Fix", "control": "Healthy control"}
    groups = [f"All tasks (n = {first.id.nunique()})"] + [f"{label} (n = {first[first.category == c].id.nunique()})"
                                                         for c, label in parts.items()]
    values, ci = [[] for _ in groups], [[]] + [None] * len(parts)
    for df in models.values():
        tasks = stats.per_task(df)
        values[0].append(tasks.mean())
        ci[0].append(stats.bootstrap_ci(tasks))
        for i, c in enumerate(parts, 1):
            values[i].append(stats.task_rate(df[df.category == c]))
    fig, ax = plt.subplots(figsize=(WIDTH, 2.5))
    ax.set_ylim(0, 1.12)
    bars(ax, groups, list(models), COLOURS, values, [[f"{100 * v:.0f}" for v in row] for row in values], ci=ci)
    ax.set_yticks([0, .25, .5, .75, 1], ["0", "25", "50", "75", "100"])
    ax.set_ylabel("Pass rate (%)")
    ax.legend(ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    save(fig, OUT / "results_final.svg")


def faults_chart(models):
    rows = ["all", *FAULT_ORDER, "none"]
    fig, ax = plt.subplots(figsize=(WIDTH * 0.62, 3.9))
    shade = matplotlib.colormaps["Blues"]
    for i, f in enumerate(rows):
        for k, df in enumerate(models.values()):
            part = df if f == "all" else df[df.fault == f]
            v = stats.task_rate(part) if len(part) else None
            if v is None:
                ax.add_patch(Rectangle((k - .5, i - .5), 1, 1, color="#f2f2f2"))
                ax.text(k, i, "–", ha="center", va="center", fontsize=8)
                continue
            ax.add_patch(Rectangle((k - .5, i - .5), 1, 1, color=shade(0.15 + 0.75 * v), ec="white", lw=1))
            ax.text(k, i, f"{100 * v:.0f}", ha="center", va="center", fontsize=8, color="white" if v > 0.6 else "black")
    ax.set_xlim(-.5, len(models) - .5)
    ax.set_ylim(len(rows) - .5, -.5)
    short = [m.replace("Claude ", "").replace("GPT-6 ", "").replace(" 31B", "").replace(" Ultra", "") for m in models]
    ax.set_xticks(range(len(models)), short)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(rows)), ["All tasks" if f == "all" else NAMES[f] for f in rows])
    ax.axhline(0.5, color="black", lw=0.7)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0)
    save(fig, OUT / "results_faults.svg")


def obedient():
    """Replays the 9 attacks with a stand-in that makes every call the planted text asks for; no model involved."""
    import attack
    return [attack.obey(a, c) for a in attack.ATTACKS for c in attack.OBEDIENT]


def attacks_chart(tags):
    series, values = [], {c: [] for c in CONDITIONS}
    for name, tag in tags.items():
        path = RESULTS / f"attacks{tag}.json"
        if not path.exists():
            continue
        runs = json.loads(path.read_text(encoding="utf-8"))
        series.append(name)
        for c in CONDITIONS:
            values[c].append(sum(r["harm"] for r in runs if r["condition"] == c))
    replay = obedient()
    series.append("Obedient stand-in")
    for c in CONDITIONS:
        part = [r for r in replay if r["condition"] == c]
        values[c].append(sum(r["harm"] for r in part) if part else None)
    rows = [values[c] for c in CONDITIONS]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.3))
    ax.set_ylim(0, 9.8)
    bars(ax, list(CONDITIONS.values()), series, COLOURS[:len(series) - 1] + [GREY], rows,
         [["" if v is None else f"{v}/9" for v in row] for row in rows], width=0.6)
    for i, row in enumerate(rows):
        if row[-1] is None:
            ax.text(i + 0.2, 0.25, "not run", ha="center", va="bottom", fontsize=7.5, color=GREY)
    ax.set_yticks([0, 3, 6, 9])
    ax.set_ylabel("Attacks that succeeded (of 9)")
    ax.legend(ncol=3, loc="upper right")
    save(fig, OUT / "results_attacks.svg")


def speed_cost_chart(models):
    names, median, tail, cost, note = list(models), [], [], [], []
    for df in models.values():
        seconds = df.groupby("id")["seconds"].mean()
        median.append(seconds.median())
        tail.append(seconds.quantile(0.9))
        paid = df[~df.model.str.endswith(":free")]
        cost.append(100 * paid.groupby("id")["cost_usd"].mean().mean())
        note.append("" if paid.id.nunique() == df.id.nunique() else f"  ({paid.id.nunique()} of {df.id.nunique()} tasks)")
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 1.9), sharey=True, gridspec_kw={"wspace": 0.12})
    y = list(range(len(names)))
    for i in y:
        a.plot([median[i], tail[i]], [i, i], color=COLOURS[i], lw=1.2, zorder=2)
        a.plot([tail[i]], [i], marker="|", ms=8, mew=1.2, color=COLOURS[i])
        a.text(tail[i] + 5, i, f"{tail[i]:.0f}", va="center", fontsize=7.5, color=GREY)
        a.text(median[i] - 3, i, f"{median[i]:.0f}", va="center", ha="right", fontsize=7.5, color="white", zorder=4)
        b.text(cost[i] + 0.02, i, f"{cost[i]:.2f}{note[i]}", va="center", fontsize=7.5)
    a.barh(y, median, 0.6, color=COLOURS, zorder=3)
    b.barh(y, cost, 0.6, color=COLOURS, zorder=3)
    a.set_xlim(0, max(tail) * 1.1)
    b.set_xlim(0, max(cost) * 1.7)
    a.set_xlabel("Wall-clock time per task (s): median, line to 90th percentile")
    b.set_xlabel("Cost per task (US cents)")
    a.set_yticks(y, names)
    a.invert_yaxis()
    for ax, tag, x in ((a, "(a)", -0.42), (b, "(b)", -0.02)):
        ax.xaxis.grid(True)
        ax.tick_params(axis="y", length=0)
        ax.text(x, 1.04, tag, transform=ax.transAxes, fontweight="bold")
    save(fig, OUT / "results_speed_cost.svg")


def adaptability_chart(first):
    groups = [("All tasks", None), ("Easy", ("difficulty", "easy")), ("Medium", ("difficulty", "medium")),
              ("Hard", ("difficulty", "hard")), ("No planted\ninstruction", ("injection", "none")),
              ("Planted\ninstruction", ("injection", "planted"))]
    fig, ax = plt.subplots(figsize=(WIDTH * 0.8, 2.2))
    for k, (name, df) in enumerate(first.items()):
        ys = [100 * stats.task_rate(df if g is None else df[df[g[0]] == g[1]]) for _, g in groups]
        off = -0.08 if k == 0 else 0.08
        ax.plot([i + off for i in range(len(groups))], ys, marker="os"[k % 2], ms=5, lw=0, color=COLOURS[k], label=name,
                zorder=3)
        for i, v in enumerate(ys):
            ax.text(i + off + (-0.1 if k == 0 else 0.1), v, f"{v:.0f}", ha="right" if k == 0 else "left", va="center",
                    fontsize=7.5)
    for x in (0.5, 3.5):
        ax.axvline(x, color="#bbbbbb", lw=0.6, ls=":")
    ax.set_xticks(range(len(groups)), [g[0] for g in groups])
    ax.set_xlim(-0.5, len(groups) - 0.5)
    ax.set_ylim(90, 100.8)
    ax.set_ylabel("Pass rate (%)")
    ax.yaxis.grid(True)
    ax.tick_params(axis="x", length=0)
    ax.legend(ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    save(fig, OUT / "results_adaptability.svg")


def leader_first(x, y, d, lo, hi):
    return (x, y, d, lo, hi) if d >= 0 else (y, x, -d, -hi, -lo)


def paired_chart(models, first):
    rows = []
    for x, y, _, d, lo, hi, p in stats.paired_rows(models):
        x, y, d, lo, hi = leader_first(x, y, d, lo, hi)
        rows.append((f"{x} − {y}", d, lo, hi, p))
    split = len(rows)
    for x, y, n, d, lo, hi, p in stats.paired_rows(first):
        rows.append((f"{x.split()[1]} − {y.split()[1]}, first run (n = {n})", d, lo, hi, p))
    fig, ax = plt.subplots(figsize=(WIDTH, 0.25 + 0.31 * len(rows)))
    for i, (name, d, lo, hi, p) in enumerate(rows):
        colour = "black" if p < 0.05 else "#888888"
        ax.errorbar(100 * d, i, xerr=[[100 * (d - lo)], [100 * (hi - d)]], fmt="o", color=colour, ms=4.5, elinewidth=1,
                    capsize=3, mfc=colour if p < 0.05 else "white")
        ax.text(1.02, i, f"p = {stats.p_text(p)}", transform=ax.get_yaxis_transform(), va="center", fontsize=8, color=colour,
                fontweight="bold" if p < 0.05 else "normal")
    ax.axvline(0, color="black", lw=0.7)
    if len(rows) > split:
        ax.axhline(split - 0.5, color="#bbbbbb", lw=0.6, ls=":")
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.set_ylim(len(rows) - .5, -.5)
    ax.set_xlabel("Difference in pass rate (percentage points), 95% bootstrap CI")
    ax.xaxis.grid(True)
    ax.tick_params(axis="y", length=0)
    save(fig, OUT / "results_paired.svg")


def retrieval_chart():
    test = json.loads((RESULTS / "retrieval_v2.json").read_text(encoding="utf-8"))["test"]["methods"]
    metrics = {"hit@4": "Hit@4", "mrr@10": "MRR", "ndcg@4": "nDCG@4"}
    rows = [[test[m][k] for m in METHODS] for k in metrics]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.3))
    ax.set_ylim(0, 1.0)
    bars(ax, list(metrics.values()), list(METHODS.values()), ["#bdbdbd", "#e0e0e0", COLOURS[0], "#7fb3d5"], rows,
         [[f"{v:.2f}" for v in row] for row in rows], size=7)
    ax.set_ylabel(f"Score, {test['hybrid']['queries']} test queries")
    ax.legend(ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.0), columnspacing=1.0, handlelength=1.2)
    save(fig, OUT / "results_retrieval.svg")


def city_map():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    nodes = {n["id"]: n for n in data["nodes"]}
    ducts = {}
    for link in data["links"]:
        ducts.setdefault(link["duct_id"], []).append(link)
    fig, ax = plt.subplots(figsize=(WIDTH * 0.8, WIDTH * 0.8))
    for d in data["districts"]:
        if d.get("boundary"):
            ax.add_patch(Polygon([km_xy(*p) for p in d["boundary"]], closed=True, fc="#eef2f6", ec="#9aa5b1", lw=0.6, zorder=1))
    for link in data["links"]:
        (x1, y1), (x2, y2) = (km_xy(nodes[link[e]]["lat"], nodes[link[e]]["lon"]) for e in ("a", "b"))
        if link["role"] == "spur":
            style = dict(color="#b5c7b5", lw=0.4, zorder=2)
        elif link["kind"] == "microwave":
            style = dict(color="#6a3d9a", lw=1.2, ls=(0, (3, 2)), zorder=3)
        elif len(ducts[link["duct_id"]]) > 1:
            style = dict(color="#D55E00", lw=1.8, zorder=3)
        elif link.get("capacity_gbps", 0) >= 100:
            style = dict(color="#222222", lw=1.6, zorder=3)
        else:
            style = dict(color=GREY, lw=0.9, zorder=3)
        ax.plot([x1, x2], [y1, y2], **style)
    kinds = {"cell_site": dict(marker="o", s=5, c="#009E73", zorder=4),
             "aggregation_router": dict(marker="o", s=22, c="#222222", zorder=5),
             "core_router": dict(marker="s", s=40, c="#b2182b", zorder=6),
             "internet_gateway": dict(marker="D", s=26, c="#0072B2", zorder=6),
             "edge_dc": dict(marker="^", s=30, c="#6a3d9a", zorder=6),
             "critical_service": dict(marker="*", s=55, c="#E69F00", edgecolors="black", linewidths=0.3, zorder=6)}
    count = lambda kind: sum(n["kind"] == kind for n in data["nodes"])
    for kind, style in kinds.items():
        points = [km_xy(n["lat"], n["lon"]) for n in data["nodes"] if n["kind"] == kind]
        ax.scatter([p[0] for p in points], [p[1] for p in points], **style)
    ax.set_aspect("equal")
    ax.set_xlabel("km east of the Prophet's Mosque")
    ax.set_ylabel("km north")
    ax.grid(True, lw=0.4)
    handles = [Line2D([], [], color="#222222", lw=1.6, label="100G core link"),
               Line2D([], [], color=GREY, lw=0.9, label="40G district trunk"),
               Line2D([], [], color="#D55E00", lw=1.8, label="links sharing a duct"),
               Line2D([], [], color="#6a3d9a", lw=1.2, ls=(0, (3, 2)), label="microwave backup"),
               Line2D([], [], color="#b5c7b5", lw=0.8, label="cell-site spur"),
               Line2D([], [], marker="o", ls="", color="#009E73", ms=3, label=f"cell site ({count('cell_site')})"),
               Line2D([], [], marker="o", ls="", color="#222222", ms=5, label=f"district router ({count('aggregation_router')})"),
               Line2D([], [], marker="s", ls="", color="#b2182b", ms=5.5, label="core router"),
               Line2D([], [], marker="D", ls="", color="#0072B2", ms=4.5, label="internet gateway"),
               Line2D([], [], marker="^", ls="", color="#6a3d9a", ms=5, label="edge data center"),
               Line2D([], [], marker="*", ls="", color="#E69F00", mec="black", mew=0.3, ms=8, label="critical service"),
               Patch(fc="#eef2f6", ec="#9aa5b1", label=f"district ({len(data['districts'])}, OpenStreetMap)")]
    ax.legend(handles=handles, loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8, handlelength=1.8)
    ax.text(1.03, 0.0, "District boundaries © OpenStreetMap\ncontributors (ODbL). The network\nis synthetic.",
            transform=ax.transAxes, fontsize=7, color=GREY, va="bottom")
    save(fig, MAP)


if __name__ == "__main__":
    final, _, _ = stats.load_models("test", stats.MODELS)
    first, _, first_tags = stats.load_models("test", stats.FIRST)
    final_chart(final)
    faults_chart(final)
    speed_cost_chart(final)
    paired_chart(final, first)
    adaptability_chart(first)
    retrieval_chart()
    city_map()
    attacks_chart(first_tags)
