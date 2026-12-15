# 3. Knowledge

What the agent reads before it acts: runbooks, summaries of real outages, and the standards and guidelines they cite,
searched with retrieval (RAG).

**Used by:** [4. Agent](../04_agent/) through the `search_knowledge` tool. Its test results are in [8. Evaluation](../08_evaluation/#retrieval).

## Files, in order

| File | Role |
|---|---|
| [`runbooks/`](runbooks/) | 20 general procedures written for this project, one or more for every fault type |
| [`incidents/incidents.md`](incidents/incidents.md) | 10 real outages, summarised from public reports, each with its source |
| [`fetch_standards.py`](fetch_standards.py) | the list of standards and guidelines, each with its official source, version and licence; downloads them into `standards/` (not tracked) |
| [`knowledge.py`](knowledge.py) | splits the documents into passages and searches them |
| [`eval_retrieval.py`](eval_retrieval.py) | the retrieval test: queries from generated cases, no model involved |

![RAG](rag.svg)

## Documents

Every document has front matter: `id`, `title`, `keywords` and `faults`, the fault types it is about. The incident
reports, the standards and the ten runbooks written from a published source (RB-04, RB-06 and RB-13 to RB-20) also
have `source`; the other ten runbooks are PulseNet's own procedures and name in their text any standard they follow.
Standards also record their `version` and `licence`. The
`faults` tag is used only by the test. No document names an asset of the PulseNet network or the answer to a case.

| Incident | Fault type |
|---|---|
| Red Sea cables cut together, 2024 | fiber cut |
| Rogers, 2022 · Optus, 2023 | configuration change, route flood |
| AT&T, 2024 · KDDI, 2022 | signalling storm |
| Facebook, 2021 | DNS failure |
| Cloudflare leap second, 2017 | time fault |
| Mirai botnet, 2016 | IoT botnet, DDoS |
| London data centres in the heatwave, 2022 · Hurricane Helene, 2024 | none: physical outages that need a field team, kept as background for tickets |

Every standard or guideline that a runbook, an incident or `AGENTS.md` cites by name is in the knowledge base when
it is openly published. Updating one is a change to its entry in `fetch_standards.py` and a new run.

| Document | Version | Topic | From |
|---|---|---|---|
| ITU-T X.733 · M.3703 | 1992 · 2010 | alarm reporting and probable causes | GSMA mirror of ITU-T |
| ITU-T X.736 | 1992 | security alarm reporting | GSMA mirror of ITU-T |
| ITU-T G.7715 | 2002 | routing and shared risk link groups | GSMA mirror of ITU-T |
| ITU-T G.8032 | 2020 | Ethernet ring protection | GSMA mirror of ITU-T |
| ITU-T L.1397 | 2025 | battery systems on telecom sites | GSMA mirror of ITU-T |
| 3GPP TS 32.500 · 32.541 | Release 18 | self-organizing networks: PCI configuration, self-healing and cell outage | GSMA mirror of 3GPP |
| ITU-T Y.3172 · Y.3173 | 2019 · 2020 | machine learning and intelligence levels of networks | GSMA mirror of ITU-T |
| 3GPP TS 24.301 | V18.5.0 | NAS signalling, periodic updates, congestion control | GSMA mirror of 3GPP |
| GSMA TS.34 | 12.0 | IoT device connection efficiency | GSMA mirror |
| IETF RFC 7454 · 2182 · 8633 | 2015 · 1997 · 2019 | BGP operations, secondary DNS, NTP practice | rfc-editor.org |
| IETF RFC 8326 · 7999 · 8955 · 4594 | 2018 · 2016 · 2020 · 2006 | graceful BGP shutdown, blackhole community, FlowSpec, DiffServ classes | rfc-editor.org |
| NIST SP 800-61 Rev. 3 | 2025 | incident response | nist.gov |
| OWASP LLM01 | 2025 | prompt injection | OWASP on GitHub |

Three cited sources are left out. The TM Forum intent and autonomy guides are for members only. 3GPP TS 36.300
(1.5 MB) and TS 23.501 are free but so large that they would outnumber all other passages; the runbooks cite the one
clause they use (PCI selection, the 5G QoS model). 3GPP TS 24.301 is taken from Release 18 because the Release 19 copy
in the mirror is incomplete.

`fetch_standards.py` keeps each document from its Summary, Scope or Introduction to before its closing change history
or references, and drops the cover, foreword, contents, images and page headers. RFC and PDF section numbers become
headings.

## How it works

- **Split:** by heading, keeping the heading path (`5 ASON routing > 5.2 Routing architecture`), at most 2,048
  characters with 200 overlap: 2,917 passages (69 runbook, 30 incident, 2,818 standard, 1,546 of them from 3GPP
  TS 24.301). A section too short to stand alone is joined to the passage before it.
- **Two collections:** the operator's own documents (runbooks and incidents) and the external standards are indexed
  apart, each with its own word statistics, so a long standard does not change how runbook words are weighed. With
  one shared index, TS 24.301 lowered the weight of words such as registration, timer and congestion, and dev Hit@4
  fell from 0.90 to 0.86.
- **Words:** joined alarm names are split (`lossOfSignal` → loss Of Signal) and acronyms are expanded (`LOS` → loss of
  signal, `SRLG` → shared risk link group) before indexing and search.
- **Methods** (`PULSENET_RETRIEVAL`):

| Method | What it does |
|---|---|
| `bm25` | keyword ranking |
| `dense` | embeddings, `BAAI/bge-small-en-v1.5` |
| `hybrid` (default) | both rankings merged with reciprocal rank fusion |
| `rerank` | hybrid, then `cross-encoder/ms-marco-MiniLM-L6-v2` rescores the top 20 runbooks and incidents; the standard is taken from the hybrid ranking |

Reciprocal rank fusion, with ranks counted from 0 and $k = 60$:

```math
\text{score}(c) = \frac{1}{k + 1 + \text{rank}_{\text{BM25}}(c)} + \frac{1}{k + 1 + \text{rank}_{\text{dense}}(c)}
```

Search returns 4 passages, one per document: the best 3 from the operator's documents and the best standard in
fourth place, each with its document ID, title, section and source. The order does not depend on how many results
are asked for, so the first 4 of a longer list are what the agent sees. The `kind` argument limits it to runbooks,
incidents or standards; with `kind="standard"` all four are standards. The models run with ONNX Runtime, and passage
embeddings are cached in `artifacts/pulsenet/`.

**Why hybrid is the default:** it was re-chosen on dev after the knowledge base grew to 14 faults. On the new dev
split hybrid led on every measure (Hit@4 0.900, MRR 0.808) and the reranker fell to 0.830 and 0.787: it pushed the
congestion runbook out of the top 4 for crowd surges. With the old 9-fault knowledge base the reranker had led.

## Test

```bash
uv run python 03_knowledge/fetch_standards.py              # all, or name some: ... fetch_standards.py IETF-RFC-7454; a source that stays unreachable is skipped and named
uv run python 03_knowledge/eval_retrieval.py --split dev
uv run python 03_knowledge/eval_retrieval.py --split test
uv run python 03_knowledge/eval_retrieval.py --split agent   # the queries the agents wrote in the final test run
```

A query is what an operator has gathered on a generated case before searching: its alarms, the change log of the last
2 hours (with the harmless changes), the path from the first alarmed device to the internet gateway, and the last 15
log lines. Relevant documents are those tagged with the case's true fault type. The default method was chosen on dev
(seeds 0–199); test (seeds 3000–3299) was run once. The `agent` split takes instead every `search_knowledge` query
the four models wrote in the final test run, with the task's true fault. Results are in [8. Evaluation](../08_evaluation/#retrieval).
