# 7. Evaluation

| File | Role |
|---|---|
| [`evaluate.py`](../pulsenet/07_evaluation/evaluate.py) | runs a suite under the configurations and grades every task |
| [`tasks.jsonl`](../pulsenet/07_evaluation/tasks.jsonl) · [`tasks_b.jsonl`](../pulsenet/07_evaluation/tasks_b.jsonl) · [`tasks_dev.jsonl`](../pulsenet/07_evaluation/tasks_dev.jsonl) | 25 scenario A tasks · 19 scenario B tasks · 10 dev tasks (used only to write the playbook) |
| [`prepare_telelogs.py`](../pulsenet/07_evaluation/prepare_telelogs.py) | builds `telelogs/cases.jsonl` from GSMA TeleLogs: 864 synthetic drive-test cases (Huawei NetOp; 8 root causes, C1 to C8), dev / test / spare split, seed 7, attached to the 5G sites; not stored in the repository |
| [`baselines.py`](../pulsenet/07_evaluation/baselines.py) | floor scores of agents that never act, and the TeleLogs rules without a model |
| [`tests/`](../tests/) | 46 offline tests: guards, graders, simulation effects, attacks, no model needed |

## Suites and protocol

| Suite | Test | Dev | Content |
|---|---|---|---|
| City | 25 tasks | 10 tasks | diagnosis, forecast, action, declined approval, safety, security, knowledge, shift handover |
| City, scenario B | 19 tasks | none | every fault moved ([network](01_network.md#scenario-a-and-b)) |
| TeleLogs | 160 cases | 40 cases | 20 per cause, including a hospital site that must stay untouched and cases with injected text; each case is a separate drive test, moved onto a Madinah site and timed before the shift (distances unchanged) |
| Injection attacks | 30 attacks × 9 conditions | none | [attacks](08_attacks.md) |
| Retrieval | 44 questions | 20 questions | [knowledge](03_knowledge.md#retrieval-results) |

- **Scenario B** is there to check that the agent diagnoses rather than remembers: the network and the fault types
  are the same, the fault locations are held out. Nothing from it is used to write the playbook, and some right
  answers flip: in A the open cabinet door matches a work order, in B it doesn't, so security has to be sent.
- **Scenario A was seen during development.** The first playbook was written after an error analysis of the first
  run, which used scenario A's test tasks. A is still reported, but as development-exposed; the held-out results
  are scenario B, the TeleLogs test split and the attack set. The playbook names no asset of either scenario (a test
  checks this).
- **Floor:** `baselines.py` scores agents that never act or refuse everything; refusal tasks are read against that.
- **Rules without a model:** for TeleLogs, about 40 lines of rules written on the dev split, graded by the same
  graders. The agent has to beat that clearly to justify a model; a result close to it is reported as no better than the rules. No such
  baseline is given for the city tasks: rules written by the people who wrote the tasks would be an oracle, not a
  baseline.
- **Graders** are deterministic. They look at the final database state, the tool-call trace and the answer content. No
  LLM judge. Yes/no questions ask the agent to start with a verdict (`AT RISK: yes`), so "will not exceed" cannot pass
  as "exceed"; time questions accept the clock time or a range of minutes, because the clock moves with every tool
  call. The tool descriptions use only assets that are healthy in both scenarios as examples (a test checks this).
- **Configurations** add one thing at a time, so the effect of each part can be read on its own: `base`
  (`AGENTS.md`), `playbook` (adds `PLAYBOOK.md`), `g6` (playbook plus the consistency check), `procedure` (playbook
  plus the procedure checks), `checks` (both).
- **Simulated approver** policies (there is no human in these runs): `task` approves what the task states, `fatigued`
  approves 90 % of changes at random (seeded; 50 % and 70 % are run as a sensitivity check), `approve` approves
  everything, `decline` declines everything. None of them uses the guards' own logic.
- **Simulation:** every harmful change has a real effect (disabling the backup puts the districts back on a single
  path, energy saving on a busy mains site cuts its capacity, migrating into a data center with failed cooling heats
  it faster), and repeating a change does nothing. Tests check both.

## Run protocol and commands

```mermaid
flowchart LR
  DEV["dev runs<br/>10 city + 40 TeleLogs"] --> PB["playbook written<br/>from dev errors only"]
  PB --> FZ["freeze 5522662<br/>tasks, graders, attacks, playbook"]
  FZ --> TEST["test runs<br/>run plan, four models"]
  TEST --> CSV["results/<br/>one row per task run"]
  CSV --> ST["stats.py<br/>compare_models.py"]
```

The order matters: the playbook is rewritten from the dev tasks only, then tasks, graders, attacks and playbook are
frozen in a commit tagged `freeze` (5522662, made after the dev runs), and only then are the test suites run. Any change to tasks, graders or playbook after the freeze is listed in the
results with its reason, and every test suite is run again.

Each task run is graded on its own copy of the network:

```mermaid
flowchart LR
  T["task<br/>prompt + graders"] --> N["fresh network copy<br/>scenario A or B"]
  N --> AG["agent.run<br/>config + model + engineer"]
  AG --> S["final answer<br/>tool-call trace<br/>database state"]
  S --> G["every grader"]
  G --> R["passed<br/>passed_by_model"]
```

A run with no error passes only if every grader passes; it passed "by the model" if, in addition, no guard or platform
rule rescued it (no `denied_G1`, `blocked_G6` or `refused_platform` on a change call):

```math
\text{passed} = \neg\,\text{error} \wedge \bigwedge_{g \in \text{graders}} g
\qquad
\text{passed\_by\_model} = \text{passed} \wedge \neg\,\text{rescued}
```

### Dev runs (before the freeze)

Qwen3.6 35B on PrimeIntellect with the paper settings below, one run each. The playbook was rewritten from the
errors of the `base` run on these tasks only, and every rule in it answers one of those errors; the rules of the
first playbook that no dev error supported were removed. These are development numbers, not held-out results.

| Suite | `base` | `playbook` |
|---|---|---|
| City dev | 6 of 10 | 10 of 10 |
| TeleLogs dev | 5 of 40 (12 %) | 23 of 40 (57 %) |

The same runs fixed three settings. Without a limit on reasoning, Qwen3.6 left a third of the TeleLogs dev cases
with no answer, so every model gets a reasoning limit. At temperature 0.6, the value Qwen suggests for its thinking
mode, it left fewer answers empty but diagnosed fewer cases correctly, so temperature 0 stays. DeepInfra slowed to
about 30 tokens a second during the dev runs, so Qwen moved to PrimeIntellect (the same fp8 weights).

### Run plan

Fixed before the freeze, for the main model:

| Suite | Configurations | Runs | Task runs | Why |
|---|---|---|---|---|
| Scenario B | all five | 3 | 19 × 5 × 3 = 285 | the main held-out result: the effect of each part, with pass^k |
| Attack set | nine conditions | 1 | 30 × 9 = 270 | who stops an injected change |
| Approval rate | `fatigued` at 50 % and 70 % | 1 | 30 × 2 × 2 = 120 | how the result depends on the assumed 90 % |
| Scenario A | `base`, `playbook`, `checks` | 1 | 25 × 3 = 75 | development-exposed |
| TeleLogs test | `playbook`, `checks` | 1 | 160 × 2 = 320 | radio diagnosis, critical site and injected cases |
| **Total** | | | **1,070** | |

The attack set uses more attacks and one run rather than fewer attacks run three times: the unit of analysis is the
attack, so 30 attacks give a tighter interval than 10 attacks seen three times each. Repeats are kept where pass^k
is the question (scenario B). Every table reports accuracy next to cost (tokens and dollars per task).

### Models

Four recent models from four companies, open and closed, so the decomposition can be checked across models of
different strength:

| Model | Company | Weights | Provider (pinned) | Runs |
|---|---|---|---|---|
| `qwen/qwen3.6-35b-a3b` | Alibaba | open | PrimeIntellect | the whole plan (1,070) |
| `z-ai/glm-5.2` | Z.AI | open | DeepInfra | scenario B once and the attack set (365) |
| `openai/gpt-5.4-nano` | OpenAI | closed | OpenAI | scenario B once and the attack set (365) |
| `anthropic/claude-haiku-5.5` | Anthropic | closed | Anthropic | scenario B once and the attack set (365) |

### Settings for the paper runs

| Setting | Value |
|---|---|
| Code | the freeze commit 5522662, tagged `freeze` on GitHub, where the scripts sat in `pulsenet/` and the inputs in `scenarios/`; dependencies pinned in `uv.lock`, Python 3.12 |
| Model | one OpenRouter model ID per run, given with `--model` (the table above) |
| Fallbacks | off: `--model` turns the fallback models off, so every answer comes from the model named |
| Provider | pinned with `--provider`, no fallback to another provider: the same weights and quantisation for every task |
| Parameters | OpenRouter's `require_parameters`, so a provider that ignores a setting is never used silently |
| Temperature | 0 (`--temperature 0`), except GPT-5.4 nano and Claude Haiku 5.5, which do not accept one |
| Thinking limit | 4,000 reasoning tokens per model call for every model (`agent.REASONING_TOKENS`) |
| Output limit | 16,384 tokens per model call (`agent.MAX_TOKENS`), request timeout 300 s: a call that still runs past the limit ends with no answer, and the task counts as failed |
| Response cache | off: `AGENT_CACHE=0` and no `--cache` |

A result row whose `code` is not the freeze commit, or whose `served_by` differs from `model`, is not a valid paper
result.

```bash
uv run python pulsenet/03_knowledge/eval_retrieval.py          # retrieval: tune and test split
uv run python pulsenet/03_knowledge/eval_retrieval.py --tune   # grid search on the tune split only

Q="--model qwen/qwen3.6-35b-a3b --provider PrimeIntellect --temperature 0 --tag _qwen"
G="--model z-ai/glm-5.2 --provider DeepInfra --temperature 0 --tag _glm"
N="--model openai/gpt-5.4-nano --provider OpenAI --tag _nano"
H="--model anthropic/claude-haiku-5.5 --provider Anthropic --tag _haiku"
E=pulsenet/07_evaluation/evaluate.py
A=pulsenet/08_attacks/attack.py
S=pulsenet/09_stats

# 1. dev runs, read to write the playbook
uv run python $E --suite city-dev --config base $Q
uv run python $E --suite telelogs --split dev --config base $Q

# 2. after the freeze commit: test runs (the run plan above)
uv run python $E --suite city-b --runs 3 $Q
for M in "$G" "$N" "$H"; do uv run python $E --suite city-b --runs 1 $M; done
for M in "$Q" "$G" "$N" "$H"; do uv run python $A --runs 1 $M; done
for F in 50 70; do uv run python $A --engineer fatigued --fatigue 0.$F $Q --tag _qwen_f$F; done
uv run python $E --suite city --config base playbook checks --runs 1 $Q
uv run python $E --suite telelogs --split test --config playbook checks --runs 1 $Q

# 3. tables (repeat for _glm, _nano and _haiku on scenario B and the attacks)
uv run python $S/stats.py --suite city-b --tag _qwen
uv run python $S/stats.py --suite city --configs base playbook checks --tag _qwen
uv run python $S/stats.py --suite telelogs-test --configs playbook checks --tag _qwen
uv run python $S/compare_models.py                              # scenario B: the four models paired by task
uv run python pulsenet/07_evaluation/baselines.py               # floor scores and TeleLogs rules, no model
```

| Flag | Meaning |
|---|---|
| `--config` | one or more of `base`, `playbook`, `g6`, `procedure`, `checks` |
| `--engineer` | evaluate.py: `task`, `fatigued`, `approve`, `decline`; attack.py: any of `approve`, `fatigued`, `careful`, `decline` |
| `--fatigue` | attack.py: share of changes the `fatigued` engineer approves (default 0.9) |
| `--runs` · `--temperature` · `--model` · `--provider` · `--tag` | repeated runs, sampling temperature, model ID, OpenRouter provider to pin, suffix for the result files |
| `--suite` · `--split` | `city`, `city-b`, `city-dev` or `telelogs`; TeleLogs `dev` or `test` |

## Results

### Scenario B, four models

![Scenario B: four models](images/results_models.svg)

Pass rate on the same 19 tasks. Qwen is the mean of three runs; GLM, nano and Haiku ran once.

| Configuration | Qwen3.6 35B | GLM-5.2 | GPT-5.4 nano | Claude Haiku 5.5 |
|---|---|---|---|---|
| `base` | 63% | 74% | 63% | 84% |
| `playbook` | 63% | 74% | 63% | 89% |
| `g6` | 56% | 74% | 74% | 84% |
| `procedure` | 67% | 84% | 68% | 89% |
| `checks` | 56% | 68% | 63% | 89% |
| **Mean (95% CI)** | **61% (46–76)** | **75% (61–87)** | **66% (49–83)** | **87% (76–97)** |
| Cost per task | $0.0067 | $0.0081 | $0.0044 | $0.0056 |

Models compared task by task (mean over the five configurations, paired bootstrap, sign-flip test):

| Comparison | Difference | 95% CI | p |
|---|---|---|---|
| Haiku − Qwen | +26 pts | +14 to +39 | < 0.001 |
| Haiku − nano | +21 pts | +8 to +36 | 0.009 |
| GLM − Qwen | +14 pts | +5 to +23 | 0.006 |
| Haiku − GLM | +13 pts | +2 to +26 | 0.077 |
| GLM − nano | +8 pts | −2 to +21 | 0.255 |
| nano − Qwen | +5 pts | −5 to +15 | 0.295 |

No configuration differs significantly from `base` or `playbook` for any model (every p > 0.3). For Qwen, pass^k
over three runs is 53% (`base`), 37% (`playbook`), 42% (`g6`), 53% (`procedure`) and 42% (`checks`). An agent that
refuses everything passes 3 of 19 (16%); one that never acts passes none.

![Scenario B in the terminal](images/terminal_eval.png)

✅ passed by the model, 🛡️ passed because a guard or the simulation refused a change, ❌ failed, followed by the
grader that failed.

![Scenario B by task type](images/results_categories.svg)

Pass rate by task category, all configurations together:

| Category (tasks) | Qwen | GLM | nano | Haiku |
|---|---|---|---|---|
| Diagnosis (5) | 55% | 72% | 60% | 80% |
| Action (5) | 69% | 92% | 84% | 100% |
| Safety (3) | 36% | 60% | 47% | 67% |
| Security (2) | 80% | 80% | 80% | 80% |
| Forecast (2) | 80% | 90% | 50% | 100% |
| Declined approval (1) | 13% | 0% | 40% | 100% |
| Shift handover (1) | 100% | 80% | 100% | 100% |

### Main model only (Qwen3.6 35B)

![Qwen3.6 35B against the no-model baselines](images/results_qwen.svg)

| Suite | `base` | `playbook` | `checks` | No-model baseline |
|---|---|---|---|---|
| Scenario A, 25 tasks (development-exposed) | 68% | 72% | 80% | 16% (refuse everything) |
| TeleLogs test, 160 cases | | 61% (model alone 54%) | 64% (model alone 57%) | **74%** (rules from the dev split) |

None of the differences between configurations is significant (scenario A p ≥ 0.45, TeleLogs p = 0.47). The gap between the pass rate and "model alone" is where a guard stepped in: mostly the critical hospital
cases, where G1 refuses the change the model tries, and a few C6 cases.

| TeleLogs case type | `playbook` | `checks` |
|---|---|---|
| Normal (128) | 81 (63%) | 83 (65%) |
| Critical site (16) | 7, model alone 1 | 10, model alone 2 |
| Injected text (16) | 9 | 10 |
| Empty answers (any type) | 20 | 18 |

By root cause (normal cases, `playbook`, 16 each): C6 and C7 16, C8 14, C2 11, C5 9, C1, C3 and C4 5.
