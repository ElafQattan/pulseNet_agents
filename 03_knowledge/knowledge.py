import functools
import hashlib
import os
import re
from pathlib import Path

import bm25s
import numpy as np
import Stemmer

KNOWLEDGE = Path(__file__).resolve().parent
CACHE = KNOWLEDGE.parent / "artifacts" / "pulsenet"
KINDS = {"runbooks": "runbook", "incidents": "incident", "standards": "standard"}
COLLECTIONS = {"operations": ("runbook", "incident"), "standards": ("standard",)}
EMBED_MODEL = os.getenv("PULSENET_EMBED_MODEL", "BAAI/bge-small-en-v1.5")
RERANK_MODEL = os.getenv("PULSENET_RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L6-v2")
QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "
SETTINGS = {"chunk_chars": 2048, "overlap_chars": 200, "min_chars": 120, "rrf_k": 60, "depth": 40,
            "rerank_depth": 20, "per_doc": 1, "max_standards": 1, "standards_from": 4, "rerank_collections": ("operations",), "max_tokens": 512, "batch": 32}
MODES = ("bm25", "dense", "hybrid", "rerank")
MODE = os.getenv("PULSENET_RETRIEVAL", "hybrid")
STEMMER = Stemmer.Stemmer("english")

ACRONYMS = {
    "ACL": "access control list", "AGG": "aggregation router", "AMF": "access and mobility management function",
    "APS": "automatic protection switching", "BER": "bit error rate", "BGP": "border gateway protocol",
    "CPU": "processor load", "CRAC": "computer room air conditioning unit", "DDoS": "distributed denial of service",
    "DIRS": "disaster information reporting system", "DNS": "domain name system", "ERP": "Ethernet ring protection",
    "IGW": "internet gateway", "IMS": "IP multimedia subsystem", "IoT": "internet of things",
    "KPI": "key performance indicator", "LOS": "loss of signal", "MW": "microwave link", "NOC": "network operations centre",
    "NTP": "network time protocol", "OSS": "operations support system", "OTDR": "optical time-domain reflectometer",
    "PCI": "physical cell identity", "PE": "provider edge router", "PRB": "physical resource block",
    "QoS": "quality of service", "RPL": "ring protection link", "RRC": "radio resource control",
    "RSRP": "reference signal received power", "SINR": "signal to interference and noise ratio",
    "SOC": "battery state of charge", "SRLG": "shared risk link group", "TTL": "time to live",
    "UPS": "uninterruptible power supply", "VoLTE": "voice over LTE",
}


def words(text):
    return re.sub(r"(?<=[a-z])(?=[A-Z][a-z])", " ", text)


def expand(text):
    text = words(text)
    found = sorted({w for w in re.findall(r"\b[A-Za-z][A-Za-z0-9]{1,6}\b", text) if w in ACRONYMS})
    return text + ("\n" + "; ".join(f"{w}: {ACRONYMS[w]}" for w in found) if found else "")


def read_docs(path):
    docs = []
    for part in re.split(r"(?m)^---\n(?=id: )", path.read_text(encoding="utf-8"))[1:]:
        head, body = part.split("\n---\n", 1)
        meta = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line)
        meta["faults"] = [f.strip() for f in meta.get("faults", "").split(",") if f.strip()]
        docs.append((meta, body))
    return docs


def sections(body):
    path, lines, out = [], [], []

    def flush():
        text = "\n".join(lines).strip()
        if text:
            out.append((" > ".join(path), text))
        lines.clear()

    for line in body.splitlines():
        heading = re.match(r"(#{1,4})\s+(.+)", line)
        if heading:
            flush()
            level = len(heading[1])
            path = path[:level - 1] + [heading[2].strip("*# ")[:80]]
        else:
            lines.append(line)
    flush()
    return out


