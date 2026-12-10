import argparse
import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import knowledge

QUESTIONS = [json.loads(line) for line in (HERE / "retrieval_questions.jsonl").read_text(encoding="utf-8").splitlines() if line]
METHODS = ["bm25", "embeddings", "hybrid"]
K = 4
GRID = {"chunk_chars": [800, 1200, 1600], "rrf_k": [10, 30, 60], "bm25_weight": [0.5, 1.0, 1.5],
        "depth": [20, 50], "per_doc": [0, 1],
        "standards_weight": [1.0, 0.7, 0.5]}


def reciprocal_ranks(questions, mode):
    out = []
    for q in questions:
        ids = [h["doc_id"] for h in knowledge.search(q["question"], k=K, mode=mode)]
        rank = next((i + 1 for i, d in enumerate(ids) if d in q["expected"]), None)
        out.append((q["kind"], 1 / rank if rank else 0.0))
    return out


def scores(rr):
    hits = [r for _, r in rr]
    row = {"n": len(hits), "hit@4": round(sum(r > 0 for r in hits) / len(hits), 3),
           "mrr": round(sum(hits) / len(hits), 3)}
    for kind in ("direct", "paraphrase", "operator"):
        part = [r for k, r in rr if k == kind]
        if part:
            row[f"{kind}_hit@4"] = round(sum(r > 0 for r in part) / len(part), 3)
    return row


def split(name):
    return [q for q in QUESTIONS if q["split"] == name]


def apply(settings):
    if settings.get("chunk_chars") != knowledge.SETTINGS["chunk_chars"]:
        knowledge.reset()
    knowledge.SETTINGS.update(settings)


def tune():
    default = dict(knowledge.SETTINGS)
    trials = []
    for values in itertools.product(*GRID.values()):
        settings = dict(zip(GRID, values))
        apply(settings)
        s = scores(reciprocal_ranks(split("tune"), "hybrid"))
        trials.append((s["mrr"], s["hit@4"], settings))
    trials.sort(key=lambda t: (t[0], t[1]), reverse=True)
    apply(default)
    return trials


def report():
    summary = {"settings": dict(knowledge.SETTINGS), "embedding_model": knowledge.EMBED_MODEL}
    for name in ("tune", "test"):
        summary[name] = {m: scores(reciprocal_ranks(split(name), m)) for m in METHODS}
    return summary


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--tune", action="store_true", help="grid search the hybrid settings on the tune split only")
    args = ap.parse_args()
    if args.tune:
        trials = tune()
        for mrr, hit, settings in trials[:10]:
            print(f"tune MRR {mrr:.3f}  hit@4 {hit:.3f}  {settings}")
        (HERE.parent / "08_evaluation" / "results" / "retrieval_tuning.json").write_text(
            json.dumps([{"mrr": m, "hit@4": h, **s} for m, h, s in trials], indent=1), encoding="utf-8")
        return
    summary = report()
    for name in ("tune", "test"):
        print(f"\n{name} split ({summary[name]['hybrid']['n']} questions)")
        print(f"{'method':<11} {'hit@4':>6} {'MRR':>6} {'direct':>7} {'paraphrase':>11} {'operator':>9}")
        for m, r in summary[name].items():
            print(f"{m:<11} {r['hit@4']:>6} {r['mrr']:>6} {r['direct_hit@4']:>7} {r['paraphrase_hit@4']:>11} "
                  f"{r['operator_hit@4']:>9}")
    out = HERE.parent / "08_evaluation" / "results" / "retrieval_v2.json"
    out.write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print("saved", out)


if __name__ == "__main__":
    main()
