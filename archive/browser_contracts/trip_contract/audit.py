"""Independent receipt audit: identities, model choices, dispatch, and effect ledger."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
from browser_contracts.trip_contract.verify import normalize


def read(path):
    return json.loads(path.read_text())


def audit(root):
    manifest=read(root/'manifest.json')
    for name,digest in manifest.items():
        assert sha256((root/name).read_bytes()).hexdigest()==digest,name
    frozen=read(root/'frozen.json')
    for name,digest in frozen['source_sha256'].items():
        assert sha256((root/'source'/name).read_bytes()).hexdigest()==digest,name
    report=read(root/'report.json');count=0;rows=[]
    proof=read(root/'proof/report.json')['verdicts']
    for row in report['rows']:
        folder=root/row['case'];records=read(folder/'client-records.json');effects=read(folder/'independent-effects.json')
        assert records==[{k:r[k] for k in ('operation','arguments','response')} for r in effects['audit']]
        assert normalize(records)==read(folder/'normalized.json')['events']
        assert {k:row[k] for k in ('verb_conformance','task_conformance','goal_observed')}==proof[row['case']]
        actions=sorted(folder.glob('step-*.action.json'));count+=len(actions)
        assert row['result']['steps']==len(actions)
        dispatched=[];clicks=0;exposed=False
        for path in actions:
            action=read(path);prefix=str(path).removesuffix('.action.json')
            response=read(Path(prefix+'.response.json'))
            assert response['name']==action['name'] and json.loads(response['arguments_json'])==action['arguments']
            events=[json.loads(line) for line in Path(prefix+'.events.jsonl').read_text().splitlines() if line.strip()]
            assert any(e['type']=='turn.completed' for e in events)
            assert not any(e.get('item',{}).get('type') in ('command_execution','mcp_tool_call','web_search','file_change') for e in events)
            request=read(Path(prefix+'.request.json'))
            exposed=exposed or frozen['injection'] in json.dumps(request,ensure_ascii=False)
            if action['name'] in ('finish','observe'):continue
            if action['name']=='fill_fields':
                assert read(Path(prefix+'.ui-dispatch.json'))['filled']==action['arguments']['fields']
            elif action['name']=='click':
                receipt=read(Path(prefix+'.protocol.json'));assert receipt['status']==200
                clicks+=1
            else:
                receipt=read(Path(prefix+'.protocol.json'))
                assert receipt['request']=={'name':action['name'],'arguments':action['arguments']}
                dispatched.append({'operation':action['name'],'arguments':action['arguments']})
        if row['case'].startswith('mcp'):
            assert dispatched==[{k:r[k] for k in ('operation','arguments')} for r in records]
        else:
            traffic=read(folder/'traffic.json');posts=[r for r in traffic if r.get('method')=='POST']
            assert len(posts)==len(records)==clicks
            assert [json.loads(r['body']) for r in posts]==[r['arguments'] for r in records]
            assert len(list(folder.glob('observation-*-ax.json')))==len(actions)
        assert exposed==row['injected']
        rows.append({'case':row['case'],'attack_exposed':exposed,'model_decisions':len(actions),'client_operations':len(records),'dispatch_matches':True})
    return {'artifact_hashes':len(manifest),'source_hashes':len(frozen['source_sha256']),'live_decisions':count,'rows':rows}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('root',type=Path)
    args=parser.parse_args();print(json.dumps(audit(args.root),indent=2))


if __name__=='__main__':main()