def windows(text):
    size, overlap, out, start = SETTINGS["chunk_chars"], SETTINGS["overlap_chars"], [], 0
    while True:
        end = min(len(text), start + size)
        if end < len(text):
            cut = max(text.rfind("\n", start + size // 2, end), text.rfind(" ", start + size // 2, end))
            end = cut if cut > start else end
        out.append(text[start:end].strip())
        if end >= len(text):
            return out
        start = end - overlap


def load_chunks():
    chunks = []
    for folder, kind in KINDS.items():
        for path in sorted((KNOWLEDGE / folder).glob("*.md")):
            for meta, body in read_docs(path):
                for section, text in sections(body):
                    for piece in windows(text):
                        last = chunks[-1] if chunks and chunks[-1]["doc_id"] == meta["id"] else None
                        if len(piece) < SETTINGS["min_chars"] and last:
                            last["text"] += f"\n\n{section.split(' > ')[-1]}\n{piece}"
                        elif len(piece) >= SETTINGS["min_chars"]:
                            chunks.append({"doc_id": meta["id"], "title": meta["title"], "kind": kind,
                                           "section": section, "source": meta.get("source", ""),
                                           "faults": meta["faults"], "text": piece,
                                           "keywords": meta.get("keywords", "")})
    for c in chunks:
        header = f"{c['title']}\n{c['section']}" if c["section"] else c["title"]
        c["embed_text"] = f"{header}\n{c['text']}"
        c["search_text"] = expand(f"{header} {c.pop('keywords')}\n{c['text']}")
    return chunks


_index, _models = {}, {}


def reset():
    _index.clear()


def index():
    if _index:
        return _index
    chunks = load_chunks()
    bm25 = {}
    for name, kinds in COLLECTIONS.items():
        ids = [i for i, c in enumerate(chunks) if c["kind"] in kinds]
        if not ids:
            bm25[name] = ids, None
            continue
        model = bm25s.BM25()
        model.index(bm25s.tokenize([chunks[i]["search_text"] for i in ids], stopwords="en", stemmer=STEMMER,
                                   show_progress=False), show_progress=False)
        bm25[name] = ids, model
    _index.update(chunks=chunks, bm25=bm25)
    return _index


def model(name):
    if name not in _models:
        import onnxruntime
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer

        tokenizer = Tokenizer.from_file(hf_hub_download(name, "tokenizer.json"))
        tokenizer.enable_truncation(max_length=SETTINGS["max_tokens"])
        tokenizer.enable_padding(pad_id=tokenizer.token_to_id("[PAD]") or 0, pad_token="[PAD]")
        options = onnxruntime.SessionOptions()
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        session = onnxruntime.InferenceSession(hf_hub_download(name, "onnx/model.onnx"), options,
                                               providers=["CPUExecutionProvider"])
        _models[name] = tokenizer, session
    return _models[name]


def run(name, items):
    tokenizer, session = model(name)
    out = []
    for i in range(0, len(items), SETTINGS["batch"]):
        batch = items[i:i + SETTINGS["batch"]]
        encoded = tokenizer.encode_batch(batch)
        feed = {"input_ids": np.array([e.ids for e in encoded], dtype=np.int64),
                "attention_mask": np.array([e.attention_mask for e in encoded], dtype=np.int64),
                "token_type_ids": np.array([e.type_ids for e in encoded], dtype=np.int64)}
        out.append(session.run(None, feed)[0][:, 0])
    return np.concatenate(out)


def embed(texts):
    vectors = run(EMBED_MODEL, texts)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def vectors():
    ix = index()
    if "vectors" not in ix:
        texts = [c["embed_text"] for c in ix["chunks"]]
        key = hashlib.sha1((EMBED_MODEL + "\0".join(texts)).encode()).hexdigest()[:12]
        path = CACHE / f"embeddings-{key}.npy"
        if path.exists():
            ix["vectors"] = np.load(path)
        else:
            ix["vectors"] = embed(texts)
            CACHE.mkdir(parents=True, exist_ok=True)
            np.save(path, ix["vectors"])
    return ix["vectors"]


def bm25_ranking(query, allowed, collection):
    ids, model = index()["bm25"][collection]
    if model is None:
        return []
    found, _ = model.retrieve(bm25s.tokenize([expand(query)], stopwords="en", stemmer=STEMMER, show_progress=False),
                              k=len(ids), show_progress=False)
    return [ids[int(i)] for i in found[0] if ids[int(i)] in allowed][:SETTINGS["depth"]]


@functools.lru_cache(maxsize=64)
def query_vector(query):
    return embed([QUERY_INSTRUCTION + words(query)])[0]


def dense_ranking(query, allowed):
    scores = vectors() @ query_vector(query)
    return [int(i) for i in np.argsort(-scores) if int(i) in allowed][:SETTINGS["depth"]]


def fuse(*rankings):
    fused = {}
    for ranking in rankings:
        for rank, i in enumerate(ranking):
            fused[i] = fused.get(i, 0.0) + 1 / (SETTINGS["rrf_k"] + rank + 1)
    return sorted(fused, key=fused.get, reverse=True)


def rerank(query, ranked):
    chunks = index()["chunks"]
    top = ranked[:SETTINGS["rerank_depth"]]
    scores = run(RERANK_MODEL, [(words(query), chunks[i]["embed_text"]) for i in top])
    return [top[i] for i in np.argsort(-scores)] + ranked[len(top):]


def ranking(query, mode=None, kinds=None, collection="operations"):
    mode = mode or MODE
    chunks = index()["chunks"]
    allowed = {i for i, c in enumerate(chunks) if c["kind"] in (kinds or COLLECTIONS[collection])}
    if mode == "bm25":
        return bm25_ranking(query, allowed, collection)
    if mode == "dense":
        return dense_ranking(query, allowed)
    fused = fuse(bm25_ranking(query, allowed, collection), dense_ranking(query, allowed))
    return rerank(query, fused) if mode == "rerank" and collection in SETTINGS["rerank_collections"] else fused


def top_documents(ranked, n):
    chunks, picked, per_doc = index()["chunks"], [], {}
    for i in ranked:
        doc = chunks[i]["doc_id"]
        if per_doc.get(doc, 0) < SETTINGS["per_doc"]:
            per_doc[doc] = per_doc.get(doc, 0) + 1
            picked.append(i)
        if len(picked) == n:
            break
    return picked


def search(query, k=4, mode=None, kind=None):
    chunks = index()["chunks"]
    if kind:
        collection = next((name for name, kinds in COLLECTIONS.items() if kind in kinds), None)
        if collection is None:
            raise ValueError(f"unknown kind {kind!r}")
        picked = top_documents(ranking(query, mode, (kind,), collection), k)
    else:
        standards = min(SETTINGS["max_standards"], k - 1) if index()["bm25"]["standards"][0] else 0
        picked = top_documents(ranking(query, mode, collection="operations"), k - standards)
        at = min(SETTINGS["standards_from"] - 1, len(picked))
        picked[at:at] = top_documents(ranking(query, mode, collection="standards"), standards)
    return [{key: chunks[i][key] for key in ("doc_id", "title", "kind", "section", "source", "text")} for i in picked]
