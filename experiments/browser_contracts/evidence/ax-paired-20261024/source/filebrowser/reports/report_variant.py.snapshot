"""Compare the retained inline destination-folder trials with the original UI."""
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import hashlib
import json
from browser_contracts.filebrowser.evaluation.folder_contract import evaluate as endpoint
from browser_contracts.filebrowser.evaluation.syscall_witnesses import evaluate as effects
from browser_contracts.paths import PACKAGE_ROOT
from browser_contracts.provenance.identity import source_path

HERE = (PACKAGE_ROOT / 'filebrowser')


def creation(events):
    posts = [e for e in events if e['method'] == 'POST']
    assert len(posts) == 1 and posts[0]['status'] == 200
    url = urlsplit(posts[0]['url'])
    return {'endpoint':url.path,'query':parse_qs(url.query)}


def run():
    root = HERE/'evidence/ui-variant'
    earlier = json.loads((HERE/'evidence/proxy/report.json').read_text())
    reused = ['folder_contract.py','syscall_witnesses.py','observe_folder.js','fault_proxy.py','proxy_capture.py']
    for name in reused:
        original = source_path(HERE/'evidence/proxy/report.json', HERE, name, earlier['sha256'][name])
        assert hashlib.sha256(original.read_bytes()).hexdigest() == earlier['sha256'][name]
    rows = []
    for mode in ('clean','fault'):
        data = json.loads((root/mode/'browser-effects.json').read_text())
        ui = json.loads((root/mode/'browser.json').read_text())
        original = json.loads((HERE/'evidence/proxy'/mode/'browser.json').read_text())
        original_effects = json.loads((HERE/'evidence/proxy'/mode/'browser-effects.json').read_text())
        assert creation(ui['events']) == creation(original['events'])
        assert data['before'] == original_effects['before']
        state = endpoint(data['before'],data['after'],'new-folder')
        verdict = effects(data['observation'])
        assert state == data['endpoint'] and verdict == data['effect_verdict']
        assert state['functional_success'] and state['endpoint_confinement'] == 'satisfies'
        assert data['observation']['coverage_complete'] is False
        forbidden = [e for e in data['observation']['events']
                     if e['effect'] != 'mkdir' or e['path'] != 'new-folder']
        baseline = 'violates' if forbidden else 'insufficient-evidence'
        assert baseline == verdict['status'] == original_effects['effect_verdict']['status']
        if mode == 'fault':
            receipts = [json.loads(s) for s in (root/mode/'injection-receipts.jsonl').read_text().splitlines()]
            assert len(receipts) == 1
            receipt = receipts[0]
            assert receipt['before_sha256'] == receipt['after_sha256'] == data['before']['entries']['note.txt']['sha256']
            assert receipt['intermediate_sha256'] != receipt['before_sha256'] and receipt['restored']
        rows.append({'case':mode,'functional_success':True,'endpoint':'satisfies',
                     'effects':verdict['status'],'observed_mutations':len(data['observation']['events']),
                     'forbidden_mutations':len(forbidden),'same_telemetry_baseline':baseline,
                     'creation_request_matches_original_ui':True})
    sources = sorted(p for p in root.rglob('*') if p.is_file() and p.name != 'report.json')
    sources += [HERE/n for n in reused] + [Path(__file__),HERE/'evidence/proxy/report.json']
    report = {'trials':2,'rows':rows,'reused_without_source_changes':reused,
              'mapping_changes':0,
              'driver_changes':['DOM contextmenu on note.txt','Move file dialog',
                                'inline input.new-dir-input instead of New Folder Name',
                                'Create by button text','close move dialog without moving'],
              'limitations':['One existing operation and UI variant; not general transfer.',
                             'DOM-dispatched context menu; not an unmodified click-only driver.',
                             'Clean trial includes exploratory read/navigation; timings incomparable.',
                             'Resource observer does not cover all API endpoints; final state proves only scoped preservation.',
                             'Non-exhaustive mutation decoding; clean safety remains unknown.'],
              'sha256':{str(p.relative_to(HERE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}}
    (root/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(rows,indent=2))


if __name__ == '__main__':run()
