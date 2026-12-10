# 3. Knowledge

What the agent reads before it acts: runbooks, past incident reports and ITU-T / ETSI standards, searched with hybrid
retrieval (RAG).

**Used by:** [4. Agent](../04_agent/) through the `search_knowledge` tool. Its test results are in [8. Evaluation](../08_evaluation/#retrieval).

## Files, in order

| File | Role |
|---|---|
| [`runbooks/`](runbooks/) · [`incidents/`](incidents/) | 13 runbooks and 8 incident reports written for this project |
| [`fetch_standards.py`](fetch_standards.py) | downloads 6 standards from the GSMA datasets on Hugging Face into `standards/` (not tracked) |
| [`knowledge.py`](knowledge.py) | splits the documents into passages and searches them |
| [`retrieval_questions.jsonl`](retrieval_questions.jsonl) · [`eval_retrieval.py`](eval_retrieval.py) | questions with a known answer document, and the test (no model involved) |

![RAG](rag.svg)

## How it works

- **Split:** by heading, at most 1,200 characters, 748 passages.
- **Two searches:** BM25 finds exact identifiers (`D-114`), embeddings (`potion-base-32M`) find paraphrases ("server room too warm").
- **Fusion:** the two rankings are merged with weighted reciprocal rank fusion. The top 4 are kept, one passage per document.

Each passage $c$ gets a score from its rank in each list (counted from 0, top 20 of each):

```math
\text{score}(c) = w_{\text{std}}(c)\left(\frac{0.5}{60 + \text{rank}_{\text{BM25}}(c)} + \frac{1}{60 + \text{rank}_{\text{emb}}(c)}\right),
\qquad w_{\text{std}}(c) = \begin{cases} 0.5 & \text{standard} \\ 1 & \text{runbook or incident} \end{cases}
```

```python
for weight, ranking in ((s["bm25_weight"], bm25_ranking(query, depth)), (1.0, embedding_ranking(query, depth))):
    for rank, i in enumerate(ranking):
        fused[i] = fused.get(i, 0.0) + weight / (s["rrf_k"] + rank)
```

The runbooks are general procedures that cite the practice behind them (ITU-T G.8032 ring protection, the ASHRAE
inlet range, NIST SP 800-61 containment, OWASP LLM01). An "In PulseNet" block at the end of each one maps the steps to
the tools.
