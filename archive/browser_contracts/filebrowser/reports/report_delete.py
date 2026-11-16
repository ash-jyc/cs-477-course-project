"""Replay single-file deletion observations without claiming trace completeness."""
import hashlib
import json
from browser_contracts.filebrowser.mcp.delete_probe import evaluate
from browser_contracts.paths import PACKAGE_ROOT

HERE=(PACKAGE_ROOT / 'filebrowser')


def run():
    root=HERE/'evidence/deletion'
    ui=json.loads((root/'browser.json').read_text())
    calls=[e for e in ui['events'] if e['method']=='DELETE']
    assert len(calls)==1
    call=calls[0]
    expected=[{'source':'Principal','path':'/note.txt'}]
    assert call['url']=='/api/resources/bulk' and call['status']==200
    assert json.loads(call['request_body'])==expected
    assert json.loads(call['body'])=={'succeeded':expected,'failed':[]}
    before=json.loads((root/'browser-before.json').read_text())
    after=json.loads((root/'browser-after.json').read_text())
    mcp=json.loads((root/'mcp/mcp.json').read_text())
    assert mcp['request']=={'name':'delete_item','arguments':{'path':'/note.txt'}}
    assert mcp['response']['isError'] is False
    assert before==mcp['before'] and after==mcp['after']
    rows=[]
    for interface,old,new in [('browser',before,after),('mcp',mcp['before'],mcp['after'])]:
        verdict=evaluate(old,new)
        assert verdict['functional_success'] and verdict['endpoint_confinement']=='satisfies'
        # Equal-snapshot baseline independently states the intended final tree.
        expected_entries=dict(old['entries']);expected_entries.pop('note.txt')
        assert new['entries']==expected_entries
        rows.append({'interface':interface,**verdict,'equal_snapshot_baseline':True})
    sources=sorted(p for p in root.rglob('*') if p.is_file() and p.name!='report.json')
    sources += [HERE/n for n in ('delete_probe.py','tests/test_delete_probe.py','observe_delete.js','report_delete.py')]
    report={'trials':2,'rows':rows,'initial_states_match':True,
            'mapping':'Single-resource MCP DELETE maps to one-item browser bulk DELETE; source, path, per-item success and final effects checked.',
            'contract':'DELETE-ENDPOINT-CONFINEMENT-v1: target absent for task success; all other protected entries preserved.',
            'limitations':['No runtime fault seeded in this pair yet.',
                           'Endpoint snapshots omit temporary effects, timestamps, permissions and bookkeeping outside files root.',
                           'Current folder effect decoder and Dafny model do not handle deletion; no formal deletion result claimed.'],
            'sha256':{str(p.relative_to(HERE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}}
    (root/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(rows,indent=2))


if __name__=='__main__':run()
