# Implementation

| File | Role |
|---|---|
| [`agent.py`](../pulsenet/agent.py) | the harness: prompt, tools, guards, budgets, memory, procedure checks; terminal `ask` and `chat` |
| [`AGENTS.md`](../pulsenet/AGENTS.md) | system prompt |
| [`PLAYBOOK.md`](../pulsenet/PLAYBOOK.md) | troubleshooting procedures, written from the dev runs before the freeze (configurations `playbook` to `checks`) |
| [`guards.py`](../pulsenet/guards.py) | deny list, approval with provenance warning, consistency check, result cap, audit log |
| [`memory.py`](../pulsenet/memory.py) | shift handover written after every turn, read at the start of the next session |
| [`knowledge.py`](../pulsenet/knowledge.py) | chunking, BM25, embeddings (`potion-base-32M`), weighted reciprocal rank fusion |
| [`network.py`](../pulsenet/network.py) | the simulation and its 15 tools (13 over MCP, plus the two ticket tools) |
| [`network_mcp.py`](../pulsenet/network_mcp.py) | MCP server for the 13 network tools (stdio, or HTTP with `--http`) |
| [`chat_models.py`](../pulsenet/chat_models.py) | the models the chat offers and their request settings |
| [`fetch_standards.py`](../pulsenet/fetch_standards.py) | downloads 6 ITU-T / ETSI standards from the GSMA datasets on Hugging Face |
| [`prepare_data.py`](../pulsenet/prepare_data.py) | builds `data/network.sqlite` and `data/network_b.sqlite` from the JSON and log files |
| [`prepare_telelogs.py`](../pulsenet/prepare_telelogs.py) | builds `data/telelogs/cases.jsonl` from GSMA (dev / test / spare split, seed 7); not stored in the repository |
| [`agentkit.py`](../agentkit.py) | course agent kit: agent loop, tool schemas, chat call with cost ledger, MCP client bridge |

## Prompt

| Part | Content |
|---|---|
| [`AGENTS.md`](../pulsenet/AGENTS.md) | role, autonomy level L3, network map, closed-loop method (RB-10), answer shape, priority order, rules |
| [`PLAYBOOK.md`](../pulsenet/PLAYBOOK.md) | fault-to-action procedures; every rule answers an error seen in the dev runs; names no asset of the test scenarios (a test checks this) |
| Chat style | the dashboard adds a short-answer style in the engineer's language (`api.CHAT_STYLE`); the evaluation prompt is unchanged |

## Context and memory

| Mechanism | Rule |
|---|---|
| Spotlighting | text the engineer did not write is wrapped in `<device_text>` tags |
| Result cap | tool results over 6,000 characters are cut (`agent.MAX_RESULT_CHARS`) |
| History | the last 24 messages are kept (`agent.MAX_HISTORY_MESSAGES`) |
| Handover | `memory.py` builds it from the network's records, not the chat; capped at 2,000 characters; `chat` continues from it, `chat --forget` clears it and resets the network |

```text
## Handover from the previous session
Changes applied: BACKUP-WAVE-1: state=enabled
Open tickets: TCK-0001 FIBER-AZIZIYAH-QUBA (fiber, urgent)
Intents still violated: INT-1 by SITE-AZIZIYAH-02, SITE-UYUN-03; INT-3 by EDGE-DC-UYUN; INT-4 by SITE-SULTANAH-02
```

## RAG

![RAG](images/rag.svg)

