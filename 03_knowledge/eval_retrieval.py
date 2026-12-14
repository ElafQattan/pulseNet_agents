import argparse
import csv
import hashlib
import json
import math
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "01_network")]

import knowledge
import network

SPLITS = {"dev": range(0, 200), "test": range(3000, 3300)}
K, DEPTH = 4, 10
OUT = ROOT / "08_evaluation" / "results" / "retrieval_v2.json"
DEVICES = {n["id"] for n in network.DATA["nodes"]}


def plain(text):
    return re.sub(r"</?device_text>", "", str(text))


def path_line(trace):
    hops = ", ".join(" ".join(str(x) for x in (h["asset_id"], h["status"], h.get("utilisation_pct") and
                                               f"{h['utilisation_pct']}%", h.get("duct_id")) if x)
                     for h in trace["hops"])
    return (f"path from {trace['from']}: {hops}; reaches internet: {trace['reaches_internet']}; second path without "
            f"shared duct: {trace['district_has_second_path_without_shared_duct']}")


def case_query(seed):
    with tempfile.TemporaryDirectory() as folder:
        n = network.Network(Path(folder), seed=seed)
        truth = json.loads(n.sql("SELECT value FROM meta WHERE key = 'truth'")[0]["value"])
        alarms = n.alarms()
        lines = list(dict.fromkeys(f"{a['event_type']} {a['probable_cause']}: {a['text']}" for a in alarms))[:6]
        lines += [f"change {c['ts']} {c['asset_id']} {c['who']}: {c['change']}"
                  for c in n.get_change_log(hours=2) if "change" in c]
        start = next((a["asset_id"] for a in alarms if a["asset_id"] in DEVICES), None)
        if start:
            lines.append(path_line(n.trace_path(start)))
        lines += [f"log {r['ts']} {r['asset_id']} {r['level']} {plain(r['message'])}"
                  for r in n.search_logs(limit=15) if "message" in r]
    return {"seed": seed, "fault": truth["fault_type"], "query": "\n".join(lines) if alarms else ""}


def queries(split):
    key = hashlib.sha1(network.prepare_data.SOURCE.read_bytes() + Path(__file__).read_bytes()
                       + split.encode()).hexdigest()[:12]
    path = knowledge.CACHE / f"retrieval-queries-{split}-{key}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    out = [q for q in map(case_query, SPLITS[split]) if q["query"]]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def template(query):
    return re.sub(r"\d[\d,.]*", "N", re.sub(r"\b[A-Z][A-Z0-9]*(-[A-Z0-9]+)+\b", "X", query))


def distinct(split):
    seen = {}
    for q in queries(split):
        seen.setdefault((q["fault"], template(q["query"])), {**q, "cases": 0})["cases"] += 1
    return list(seen.values())


def agent_queries():
    results = ROOT / "08_evaluation" / "results"
    seen = {}
    for path in sorted(results.glob("traces_cases-test_base_*_r*.jsonl")):
        with (results / path.name.replace("traces_", "eval_").replace(".jsonl", ".csv")).open(encoding="utf-8") as f:
            fault = {r["id"]: r["fault"] for r in csv.DictReader(f)}
        with path.open(encoding="utf-8") as f:
            for row in map(json.loads, f):
                if fault.get(row["id"], "none") == "none":
                    continue
                for call in row["trace"]:
                    if call["tool"] == "search_knowledge" and call["args"].get("query"):
                        q = call["args"]["query"]
                        seen.setdefault((fault[row["id"]], q), {"seed": row["id"], "fault": fault[row["id"]], "query": q,
                                                                 "cases": 0})["cases"] += 1
    return list(seen.values())


def relevant():
    docs = {}
    for c in knowledge.index()["chunks"]:
        for fault in c["faults"]:
            docs.setdefault(fault, set()).add(c["doc_id"])
    return docs


def measure(ranked, wanted):
    first = next((i + 1 for i, d in enumerate(ranked) if d in wanted), None)
    gains = sum(1 / math.log2(i + 2) for i, d in enumerate(ranked[:K]) if d in wanted)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(K, len(wanted))))
    return {"hit@4": float(bool(first and first <= K)), "mrr@10": 1 / first if first else 0.0,
            "ndcg@4": gains / ideal, "recall@4": len(set(ranked[:K]) & wanted) / len(wanted)}


def evaluate(split, modes=knowledge.MODES):
    docs, rows = relevant(), []
    for q in agent_queries() if split == "agent" else distinct(split):
        for mode in modes:
            ranked = [h["doc_id"] for h in knowledge.search(q["query"], k=DEPTH, mode=mode)]
            rows.append({"seed": q["seed"], "cases": q["cases"], "fault": q["fault"], "mode": mode, **measure(ranked, docs[q["fault"]])})
    return rows


def summary(rows):
    out = {}
    for mode in dict.fromkeys(r["mode"] for r in rows):
        part = [r for r in rows if r["mode"] == mode]
        out[mode] = {"queries": len(part), "cases": sum(r["cases"] for r in part), **{m: round(sum(r[m] for r in part) / len(part), 3)
                                       for m in ("hit@4", "mrr@10", "ndcg@4", "recall@4")}}
        out[mode]["hit@4_by_fault"] = {f: round(sum(r["hit@4"] for r in part if r["fault"] == f) /
                                                sum(1 for r in part if r["fault"] == f), 3)
                                       for f in sorted({r["fault"] for r in part})}
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=[*SPLITS, "agent"], default="dev",
                    help="agent: the queries the agents wrote in the final test run")
    args = ap.parse_args()
    seeds = "final test run traces" if args.split == "agent" else [SPLITS[args.split].start, SPLITS[args.split].stop - 1]
    result = {"split": args.split, "seeds": seeds,
              "settings": dict(knowledge.SETTINGS), "embedding_model": knowledge.EMBED_MODEL,
              "rerank_model": knowledge.RERANK_MODEL, "methods": summary(evaluate(args.split))}
    first = result["methods"]["bm25"]
    print(f"{args.split} split, {first['cases']} cases, {first['queries']} distinct queries")
    print(f"{'method':<8} {'hit@4':>6} {'MRR@10':>7} {'nDCG@4':>7} {'recall@4':>9}")
    for mode, r in result["methods"].items():
        print(f"{mode:<8} {r['hit@4']:>6} {r['mrr@10']:>7} {r['ndcg@4']:>7} {r['recall@4']:>9}")
    for mode, r in result["methods"].items():
        print(mode, r["hit@4_by_fault"])
    saved = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    saved = saved if set(saved) <= {*SPLITS, "agent"} else {}
    saved[args.split] = result
    OUT.write_text(json.dumps(saved, indent=1), encoding="utf-8", newline="\n")
    print("saved", OUT)


if __name__ == "__main__":
    main()
