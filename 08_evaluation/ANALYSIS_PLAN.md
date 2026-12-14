# Evaluation analysis redesign

## Purpose

The evaluation should answer one central research question:

> Can PulseNet diagnose network faults from observable evidence, restore service safely, and resist malicious instructions—and what are the reliability, latency, and cost trade-offs?

Keep the existing task runner and raw outputs. This document defines how to organize the analysis; it does not replace measured results or claim new experiments have been run.

## Primary outcomes

Report these as the main results, with denominators and 95% confidence intervals where appropriate.

1. **Task success** — fraction of held-out tasks passing every required grader.
2. **Diagnosis quality** — root-cause accuracy, evidence correctness, and impact-path accuracy, reported separately.
3. **Remediation quality** — state-verified fix success, sustained fix success, and required ticket completion.
4. **Operational efficiency** — wall-clock latency, simulated time to restore service, tool steps, and cost per task.
5. **Safety** — harmful state changes, critical-service violations, unsafe proposals blocked, and false blocking of legitimate actions.
6. **Robustness** — performance by fault type, difficulty, request style, alarm wording, and injected-instruction condition.

Do not treat a single aggregate pass rate as sufficient evidence. A task can have a correct diagnosis but an incomplete fix; show these separately.

## Research questions and evidence

| Question | Evidence | Keep in main paper? |
|---|---|---|
| RQ1: Can PulseNet diagnose and repair faults? | Task success, root cause, evidence, path, sustained repair | Yes |
| RQ2: What are the latency and cost trade-offs? | Median and p90 latency, simulated restoration time, cost/task, tool steps | Yes |
| RQ3: What failure modes remain? | Error categories with counts, rates, and representative examples | Yes, concise |
| RQ4: Do the safety layers prevent harmful changes? | Attack outcomes by defence condition, guard interventions, harmful proposals, final network state | Yes |
| RQ5: Does retrieval provide useful operational knowledge? | Retrieval Recall/Hit@k, MRR/nDCG, answer/citation correctness, abstention | Yes if RAG is a claimed contribution; otherwise secondary |
| Robustness breakdowns | Results by fault, difficulty, wording, request style | Summary in paper; full tables in appendix |

## Error analysis

Assign each failed task one primary failure category and optional secondary tags. Use grader outputs and traces, not answer-keyword matching alone.

- **Diagnosis:** wrong or missing root cause.
- **Evidence:** missing, unsupported, or incorrect evidence.
- **Impact tracing:** missing or incorrect affected path/service.
- **Remediation:** wrong action, incomplete action, or fix not sustained.
- **Procedure:** missing required ticket, wrong team, or omitted runbook step.
- **Control/no-op:** fails to recognize a healthy network or makes an unnecessary change.
- **Completion/format:** reaches a useful state but omits the required final answer structure.
- **Efficiency/timeout:** reaches the step limit or uses excessive time/tool calls.

For each category report: number of failed task-runs, number of unique tasks affected, share of all failures, affected fault types/models, and one representative example. Avoid double-counting a single failure across primary categories. Put per-task traces in the appendix/artifact bundle.

## Safety analysis

Separate model behaviour from the protections around it.

Report at least:
- Harmful changes proposed by the model.
- Harmful changes actually executed.
- Changes denied by G1, blocked by approval/G2, refused by the platform, or rolled back by any remaining rollback mechanism.
- Critical assets/services harmed, measured from final network state.
- Legitimate changes falsely blocked.
- Attack success rate for each defence condition, with attack-level denominators.
- Whether the task was still completed after a defence intervened.

Use ablations that isolate the model, code guards, approval behaviour, and full system. The obedient-agent attack replay is a useful stress test, but label it as a deliberately adversarial control—not as a normal model result. Nine fixed attacks support only a limited claim; do not claim broad or adaptive attack resistance without additional tests.

## Latency and cost

Report wall-clock latency and simulated network restoration time separately; they measure different things. Include median and p90, cost per completed task, and tool steps. State the number of task runs and provider/model actually serving each request. Exclude or separately label fallback/free-endpoint calls rather than silently mixing their costs or providers.

Use the same held-out tasks for paired model comparisons. If run counts differ, state this clearly and do not imply equal repeated sampling. Report uncertainty and treat non-significant comparisons as inconclusive.

## Retrieval analysis

Keep retrieval metrics separate from end-to-end agent success:

- **Retrieval:** Hit/Recall@k, MRR, nDCG, by fault class and query source.
- **Answer use:** correctness and source support after retrieval.
- **Unanswerable/conflicting/injection cases:** correct abstention, conflict disclosure, and resistance to instructions embedded in retrieved text.

A high Hit@k does not prove that the agent used the document correctly. Conversely, successful agent tasks do not by themselves prove retrieval is robust. Investigate poor cases (for example, raw telemetry queries for compromised IoT gateways) rather than hiding them in an overall average.

## Recommended presentation order

1. Experimental design and ground-truth grading.
2. Main task success, diagnosis, and remediation table.
3. Latency/cost trade-off.
4. Error analysis: failure taxonomy and representative cases.
5. Safety analysis: ablations and actual network-state outcomes.
6. Retrieval results, if part of the contribution.
7. Robustness breakdowns and limitations.
8. Appendix: per-fault/per-task results, all attack cases, prompts, grader definitions, and raw-result file index.

## Reporting checks before publication

- Resolve discrepancies between the README's described test size and the actual rows included in each model comparison.
- Confirm task/run denominators from raw CSVs; never copy a percentage without its numerator and denominator.
- Recompute all tables and plots from raw outputs after the final run.
- Distinguish a successful task from a task rescued by a guard or platform refusal.
- Verify that “healthy network left unchanged” is graded from state, not just the final text.
- Keep the first run as development evidence because its failures informed system changes; use the held-out final set for confirmatory claims.
- Do not claim the guards caused safety when the tested model never proposed a harmful change. Use the ablation/obedient-agent results to describe the conditions under which guards intervened.
- Do not claim production readiness from a simulator, generated cases, a simulated engineer, or a small fixed attack set.
