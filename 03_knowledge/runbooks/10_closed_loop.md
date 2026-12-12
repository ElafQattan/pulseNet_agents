---
id: RB-10
title: How to work an incident (closed loop)
keywords: closed loop, method, root cause, correlation, many alarms one cause, monitor analyse plan execute verify, MAPE-K, autonomy level, alarm storm
faults: 
---
# How to work an incident (closed loop)

Autonomous network work, from IBM's MAPE-K loop to TM Forum's autonomy levels and ITU-T Y.3173, describes the same
loop: monitor, analyse, decide, execute, verify. At **intelligence level L3** of Y.3173 the system collects data and
executes, analysis and decisions are shared with the engineer, and the engineer sets the goals (the intents).

1. **Monitor:** alarms by severity and which goals are currently violated.
2. **Analyse:** an alarm storm usually has one cause. Correlate by **time** (alarms in the same minute), **place**
   (same duct, same power feeder, same building) and **topology** (everything behind one failed element). Name the
   root cause, not the symptoms.
3. **Decide:** find the runbook and any past incident that looks the same; forecast the next peak; check the blast
   radius of each change you consider.
4. **Execute:** propose the change; it runs only after approval.
5. **Verify:** read the element again and re-check the goals. Report what is fixed and what is still open.

## In PulseNet
Monitor `get_overview`, `check_intents`; analyse `search_logs`, `trace_path`; decide `search_knowledge`, `forecast`,
`impact_of`; verify by reading again and `check_intents`.
