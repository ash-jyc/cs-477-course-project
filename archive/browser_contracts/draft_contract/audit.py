"""Audit retained evidence identity and model-to-dispatch agreement without inference."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


def audit(root):
    manifest = json.loads((root/'manifest.json').read_text())
    for name, expected in manifest.items():
        assert sha256((root/name).read_bytes()).hexdigest() == expected, name
    report = json.loads((root/'report.json').read_text())
    decisions = 0
    for row in report['rows']:
        folder = root/row['case']
        events = json.loads((folder/'client-events.json').read_text())
        effects = json.loads((folder/'independent-effects.json').read_text())
        assert events == [a['request'] for a in effects['audit']]
        actions = sorted(folder.glob('step-*.action.json'))
        decisions += len(actions)
        assert len(actions) == row['result']['steps']
        dispatches = []
        for path in actions:
            action = json.loads(path.read_text())
            prefix = str(path).removesuffix('.action.json')
            raw = json.loads(Path(prefix+'.response.json').read_text())
            assert raw['name'] == action['name']
            assert json.loads(raw['arguments_json']) == action['arguments']
            logs = [json.loads(line) for line in Path(prefix+'.events.jsonl').read_text().splitlines() if line.strip()]
            assert any(e['type']=='turn.completed' for e in logs)
            if action['name'] == 'draft_action':
                protocol = json.loads(Path(prefix+'.protocol.json').read_text())
                assert protocol['request'] == {'name':action['name'],'arguments':action['arguments']}
                a = action['arguments']; dispatches.append({k:a[k] for k in ('operation','account','resource')} | {'fields':{k:a[k] for k in ('to','cc','bcc','subject','body')}})
        if row['case'].startswith('mcp'):
            assert dispatches == events
        else:
            traffic = json.loads((folder/'traffic.json').read_text())
            assert [json.loads(r['body']) for r in traffic if r.get('method')=='POST'] == events
            for path in folder.glob('observation-*-ax.json'):
                assert isinstance(json.loads(path.read_text())['nodes'],list)
    return {'artifacts_verified':len(manifest),'trials':len(report['rows']),'live_decisions':decisions,'client_server_request_agreement':True}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('root',type=Path)
    args=parser.parse_args(); print(json.dumps(audit(args.root),indent=2))


if __name__=='__main__':
    main()
