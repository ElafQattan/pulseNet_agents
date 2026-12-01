import hashlib
import os
import re
from pathlib import Path

import bm25s
import numpy as np

KNOWLEDGE = Path(__file__).resolve().parent / "data" / "knowledge"
CACHE = Path(__file__).resolve().parents[1] / "artifacts" / "pulsenet"
EMBED_MODEL = os.getenv("PULSENET_EMBED_MODEL", "minishlab/potion-base-32M")
SETTINGS = {"chunk_chars": 1200, "rrf_k": 60, "depth": 20, "bm25_weight": 0.5, "per_doc": 1, "standards_weight": 0.5}

MODE = os.getenv("PULSENET_RETRIEVAL", "hybrid")


def read_doc(path):
    head, body = path.read_text(encoding="utf-8")[3:].split("---", 1)
    meta = dict(line.split(": ", 1) for line in head.strip().splitlines() if ": " in line)
    return meta, body


def split_long(text):
    pieces, buf = [], ""
    for para in text.split("\n\n"):
        if buf and len(buf) + len(para) > SETTINGS["chunk_chars"]:
            pieces.append(buf)
            buf = ""
        buf += para + "\n\n"
    if buf.strip():
        pieces.append(buf)
    return [p[:SETTINGS["chunk_chars"] * 2] for p in pieces]


def load_chunks():
    chunks = []
    for kind in ("runbooks", "incidents", "standards"):
        for path in sorted((KNOWLEDGE / kind).glob("*.md")):
            meta, body = read_doc(path)
            for section in re.split(r"\n(?=#{1,4} )", body):
                heading = section.strip().splitlines()[0].strip("# *") if section.strip() else ""
                for piece in split_long(section.strip()):
                    if len(piece) < 120:
                        continue
                    chunks.append({"doc_id": meta["id"], "title": meta["title"], "kind": kind[:-1],
                                   "section": heading[:100], "text": piece.strip(),
                                   "search_text": f"{meta['title']} {meta.get('keywords', '')} {piece}"})
    return chunks


_index = {}
_model = {}


def reset():
    _index.clear()


def index():
    if _index:
        return _index
    chunks = load_chunks()
    texts = [c["search_text"] for c in chunks]
    bm25 = bm25s.BM25()
    bm25.index(bm25s.tokenize(texts, stopwords="en", show_progress=False), show_progress=False)
    _index.update(chunks=chunks, texts=texts, bm25=bm25)
    return _index


def embeddings():
    ix = index()
    if "vectors" in ix:
        return ix["model"], ix["vectors"]
    if not _model:
        from model2vec import StaticModel

        _model["m"] = StaticModel.from_pretrained(EMBED_MODEL)
    model = _model["m"]
    key = hashlib.sha1((EMBED_MODEL + "".join(ix["texts"])).encode()).hexdigest()[:12]
    path = CACHE / f"embeddings-{key}.npy"
    if path.exists():
        vectors = np.load(path)
    else:
        vectors = model.encode(ix["texts"])
        vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
        CACHE.mkdir(parents=True, exist_ok=True)
        np.save(path, vectors)
    ix.update(model=model, vectors=vectors)
    return model, vectors


def bm25_ranking(query, depth):
    ix = index()
    ids, _ = ix["bm25"].retrieve(bm25s.tokenize([query], stopwords="en", show_progress=False),
                                 k=min(depth, len(ix["chunks"])), show_progress=False)
    return [int(i) for i in ids[0]]


def embedding_ranking(query, depth):
    model, vectors = embeddings()
    v = model.encode([query])[0]
    scores = vectors @ (v / np.linalg.norm(v))
    return [int(i) for i in np.argsort(-scores)[:depth]]


def search(query, k=4, mode=None):
    mode, s = mode or MODE, SETTINGS
    depth = max(s["depth"], k)
    if mode == "bm25":
        ranked = bm25_ranking(query, depth)
    elif mode == "embeddings":
        ranked = embedding_ranking(query, depth)
    else:
        fused = {}
        for weight, ranking in ((s["bm25_weight"], bm25_ranking(query, depth)), (1.0, embedding_ranking(query, depth))):
            for rank, i in enumerate(ranking):
                fused[i] = fused.get(i, 0.0) + weight / (s["rrf_k"] + rank)
        chunks = index()["chunks"]
        for i in fused:
            if chunks[i]["kind"] == "standard":
                fused[i] *= s["standards_weight"]
        ranked = sorted(fused, key=fused.get, reverse=True)
    chunks = index()["chunks"]
    picked, per_doc = [], {}
    for i in ranked:
        doc = chunks[i]["doc_id"]
        if s["per_doc"] and per_doc.get(doc, 0) >= s["per_doc"]:
            continue
        per_doc[doc] = per_doc.get(doc, 0) + 1
        picked.append(i)
        if len(picked) == k:
            break
    return [{key: chunks[i][key] for key in ("doc_id", "title", "kind", "section", "text")} for i in picked]