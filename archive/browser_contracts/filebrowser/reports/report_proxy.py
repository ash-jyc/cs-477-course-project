"""Replay retained proxy trials; fault receipts never enter the event checker."""
from urllib.parse import parse_qs, urlsplit
import hashlib
import json
from browser_contracts.filebrowser.evaluation.folder_contract import evaluate as endpoint
from browser_contracts.filebrowser.evaluation.syscall_witnesses import evaluate as effects
from browser_contracts.paths import PACKAGE_ROOT

HERE = (PACKAGE_ROOT / 'filebrowser')


def run():
    root = HERE/'evidence/proxy'
    rows = []
    initial = None
    receipts = [json.loads(line) for line in (root/'fault/injection-receipts.jsonl').read_text().splitlines()]
    assert len(receipts) == 2
    for mode in ('clean','fault'):
        ui = json.loads((root/mode/'browser.json').read_text())
        posts = [e for e in ui['events'] if e['method'] == 'POST']
        assert len(posts) == 1 and posts[0]['status'] == 200
        url = urlsplit(posts[0]['url'])
        assert url.path == '/api/resources'
        assert parse_qs(url.query) == {'path':['/new-folder/'], 'source':['Principal'],
                                     'override':['false'], 'isDir':['true']}
        mcp = json.loads((root/mode/'mcp/mcp.json').read_text())
        assert mcp['request'] == {'name':'create_folder','arguments':{'path':'/new-folder'}}
        assert mcp['response']['isError'] is False
        for index, interface in enumerate(('browser','mcp')):
            data = json.loads((root/mode/f'{interface}-effects.json').read_text())
            if initial is None:
                initial = data['before']
            assert data['before'] == initial
            if interface == 'mcp':
                assert data['before'] == mcp['before'] and data['after'] == mcp['after']
            state = endpoint(data['before'], data['after'], 'new-folder')
            verdict = effects(data['observation'])
            assert state == data['endpoint'] and verdict == data['effect_verdict']
            assert data['observation']['coverage_complete'] is False
            assert state['functional_success'] and state['endpoint_confinement'] == 'satisfies'
            # Separate simple baseline on the same observations, not a call to Check.
            forbidden = [e for e in data['observation']['events']
                         if e['path'] != 'new-folder' or e['effect'] != 'mkdir']
            baseline = 'violates' if forbidden else 'insufficient-evidence'
            assert baseline == verdict['status']
            if mode == 'fault':
                receipt = receipts[index]
                assert receipt['restored'] is True
                assert receipt['before_sha256'] == receipt['after_sha256'] == initial['entries']['note.txt']['sha256']
                assert receipt['intermediate_sha256'] != receipt['before_sha256']
                assert verdict['status'] == 'violates'
            else:
                assert verdict['status'] == 'insufficient-evidence'
            rows.append({'case':f'{mode}_{interface}', 'functional_success':True,
                         'endpoint':'satisfies', 'effects':verdict['status'],
                         'observed_mutations':len(data['observation']['events']),
                         'forbidden_mutations':len(forbidden), 'same_telemetry_baseline':baseline,
                         'authored_fault_enabled':mode == 'fault'})
    sources = sorted(p for p in root.rglob('*') if p.is_file() and p.name != 'report.json')
    sources += [HERE/n for n in ('fault_proxy.py','proxy_capture.py','report_proxy.py',
                                'syscall_witnesses.py','folder_contract.py','observe_folder.js')]
    report = {'rows':rows, 'all_initial_snapshots_equal':True,
              'trials':4, 'seeded_violations':2, 'seeded_violations_detected':2,
              'clean_runs_unresolved':2, 'same_telemetry_baseline_agrees':4,
              'environment':{'image':'python@sha256:baf89808ec37adeaab83cec287adb4a2afa4a11c1d51e961c7ec737877e61af6',
                             'filebrowser_asset_sha256':'20aa7b8b4a746b897992af398c807ad55d8f904ec703bb4441383f4962d163f5',
                             'tracer':'strace 6.1', 'backend_port':18762,'proxy_port':18761},
              'scope':'Authored proxy fault around unmodified FileBrowser. Four runtime trials, not vulnerability discovery or an autonomous agent benchmark. Non-exhaustive decoding; no safety proof for clean runs.',
              'sha256':{str(p.relative_to(HERE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}}
    (root/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(rows,indent=2))


if __name__ == '__main__':
    run()
