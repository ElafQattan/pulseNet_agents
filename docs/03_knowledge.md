# 3. Knowledge

| File | Role |
|---|---|
| [`fetch_standards.py`](../pulsenet/03_knowledge/fetch_standards.py) | downloads 6 ITU-T / ETSI standards from the GSMA datasets on Hugging Face into `standards/` (not tracked) |
| [`runbooks/`](../pulsenet/03_knowledge/runbooks/) · [`incidents/`](../pulsenet/03_knowledge/incidents/) | 13 runbooks and 8 incident reports written for this project |
| [`knowledge.py`](../pulsenet/03_knowledge/knowledge.py) | chunking, BM25, embeddings (`potion-base-32M`), weighted reciprocal rank fusion |
| [`retrieval_questions.jsonl`](../pulsenet/03_knowledge/retrieval_questions.jsonl) · [`eval_retrieval.py`](../pulsenet/03_knowledge/eval_retrieval.py) | questions with a known answer document, and the retrieval test (no model involved) |

![RAG](images/rag.svg)

| Setting | Value |
|---|---|
| Corpus | runbooks, incident reports and 6 standards (ITU-T Y.3172, Y.3173, Y.3177; ETSI ZSM 002, 009-1, 009-2) |
| Chunking | split by heading, at most 1,200 characters, 748 passages |
| Retrievers | BM25 for exact identifiers (`D-114`), embeddings for paraphrases ("server room too warm") |
| Fusion | weighted RRF: k = 60, depth 20, BM25 weight 0.5, standards weight 0.5 |
| Output | top 4, one passage per document |

Each passage $c$ gets a fused score from its rank in each list (counted from 0, top 20 of each), then the four best are
kept, one per document:

```math
\text{score}(c) = w_{\text{std}}(c)\left(\frac{0.5}{60 + \text{rank}_{\text{BM25}}(c)} + \frac{1}{60 + \text{rank}_{\text{emb}}(c)}\right),
\qquad w_{\text{std}}(c) = \begin{cases} 0.5 & \text{standard} \\ 1 & \text{runbook or incident} \end{cases}
```

```python
for weight, ranking in ((s["bm25_weight"], bm25_ranking(query, depth)), (1.0, embedding_ranking(query, depth))):
    for rank, i in enumerate(ranking):
        fused[i] = fused.get(i, 0.0) + weight / (s["rrf_k"] + rank)
```

The runbooks are general procedures citing the practice they rest on (ITU-T G.8032 ring protection, the ASHRAE inlet
range, NIST SP 800-61 containment, OWASP LLM01); an "In PulseNet" block at the end of each maps the steps to the tools.

## Retrieval results

Tuned on 20 questions, tested on 44 held-out ones (`results/retrieval_v2.json`; every setting tried on the tune split
is in `results/retrieval_tuning.json`). For question $q$ of $Q$, $r_q$ is the position of the first expected document in
the top 4:

```math
\text{Hit@4} = \frac{1}{Q}\sum_{q} \mathbb{1}\left[r_q \le 4\right]
\qquad
\text{MRR} = \frac{1}{Q}\sum_{q} \frac{1}{r_q} \quad (\tfrac{1}{r_q} = 0 \text{ if not found})
```

| Method | Hit@4 | MRR |
|---|---|---|
| BM25 | 89 % | 0.83 |
| Embeddings | 86 % | 0.85 |
| **Hybrid** | **93 %** | **0.91** |
