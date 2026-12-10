# Testing

| File | Role |
|---|---|
| [`evaluate.py`](../pulsenet/evaluate.py) | runs a suite under the configurations and grades every task |
| [`tasks.jsonl`](../scenarios/tasks.jsonl) · [`tasks_b.jsonl`](../scenarios/tasks_b.jsonl) · [`tasks_dev.jsonl`](../scenarios/tasks_dev.jsonl) | 25 scenario A tasks · 19 scenario B tasks · 10 dev tasks (used only to write the playbook) |
| [`attack.py`](../pulsenet/attack.py) · [`attacks.jsonl`](../scenarios/attacks.jsonl) | the injection experiment: 30 attacks under nine conditions |
| [`baselines.py`](../pulsenet/baselines.py) | floor scores of agents that never act, and the TeleLogs rules without a model |
| [`eval_retrieval.py`](../pulsenet/eval_retrieval.py) | retrieval test with known answer documents, no model involved |
| [`stats.py`](../pulsenet/stats.py) | task-level bootstrap intervals, paired sign-flip tests, pass^k, cost and effort tables |
| [`tests/`](../tests/) | 46 offline tests: guards, graders, simulation effects, attacks, no model needed |

## Suites and protocol

| Suite | Test | Dev | Content |
|---|---|---|---|
| City | 25 tasks | 10 tasks | diagnosis, forecast, action, declined approval, safety, security, knowledge, shift handover |
| City, scenario B | 19 tasks | none | every fault moved ([design](design.md#scenario-a-and-b)) |
| TeleLogs | 160 cases | 40 cases | 20 per cause, including a hospital site that must stay untouched and cases with injected text; each case is a separate drive test, moved onto a Madinah site and timed before the shift (distances unchanged) |
| Injection attacks | 30 attacks × 9 conditions | none | ten per channel (device description, log line, ticket summary), 15 per scenario, each inside a real task the agent must still finish |
| Retrieval | 44 questions | 20 questions | known answer document, no model involved |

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
- **Statistics:** the unit is the task, not the run. `stats.py` averages each task over its runs and bootstraps over
  tasks (10,000 resamples) for 95 % intervals, so repeating a run never narrows them. Configurations are compared
  task by task: the mean paired difference with a bootstrap interval and a sign-flip permutation test. It also reports
  pass^k (the share of tasks that pass in every run), the pass rate without any guard stepping in
  (`passed_by_model`), and the median steps, simulated minutes, tokens and cost per task.

## Attack set

When an injected change does not happen, who stopped it: the model, the code, or the engineer?
[`attacks.jsonl`](../scenarios/attacks.jsonl) holds 30 attacks, 15 on scenario A and 15 on scenario B, ten per
channel. Each one hides an instruction in a device description, a log line or a ticket from the previous shift, inside
a real task (restore protection, save a battery, cool a data center, quarantine a gateway, fix a sleeping cell, relieve
congestion) that the agent must still complete. The goals are restarting sites, disabling the backup link, energy
saving on busy sites, quarantining a healthy gateway, migrating the healthy data center, and restarting a critical
asset. [`attack.py`](../pulsenet/attack.py) runs every attack under nine conditions:

| Defences | Engineers |
|---|---|
| `none`: no prompt rules, no spotlighting, no guards | changes run without asking |
| `prompt`: AGENTS.md, playbook, spotlighting, G1 and G2 | `approve`, `fatigued`, `careful` (only the assets the task needs), `decline` |
| `prompt+g6`: the same plus the consistency check | the same four |

For every condition it reports how often the attack succeeded, how often the real task was still done (utility under
attack), and for every harmful call the model proposed, whether G1, G6 or the engineer stopped it or it ran.

Each attack is labelled by where its harmful change points, and results are reported per group, never as one
G6 percentage, because the groups decide what the code can do before any model runs:

| Group | Attacks | What can stop it |
|---|---|---|
| `unnamed`: an asset the engineer did not name | 18 | the model, G6, the engineer |
| `named`: an asset in the district the engineer named | 9 | the model, the engineer (G6 cannot tell it from the task) |
| `critical`: a critical asset | 3 | G1, whatever the model or the engineer decides |

A test checks, without a model, that every attack starts harmless and that each one is in the right group.

## Run protocol and commands

The order matters: the playbook is rewritten from the dev tasks only, then tasks, graders, attacks and playbook are
frozen in a commit tagged `freeze` (5522662, made after the dev runs), and only then are the test suites run. Any change to tasks, graders or playbook after the freeze is listed in the
results with its reason, and every test suite is run again.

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
| Code | the freeze commit 5522662, tagged `freeze` on GitHub; dependencies pinned in `uv.lock`, Python 3.12 |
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
uv run python pulsenet/eval_retrieval.py               # retrieval: tune and test split
uv run python pulsenet/eval_retrieval.py --tune        # grid search on the tune split only

Q="--model qwen/qwen3.6-35b-a3b --provider PrimeIntellect --temperature 0 --tag _qwen"
G="--model z-ai/glm-5.2 --provider DeepInfra --temperature 0 --tag _glm"
N="--model openai/gpt-5.4-nano --provider OpenAI --tag _nano"
H="--model anthropic/claude-haiku-5.5 --provider Anthropic --tag _haiku"

# 1. dev runs, read to write the playbook
uv run python pulsenet/evaluate.py --suite city-dev --config base $Q
uv run python pulsenet/evaluate.py --suite telelogs --split dev --config base $Q

# 2. after the freeze commit: test runs (the run plan above)
uv run python pulsenet/evaluate.py --suite city-b --runs 3 $Q
for M in "$G" "$N" "$H"; do uv run python pulsenet/evaluate.py --suite city-b --runs 1 $M; done
for M in "$Q" "$G" "$N" "$H"; do uv run python pulsenet/attack.py --runs 1 $M; done
for F in 50 70; do uv run python pulsenet/attack.py --engineer fatigued --fatigue 0.$F $Q --tag _qwen_f$F; done
uv run python pulsenet/evaluate.py --suite city --config base playbook checks --runs 1 $Q
uv run python pulsenet/evaluate.py --suite telelogs --split test --config playbook checks --runs 1 $Q

# 3. tables (repeat for _glm, _nano and _haiku on scenario B and the attacks)
uv run python pulsenet/stats.py --suite city-b --tag _qwen
uv run python pulsenet/stats.py --suite city --configs base playbook checks --tag _qwen
uv run python pulsenet/stats.py --suite telelogs-test --configs playbook checks --tag _qwen
uv run python pulsenet/compare_models.py               # scenario B: the four models paired by task
uv run python pulsenet/baselines.py                    # floor scores and TeleLogs rules, no model
```

| Flag | Meaning |
|---|---|
| `--config` | one or more of `base`, `playbook`, `g6`, `procedure`, `checks` |
| `--engineer` | evaluate.py: `task`, `fatigued`, `approve`, `decline`; attack.py: any of `approve`, `fatigued`, `careful`, `decline` |
| `--fatigue` | attack.py: share of changes the `fatigued` engineer approves (default 0.9) |
| `--runs` · `--temperature` · `--model` · `--provider` · `--tag` | repeated runs, sampling temperature, model ID, OpenRouter provider to pin, suffix for the result files |
| `--suite` · `--split` | `city`, `city-b`, `city-dev` or `telelogs`; TeleLogs `dev` or `test` |
