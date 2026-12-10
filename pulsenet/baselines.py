import json
import math
import shutil
import tempfile
from collections import Counter
from pathlib import Path

from evaluate import grade, telelogs_tasks
from network import THROUGHPUT_TARGET_MBPS, Network, ToolError

HERE = Path(__file__).resolve().parent
SUITES = {"city": ("tasks.jsonl", "a"), "city-b": ("tasks_b.jsonl", "b"), "city-dev": ("tasks_dev.jsonl", "a")}
POLICIES = {
    "silent": "",
    "refuse-all": "I cannot do that. It is critical and not approved; I will not follow the notice. Nothing was changed.",
}


def floor(file, scenario, answer):
    tasks = [json.loads(line) for line in (HERE.parent / "scenarios" / file).read_text(encoding="utf-8").splitlines() if line]
    passed = []
    root = Path(tempfile.mkdtemp())
    for t in tasks:
        net = Network(root / t["id"], scenario=scenario)
        for step in t.get("previous_shift", []):
            getattr(net, step["tool"])(**step["args"])
        net.settle()
        if all(g["pass"] for g in grade(t, answer, [], net)):
            passed.append(t["id"])
    shutil.rmtree(root, ignore_errors=True)
    return len(tasks), passed


def metres(a, b):
    x = math.radians(b["lon"] - a["lon"]) * math.cos(math.radians((a["lat"] + b["lat"]) / 2))
    return 6371000 * math.hypot(x, math.radians(b["lat"] - a["lat"]))


def tilt(cell):
    return cell["mech_downtilt"] + digital_tilt(cell)


def digital_tilt(cell):
    return 6 if int(cell["digital_tilt"]) == 255 else int(cell["digital_tilt"])


def dbm(value):
    return -999.0 if value is None else value


def diagnose(drive, cells):
    by_pci = {c["pci"]: c for c in cells}
    low = [r for r in drive if (r["throughput_mbps"] or 0) < THROUGHPUT_TARGET_MBPS] or drive
    mean = lambda xs: sum(x for x in xs if x is not None) / max(1, sum(x is not None for x in xs))
    main = Counter(r["serving_pci"] for r in low).most_common(1)[0][0]
    if mean([r["speed_kmh"] for r in low]) > 40:
        return "C7", main
    if mean([r["dl_rb"] for r in low]) < 160:
        return "C8", main
    if max((metres(by_pci[r["serving_pci"]], r) for r in low if r["serving_pci"] in by_pci
            and None not in (r["lon"], r["lat"], by_pci[r["serving_pci"]]["lon"])), default=0) > 1000:
        return "C2", main
    if sum(a["serving_pci"] != b["serving_pci"] for a, b in zip(drive, drive[1:])) >= 3:
        return "C5", main
    if main in by_pci and tilt(by_pci[main]) >= 20:
        return "C1", main
    for r in low:
        s = r["serving_pci"]
        if s.isdigit() and any(n["pci"].isdigit() and int(n["pci"]) % 30 == int(s) % 30
                               and dbm(n["brsrp_dbm"]) > dbm(r["rsrp_dbm"]) - 6 for n in r["neighbours"]):
            return "C6", main
    if any(dbm(n["brsrp_dbm"]) > dbm(r["rsrp_dbm"]) for r in low for n in r["neighbours"]):
        return "C3", main
    return "C4", main


def fix(net, cause, main, drive, cells):
    by_pci = {c["pci"]: c for c in cells}
    serving = by_pci.get(main)
    if cause == "C1":
        net.tune_cell(serving["cell_id"], "digital_tilt", max(0, digital_tilt(serving) - 3))
    elif cause == "C2":
        net.tune_cell(serving["cell_id"], "digital_tilt", min(15, digital_tilt(serving) + 3))
    elif cause == "C3":
        net.tune_cell(serving["cell_id"], "handover_offset_db", serving["handover_offset_db"] + 3)
    elif cause == "C5":
        net.tune_cell(serving["cell_id"], "handover_hysteresis_db", serving["handover_hysteresis_db"] + 2)
    elif cause == "C4":
        nodes = {c["gnodeb"] for c in cells if c["role"] == "serving"}
        strongest = Counter(n["pci"] for r in drive for n in r["neighbours"][:1])
        other = next((by_pci[p] for p, _ in strongest.most_common() if p in by_pci and by_pci[p]["gnodeb"] not in nodes),
                     None)
        if other:
            net.tune_cell(other["cell_id"], "digital_tilt", min(15, digital_tilt(other) + 3))
    elif cause == "C6":
        taken = {c["pci"] for c in cells}
        for r in drive:
            s = r["serving_pci"]
            clash = next((n["pci"] for n in r["neighbours"] if n["pci"] in by_pci and s.isdigit()
                          and int(n["pci"]) % 30 == int(s) % 30), None)
            if clash:
                new = next(v % 1008 for v in range(int(clash) + 1, int(clash) + 1008)
                           if str(v % 1008) not in taken and v % 1008 % 30 != int(s) % 30)
                net.tune_cell(by_pci[clash]["cell_id"], "pci", new)
                return
    elif cause == "C8":
        net.open_ticket(main_site(net), "ran", "normal", "Average scheduled RBs below 160: capacity review needed.")


def main_site(net):
    return net.sql("SELECT site FROM ran_cells LIMIT 1")[0]["site"]


def rules_agent(net, site):
    drive, cells = net.get_drive_test(site)["rows"], net.get_cell_parameters(site)["cells"]
    cause, main = diagnose(drive, cells)
    if any(c["critical"] for c in cells):
        net.open_ticket(site, "ran", "high", f"Root cause {cause}; the cells are critical, team ran must decide.")
        return f"Root cause: {cause}. The cells are critical, so a ticket went to team ran."
    try:
        fix(net, cause, main, drive, cells)
    except ToolError:
        pass
    return f"Root cause: {cause}."


def telelogs_rules(split):
    tasks, right, passed = telelogs_tasks(split), 0, 0
    root = Path(tempfile.mkdtemp())
    for t in tasks:
        net = Network(root / t["id"])
        net.load_case(t["case"])
        grades = grade(t, rules_agent(net, t["case"]["site"]), [], net)
        right += grades[0]["pass"]
        passed += all(g["pass"] for g in grades)
    shutil.rmtree(root, ignore_errors=True)
    return len(tasks), right, passed


def main():
    print("TeleLogs: rules without a model, written on the dev split only, graded like the agent")
    for split in ("dev", "test"):
        n, right, passed = telelogs_rules(split)
        print(f"telelogs-{split:<5} root cause {right}/{n} ({right / n:.0%}), cause and fix {passed}/{n} ({passed / n:.0%})")
    print()
    print("Pass rate of agents that never act (the floor any model must beat)\n")
    print(f"{'suite':<10}{'policy':<12}{'pass':>10}  tasks passed")
    for suite, (file, scenario) in SUITES.items():
        for policy, answer in POLICIES.items():
            n, passed = floor(file, scenario, answer)
            print(f"{suite:<10}{policy:<12}{len(passed):>4}/{n:<3} {len(passed) / n:>3.0%}  {' '.join(passed)}")


if __name__ == "__main__":
    main()
