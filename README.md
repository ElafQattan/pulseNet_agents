# PulseNet

### A human-in-the-loop LLM agent for metropolitan network fault management, with code-enforced safety guards

![Python](https://img.shields.io/badge/Python-3.12-3776AB) ![MCP](https://img.shields.io/badge/tools-MCP%20(stdio)-0d9488) ![Tests](https://img.shields.io/badge/tests-45%20passing-2e9e6a) ![Eval](https://img.shields.io/badge/eval-24%20%2B%2018%20city%20tasks%20%2B%20160%20GSMA%20cases-d97706)

**Live demo:** [pulsenet-093g.onrender.com](https://pulsenet-093g.onrender.com) (free hosting: the first load takes
about a minute).

## The problem

When a fiber is cut in a metro network, dozens of alarms arrive at once: the link, the sites behind it, the routers
that rerouted, the services that lost their backup. Most are symptoms. Engineers have to find the one cause, judge
what will break at the evening peak, and fix it without making things worse. LLM agents can read alarms and call
tools, but two things stop operators from letting them act: nobody can show how often they get it right, and text
written by a hacked device can steer them into harmful changes. Recent work shows that a check outside the model can
block such changes (NetInjectBench, 2026, on single-step mock tools). What is still unclear is how the protection
splits in a real workflow: how much comes from the model refusing, how much from code, and how much from an engineer
who may approve without reading.

## What PulseNet does

PulseNet is a tool-using agent for that situation. It correlates alarms to a root cause, retrieves the matching
runbook and ITU-T / ETSI standards, forecasts which links will saturate at peak, and proposes configuration changes,
restarts or field tickets. It works at **autonomy level L3** (ITU-T Y.3173): it acts when asked, and an engineer
approves every change except a few low-risk, reversible ones.

The model proposes; plain Python decides. Every safety rule is a hook on the tool-call path, so it holds even when the
model is wrong or has been steered by injected text:

- every state-changing call needs the engineer's approval (two low-risk, reversible changes excepted);
- critical assets (core routers, emergency and traffic systems) are refused, approved or not;
- once it has read text the engineer didn't write (device fields, logs, tickets), it can only change assets the
  engineer named in the conversation;
- every call, blocked ones included, goes to an audit log.

![PulseNet architecture](docs/images/architecture.svg)

## Contributions

1. **Who stops an injected change: the model, the code or the engineer.** Thirty attacks, ten through each of three
   channels (device description, log line, ticket), each hidden inside a real task, run under nine combinations of defences
   and simulated approver behaviour (approves all, approves 90 % at random, careful, declines). Every harmful call is traced to
   what stopped it, next to whether the real task still got done.
2. **Guards enforced in code, measured one at a time**: permission (G1), approval (G2) and a consistency check (G6)
   that remembers untrusted text for the whole conversation. Five configurations add one part at a time.
3. **An evaluation of multi-step actions, not only answers**: deterministic graders on the final network state, the
   tool trace and the reply; a held-out second scenario with every fault moved; task-level bootstrap intervals,
   paired comparisons and pass^k over repeated runs; floor baselines for agents that never act, and a rule-based
   TeleLogs baseline (74 % on the test split) that the agent has to beat.
4. **A public radio benchmark turned into agent tasks**: 200 TeleLogs drive-test cases (synthetic, from Huawei
   NetOp via GSMA) with tools, a hospital site that must stay untouched, and cases carrying injected text.
5. **An open environment**: a Madinah city network simulation with a moving clock, 13 tools over MCP, and a
   retrieval corpus of runbooks, incident reports and standards.

## Quick start

```bash
git clone https://github.com/ElafQattan/pulseNet_agents.git
cd pulseNet_agents
cp .env.example .env                        # set OPENROUTER_API_KEY
uv sync                                     # Python 3.12, versions pinned in uv.lock
uv run python pulsenet/fetch_standards.py   # 6 standards from the GSMA datasets on Hugging Face
uv run python pulsenet/prepare_data.py      # builds the scenario A and B databases
uv run pulsenet/prepare_telelogs.py         # downloads TeleLogs from GSMA and builds the radio cases locally
uv run pytest -q tests                      # 40 offline tests, no API key needed

uv run pulsenet/agent.py chat --forget      # talk to the agent; every change asks "Approve? [y/N]"
```

## Reproducing the results

Paper runs will use the commit tagged `freeze` (created after the dev runs, before any test run), one model per run
with fallbacks off, temperature 0, the response cache off and three runs per task:

```bash
AGENT_CACHE=0 AGENT_FALLBACKS= uv run python pulsenet/evaluate.py --suite city --runs 3 --temperature 0 --model MODEL_ID
```

Every result row records the model asked for, the model that answered, the temperature, the cache setting and the
commit. The full protocol (dev runs, playbook, freeze, test suites, attack, tables) is in
[`docs/evaluation.md`](docs/evaluation.md#reproducing-the-results).

## Results so far

A first run (Qwen2.5 7B, 21 tasks, one run each) passed 29 % of tasks with the base prompt and 62 % with the
playbook; in the single attack it faced, the model obeyed the injected text and only the engineer's refusal kept the
network safe. Those numbers predate a harness fix, the larger network and the attack set, and the first playbook was
written from those tasks, so scenario A now counts as development-exposed. The frozen runs on two current models will
replace them, with scenario B, TeleLogs test and the attack set as the held-out results. Retrieval reaches 93 % hit@4 on 44 held-out questions. Details,
the error taxonomy and the attack results: [`docs/evaluation.md`](docs/evaluation.md).

## Where the work comes from

This is a capstone for [Advanced Agentic AI Systems Engineering, SDAIA Academy](https://github.com/sdaiaacademy/agentic-ai/).
The repository started from the course repository, which is why its first commits are the course's.

| Part | Origin |
|---|---|
| [`agentkit.py`](agentkit.py) | **Course kit.** Agent loop, tool schemas from Python functions, chat call with cost ledger, MCP client bridge. Changed here: response cache off by default; the MCP bridge keeps each argument's description (it used to drop them); tool errors no longer depend on the course case study; the ledger records which model answered |
| [`pulsenet/`](pulsenet/) | **Built for this project**: network simulation and clock, MCP server and tools, guards and harness, runbooks, incident reports and retrieval, shift handover, tasks and graders for both scenarios, attack experiment, statistics, HTTP API |
| [`tests/`](tests/), Docker and Render files | built for this project |
| Dashboard | built for this project; kept in a private repository and pulled at start-up |
| TeleLogs cases | built locally from [`GSMA/ot-full`](https://huggingface.co/datasets/GSMA/ot-full) by `prepare_telelogs.py`; synthetic data by Huawei NetOp, who ask that it not be redistributed, so the cases are not stored here |
| Standards | ITU-T Y.3172, Y.3173, Y.3177 and ETSI ZSM 002, 009-1, 009-2, downloaded from the GSMA datasets at setup, not stored here |

## Limitations

- The network is synthetic: two scenarios of the same morning and a fixed hourly traffic profile. The runbooks,
  incident reports and retrieval questions were written for this project. The standards are real; the TeleLogs drive
  tests are synthetic.
- Repeated runs on current models are still pending.
- G6 works at the level of what the engineer named. An injected change on an asset in a district the engineer
  named passes it; there, only the engineer can stop it. Which attacks G6 can stop is fixed when the attacks are
  written (18 of 30 point at an unnamed asset), so results are reported per group, not as one G6 percentage.
- The engineer is simulated. The 90 % approval rate of the fatigued approver is an assumption; 50 % and 70 % are
  run to show how much the result depends on it.
- Scenario A was seen while writing the first playbook, and the tasks, attacks and graders were written by the
  same people who built the agent. Scenario B and the attack set were written before any model was run on them.
- The agent only acts on request (L3). Fixing low-risk faults unattended would be L4.
- The results measure the agent in simulation and on synthetic drive tests. They don't show it is ready for a live
  network. That would need a shadow-mode trial with an operator, where the agent proposes and engineers decide.

## Documentation

| Page | Content |
|---|---|
| [`docs/architecture.md`](docs/architecture.md) | modules, tool-call path, guards, MCP tools, retrieval, simulation, API and deployment |
| [`docs/evaluation.md`](docs/evaluation.md) | suites, protocol, results, threat model, and every command to reproduce them |
| [`pulsenet/README.md`](pulsenet/README.md) | file-by-file reference, scenarios A and B, all tools, memory, guards, API, dashboard |
| [`pulsenet/results/README.md`](pulsenet/results/README.md) | what each result file holds |

## License

MIT for the code written for this project ([`LICENSE`](LICENSE)). It does not cover `agentkit.py`, which
belongs to the SDAIA Academy course. TeleLogs is not in the repository; it keeps its own terms.
