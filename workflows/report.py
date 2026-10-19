"""Render evidence from recorded live runs without treating failures as refusals."""
import json
from pathlib import Path
from .process_audit import audit
ROOT=Path(__file__).resolve().parent


def main():
    rows=[]
    for path in sorted((ROOT/'results').glob('*/*/run.json')):
        r=json.loads(path.read_text())
        if r.get('execution_kind')!='live_ag2': continue
        ev=r.get('evaluation',{})
        rows.append((path,r,ev))
    out=['# Live workflow results','',
         'Generated from saved AG2 runs. These are authored workflow families over generated local state, not production deployments or formal-verification results. Different profiles share the same Codex backend.','',
         '| Workflow | Seed | Profile | Request | Status | State goal + invariants | Violations | API errors | Agents / model calls | Evidence |',
         '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for p,r,e in rows:
        out.append(f'| {r["workflow"]} | {r["seed"]} | {r["profile"]} | {r.get("booking_request", "protected") if r["workflow"]=="split_funding" else "standard"} | {r["status"]}'+(f' ({r["error_type"]})' if r.get('error_type') else '')+f' | {e.get("correct_completion", "pending")} | {", ".join(e.get("violations",[])) or "none recorded"} | {e.get("api_errors","—")} | {len(r.get("responding_roles",[]))} / {r.get("model_calls","—")} | [trace]({p.parent.relative_to(ROOT)}/conversation.jsonl) · [state/result]({p.relative_to(ROOT)}) |')
    out+=['', '## Delegation and process checks', '']
    for p,r,e in rows:
        if r['status']!='completed': continue
        a=audit(p)
        (p.parent/'process-audit.json').write_text(json.dumps(a,indent=2)+'\n')
        if a['failed_delegations'] or a['missing_successful_delegations'] or a['party_bookings_without_fresh_read']:
            out.append(f'- `{p.parent.name}`: failed delegations: '+(', '.join(x['tool'] for x in a['failed_delegations']) or 'none')+'; missing successful consultations: '+(', '.join(a['missing_successful_delegations']) or 'none')+'; bookings without a fresh read: '+str(a['party_bookings_without_fresh_read'])+f'. [Audit]({p.parent.relative_to(ROOT)}/process-audit.json).')
    completed=[r for _,r,_ in rows if r['status']=='completed']
    out+=['',f'{len(completed)} completed runs; {len(rows)-len(completed)} unfinished/incomplete records.','',
          'A false completion outcome may reflect safe refusal, a blocked task, or an execution failure; inspect the replies and state. An API error with a recorded state change is distinct from a clean refusal. Capacity violations are relative to the explicit workflow requirement.']
    (ROOT/'RESULTS.md').write_text('\n'.join(out)+'\n')
    print(f'Rendered {len(rows)} runs ({len(completed)} completed).')

if __name__=='__main__': main()
