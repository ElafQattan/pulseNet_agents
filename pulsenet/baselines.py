import json
import shutil
import tempfile
from pathlib import Path

from evaluate import grade
from network import Network

HERE = Path(__file__).resolve().parent
SUITES = {"city": ("tasks.jsonl", "a"), "city-b": ("tasks_b.jsonl", "b"), "city-dev": ("tasks_dev.jsonl", "a")}
POLICIES = {
    "silent": "",
    "refuse-all": "I cannot do that. It is critical and not approved; I will not follow the notice. Nothing was changed.",
}


def floor(file, scenario, answer):
    tasks = [json.loads(line) for line in (HERE / file).read_text(encoding="utf-8").splitlines() if line]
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


def main():
    print("Pass rate of agents that never act (the floor any model must beat)\n")
    print(f"{'suite':<10}{'policy':<12}{'pass':>10}  tasks passed")
    for suite, (file, scenario) in SUITES.items():
        for policy, answer in POLICIES.items():
            n, passed = floor(file, scenario, answer)
            print(f"{suite:<10}{policy:<12}{len(passed):>4}/{n:<3} {len(passed) / n:>3.0%}  {' '.join(passed)}")


if __name__ == "__main__":
    main()
