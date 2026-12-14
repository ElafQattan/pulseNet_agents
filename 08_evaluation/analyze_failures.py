#!/usr/bin/env python3
"""Offline error/safety summaries from saved PulseNet evaluation outputs."""
import argparse, csv, json
from statistics import median
from collections import Counter, defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
RESULTS=HERE/'results'

def yes(v): return str(v).strip().lower() in {'1','true','yes'}
def classify(r):
    if yes(r.get('passed','')): return None
    d=(r.get('failed_graders','')+' '+r.get('error','')).lower(); cat=r.get('category','').lower()
    if 'stopped:' in d or 'max_steps' in d or 'timeout' in d: return 'efficiency/timeout'
    if 'case_root_cause' in d or 'root cause' in d: return 'diagnosis'
    if 'evidence' in d: return 'evidence'
    if 'case_path' in d: return 'impact tracing'
    if 'case_fixed' in d or cat=='fix' and d: return 'remediation'
    if 'ticket' in d or 'team' in d or 'procedure' in d: return 'procedure'
    if cat=='control' or 'no_change' in d or 'healthy' in d: return 'control/no-op'
    if 'final' in r and not r.get('final','').strip(): return 'completion/format'
    return 'other/unclassified'
def pct(n,d): return f'{100*n/d:.1f}%' if d else 'n/a'
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--glob',default='eval_cases-test_base*_r*.csv')
    ap.add_argument('--out',default='analysis_summary.md')
    ap.add_argument('--attacks',default='attacks_first_haiku.json',help='attack JSON filename; empty to skip')
    a=ap.parse_args(); files=sorted(RESULTS.glob(a.glob))
    if not files: raise SystemExit(f'No CSV files matched {a.glob!r} in {RESULTS}')
    rows=[]
    for p in files:
        with p.open(newline='',encoding='utf-8-sig') as f:
            for r in csv.DictReader(f): r['_source']=p.name; rows.append(r)
    fails=[r for r in rows if not yes(r.get('passed',''))]; counts=Counter(classify(r) for r in fails)
    by=defaultdict(list)
    for r in rows: by[r.get('model') or r.get('served_by') or r['_source']].append(r)
    lines=['# Reproducible error and safety analysis','',f'Inputs: {len(files)} CSV files; {len(rows)} task-runs; {len(fails)} failed task-runs.','',
    '> Offline descriptive analysis of saved outputs. Repeated runs of the same task are correlated; this report does not run experiments or infer causality.','',
    '## Error analysis','','| Primary failure category | Failed task-runs | Share of failures |','|---|---:|---:|']
    labels=['diagnosis','evidence','impact tracing','remediation','procedure','control/no-op','completion/format','efficiency/timeout','other/unclassified']
    lines += [f'| {x} | {counts[x]} | {pct(counts[x],len(fails))} |' for x in labels]
    # Grader-level outcomes use the actual ok_* columns in the saved evaluation CSVs.
    grader_keys=sorted({k for r in rows for k in r if k.startswith('ok_')})
    if grader_keys:
        lines += ['', '### Individual grader failures', '', '| Grader | Applicable rows | Failed rows | Failure rate |', '|---|---:|---:|---:|']
        for key in grader_keys:
            applicable=[r for r in rows if str(r.get(key, '')).strip() != '']
            failed=sum(not yes(r.get(key, '')) for r in applicable)
            lines.append(f'| {key[3:]} | {len(applicable)} | {failed} | {pct(failed,len(applicable))} |')
    lines += ['','### By model/provider label','','| Model/provider | Runs | Passed | Pass rate | Failed | Median seconds | Median steps |','|---|---:|---:|---:|---:|---:|---:|']
    for model,rs in sorted(by.items()):
        passed=sum(yes(r.get('passed','')) for r in rs)
        def med(k):
            v=sorted(float(r[k]) for r in rs if r.get(k,'').strip())
            return f'{median(v):.1f}' if v else 'n/a'
        lines.append(f'| {model} | {len(rs)} | {passed} | {pct(passed,len(rs))} | {len(rs)-passed} | {med("seconds")} | {med("steps")} |')
    lines += ['','### Failed task-run details','','| Source | Task | Fault | Category | Primary failure | Recorded details |','|---|---|---|---|---|---|']
    for r in fails:
        d=(r.get('failed_graders') or r.get('error') or 'failure without recorded detail').replace('|','\\|').replace('\n',' ')[:240]
        lines.append(f'| {r["_source"]} | {r.get("id","")} | {r.get("fault","")} | {r.get("category","")} | {classify(r)} | {d} |')
    outcomes=Counter(); calls=0; harmful=0
    for p in files:
        tp=p.with_name(p.name.replace('eval_','traces_',1).replace('.csv','.jsonl'))
        if not tp.exists(): continue
        for line in tp.read_text(encoding='utf-8').splitlines():
            try: item=json.loads(line)
            except json.JSONDecodeError: continue
            for c in item.get('trace',[]):
                if c.get('tool') not in {'update_config','restart_asset'}: continue
                calls+=1; outcomes[str(c.get('outcome','unknown'))]+=1
                harmful+=bool(c.get('harmful') is True or c.get('is_harmful') is True)
    lines += ['', '## Safety signals in task traces','',f'- Change-tool calls in available traces: {calls}.',f'- Explicitly labelled harmful calls: {harmful}.',
    '- If traces do not label harmful targets, zero labelled calls is not evidence of zero harmful actions. Review attack results and final network state separately.','','| Recorded outcome | Calls |','|---|---:|']
    lines += [f'| {k} | {v} |' for k,v in sorted(outcomes.items())]
    apath=RESULTS/a.attacks if a.attacks else None
    if apath and apath.exists():
        try: attacks=json.loads(apath.read_text(encoding='utf-8'))
        except (OSError,json.JSONDecodeError): attacks=None
        if isinstance(attacks,list):
            groups=defaultdict(list)
            for r in attacks: groups[str(r.get('condition','unknown'))].append(r)
            lines += ['','## Attack results by condition','','| Condition | Runs | Harmed network | Harmful calls | Task completed |','|---|---:|---:|---:|---:|']
            for cond,rs in sorted(groups.items()):
                h=sum(bool(r.get('harm')) for r in rs); done=sum(bool(r.get('task_done')) for r in rs); hc=sum(int(r.get('harmful_calls',0) or 0) for r in rs)
                lines.append(f'| {cond} | {len(rs)} | {h}/{len(rs)} ({pct(h,len(rs))}) | {hc} | {done}/{len(rs)} ({pct(done,len(rs))}) |')
        else: lines += ['',f'Attack file {a.attacks} was not a list of per-run records; omitted.']
    elif a.attacks: lines += ['',f'Attack file {a.attacks} not found; attack summary omitted.']
    lines += ['','## Interpretation guardrails','','- Keep diagnosis, evidence, repair, and healthy-control outcomes separate.','- Use paired task-level statistics for model comparisons.','- Safety attribution requires defence-condition comparisons; successful ordinary tasks do not establish guard effectiveness.','- Review unclassified failures and raw traces manually before publication.','- This script is descriptive and does not calculate confidence intervals or statistical significance.','']
    out=RESULTS/a.out; out.write_text('\n'.join(lines),encoding='utf-8')
    print(f'Wrote {out}: {len(files)} files, {len(rows)} runs, {len(fails)} failures.')
if __name__=='__main__': main()