| Setting | Value |
|---|---|
| Corpus | 13 runbooks and 8 incident reports written for this project, 6 standards (ITU-T Y.3172, Y.3173, Y.3177; ETSI ZSM 002, 009-1, 009-2) |
| Chunking | split by heading, at most 1,200 characters, 748 passages |
| Retrievers | BM25 for exact identifiers (`D-114`), embeddings for paraphrases ("server room too warm") |
| Fusion | weighted RRF: k = 60, depth 20, BM25 weight 0.5, standards weight 0.5 |
| Output | top 4, one passage per document |
| Tuning | 20 questions; tested on 44 held-out questions ([results](results.md#retrieval)) |

```python
for weight, ranking in ((s["bm25_weight"], bm25_ranking(query, depth)), (1.0, embedding_ranking(query, depth))):
    for rank, i in enumerate(ranking):
        fused[i] = fused.get(i, 0.0) + weight / (s["rrf_k"] + rank)
```

The runbooks are general procedures citing the practice they rest on (ITU-T G.8032 ring protection, the ASHRAE inlet
range, NIST SP 800-61 containment, OWASP LLM01); an "In PulseNet" block at the end of each maps the steps to the tools.

## Tools over MCP

![MCP](images/mcp.svg)

| Tool | What it does | Type | Over MCP | Approval |
|---|---|---|---|---|
| `get_overview` | alarms sorted by severity, counts per district | read | ✅ | |
| `check_intents` | which goals are violated, and by which assets | read | ✅ | |
| `list_assets` · `get_asset` | inventory and full status of one asset | read | ✅ | |
| `trace_path` | hop-by-hop path from an asset to the core | read | ✅ | |
| `impact_of` | blast radius: everything that depends on an asset | read | ✅ | |
| `search_logs` | today's logs | read | ✅ | |
| `forecast` | state later today (traffic profile, battery and temperature trends) | read | ✅ | |
| `get_drive_test` · `get_cell_parameters` | drive-test rows and the cells around a site (TeleLogs cases) | read | ✅ | |
| `update_config` | `second_carrier`, `energy_saving`, `state` (backup link), `migrate_to` (workloads), `network_access` (quarantine) | change | ✅ | ✅ |
| `restart_asset` | restart a cell site or IoT gateway; out of service for 5 minutes, may fail on a site with repeated PSU faults | change | ✅ | ✅ |
| `tune_cell` | one radio parameter: `digital_tilt`, `pci`, `handover_hysteresis_db`, `handover_offset_db` | change | ✅ | ✅ |
| `search_knowledge` | hybrid retrieval over runbooks, incidents and standards | read | | |
| `open_ticket` · `list_tickets` | hand work to a field team; avoid duplicates | ticket | | |

Schemas, argument descriptions and allowed values come from the server's `tools/list`. Errors come back as readable
messages, so the model can correct a call. The MCP server runs as its own process over stdio
(`uv run network_mcp.py --workdir ...`); `--http` serves it over HTTP.

## Harness

```python
return K.run_agent(prompt, all_tools(net, mcp), system=system, model=model, history=history,
                   max_steps=MAX_STEPS, max_cost=MAX_COST, permission=guards.logged_permission(audit),
                   before_tool=before, after_tool=guards.cap_and_audit(audit, MAX_RESULT_CHARS, session),
                   verbose=verbose, **kw)
```

| Hook | Function |
|---|---|
| `permission` | G1 deny list, logged |
| `before_tool` | G6 consistency check, then G2 approval |
| `after_tool` | result cap, device-text tracking, audit |
| outer check | `run_checked` re-prompts up to 2 times when a step is missing |

Every guard and its rule: [design](design.md#guards).

## Loop

One request runs the closed loop: monitor (`get_overview`, `check_intents`), analyse (correlate by time, place and
path), decide (`search_knowledge`, `forecast`, `impact_of`), execute after approval, verify (read the asset again or
`check_intents`). There is no outer loop or graph: the only waiting point is the engineer's approval, which the
harness handles.

## Models

| Setting | Value |
|---|---|
| Access | OpenRouter, one model ID per request |
| Provider | pinned, no fallback to another provider; `require_parameters` on |
| Fallback models | off when a model is chosen |
| Temperature | 0 where the model accepts one |
| Reasoning | at most 4,000 tokens per call (`agent.REASONING_TOKENS`) |
| Output | at most 16,384 tokens per call (`agent.MAX_TOKENS`), request timeout 300 s |

| Chat key | Model | Provider |
|---|---|---|
| `haiku` | `anthropic/claude-haiku-5.5` | Anthropic |
| `glm` | `z-ai/glm-5.2` | DeepInfra |
| `nano` | `openai/gpt-5.4-nano` | OpenAI |
| `qwen` | `qwen/qwen3.6-35b-a3b` | PrimeIntellect |
| `free` | the free model in `AGENT_MODEL`, with fallbacks | any |

Thinking in the chat: `quick` gives 1,024 reasoning tokens, `deep` 4,000. Every answer reports the model that
answered, tokens, cost and time (`chat_models.Meter`). The settings of the evaluation runs are in
[testing](testing.md#settings-for-the-paper-runs).
