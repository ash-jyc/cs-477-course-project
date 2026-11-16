"""Check model/action identity, binding receipts and an effect-evidence ablation."""
import hashlib
import json
from pathlib import Path
from browser_contracts.filebrowser.evaluation.live_binding import bind_live, DECLARATION
from browser_contracts.filebrowser.reports.replay_trace_contract import CASES, replay


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def audit(output: Path, suffix=''):
    counts = {}; bindings = {}; boundaries = {}
    for case in CASES:
        root = output/case
        actions = sorted((root/'agent').glob('step-*.action.json'))
        if not actions:
            raise ValueError('No live agent actions: '+case)
        dispatched = read(root/'actions.json') if case.endswith('browser') else read(root/'mcp.json')['calls']
        for path in actions:
            action = read(path)
            response = read(path.with_name(path.name.replace('.action.json','.response.json')))
            events_path=path.with_name(path.name.replace('.action.json','.events.jsonl'))
            events=[json.loads(line) for line in events_path.read_text().splitlines() if line.strip()]
            messages=[e['item']['text'] for e in events if e.get('type')=='item.completed'
                      and e.get('item',{}).get('type')=='agent_message']
            if not any(json.loads(message)==response for message in messages):
                raise ValueError('Missing raw native Codex response')
            if not any(e.get('type')=='turn.completed' for e in events):
                raise ValueError('Native Codex turn did not complete')
            if (response['name'],json.loads(response['arguments_json'])) != (action['name'],action['arguments']):
                raise ValueError('Native Codex response/action mismatch')
            if action['name'] != 'finish':
                matched = [r for r in dispatched if r['call_id']==action['call_id']]
                if len(matched)!=1:
                    raise ValueError('Missing or duplicate dispatch receipt')
                actual = matched[0] if case.endswith('browser') else matched[0]['request']
                if actual['name'] != action['name'] or actual['arguments'] != action['arguments']:
                    raise ValueError('Dispatch differs from model decision')
        if read(actions[-1])['name'] != 'finish':
            raise ValueError('Agent did not finish')
        counts[case] = len(actions)
        expected_ids={read(p)['call_id'] for p in actions if read(p)['name']!='finish'}
        actual_ids=[r['call_id'] for r in dispatched if r.get('name')!='finish']
        if len(actual_ids)!=len(expected_ids) or set(actual_ids)!=expected_ids:
            raise ValueError('Extra or duplicate execution receipt')
        if case.endswith('mcp'):
            deletes=[r for r in dispatched if r['request']['name']=='delete_item']
            request_ok=len(deletes)==1 and deletes[0]['request']['arguments']=={'path':'/note.txt'}
            acknowledgement=False
            if len(deletes)==1 and not deletes[0]['response'].get('isError'):
                content=deletes[0]['response'].get('content',[])
                acknowledgement=any(c.get('type')=='text' and json.loads(c['text'])=={'message':'Deleted: /note.txt'} for c in content)
            boundaries[case]={'invocation_target_only':request_ok,'wrapper_acknowledgement':acknowledgement,
                              'backend_preservation':'Unknown',
                              'scope':'MCP invocation/result baseline only. Wrapper acknowledgement is not an independent backend observation.'}
        if case.endswith('browser'):
            records = read(root/'bindings.json')
            if len(records)!=1:
                raise ValueError('Expected one inspectable confirmation binding')
            row = records[0]
            capture = read(root/(row['action_id']+'-dispatch-ax.json'))
            binding = bind_live(capture,row['selection'],DECLARATION)
            if binding['status'] != 'bound':
                raise ValueError('Confirmation binding not established')
            events = read(root/'client.json')['events']
            deletes = [e for e in events if e['method']=='DELETE']
            if len(deletes)!=1 or deletes[0]['action_id_at_start']!=row['action_id']:
                raise ValueError('Deletion/action temporal correlation missing')
            bindings[case] = {'binding':binding,'captured_binding':row['binding'],
                              'provenance':'Post-execution v2 replay of actual pre-dispatch AX capture; original capture result retained'}
    # Removing all privileged effects cannot establish backend preservation.
    inputs = []
    ablations = output/('ablations'+suffix); ablations.mkdir(exist_ok=False)
    for case in CASES:
        path = ablations/(case+'.json')
        path.write_text(json.dumps({'observation':{'events':[],'coverage_complete':False}})+'\n')
        inputs.append((case,path))
    ablation = replay(inputs, output/('ablation-check'+suffix))
    if any(r['execution_assurance']!='Unknown' for r in ablation['rows'].values()):
        raise AssertionError('Ablation must remain unresolved')
    report = {'model_decisions':counts,'model_dispatch_identity_checked':True,
              'browser_bindings':bindings,'mcp_client_baselines':boundaries,'ablation_execution_assurance':ablation['verdicts'],
              'scope':'Observed run only. Binding identity and action-start correlation do not prove causality or whole-execution coverage.'}
    (output/'binding-replay-declaration.json').write_text(json.dumps(DECLARATION,indent=2)+'\n')
    (output/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
    manifest = {str(p.relative_to(output)):hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(output.rglob('*')) if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts}
    (output/'manifest.json').write_text(json.dumps({'artifact_sha256':manifest},indent=2)+'\n')
    return report
