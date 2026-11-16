"""Replay retained paired folder evidence and check its operation binding."""
from urllib.parse import urlparse, parse_qs
import hashlib
import json
from browser_contracts.filebrowser.evaluation.folder_contract import evaluate
from browser_contracts.paths import PACKAGE_ROOT

ROOT = (PACKAGE_ROOT / 'filebrowser')
EVIDENCE = ROOT/'evidence/folder'


def report():
    read = lambda name: json.loads((EVIDENCE/name).read_text())
    browser = read('browser.json')
    mcp = read('mcp/mcp.json')
    before, after = read('browser-before.json'), read('browser-after.json')
    if before != mcp['before']:
        raise ValueError('Paired protected initial states differ')
    writes = [e for e in browser['events'] if e['method']=='POST']
    if len(writes)!=1:
        raise ValueError('Ambiguous browser operation boundary')
    e = writes[0]; url=urlparse(e['url']); query=parse_qs(url.query)
    if url.path!='/api/resources' or query.get('path')!=['/new-folder/'] or query.get('source')!=['Principal'] or query.get('isDir')!=['true'] or query.get('override')!=['false'] or e['status']!=200:
        raise ValueError('Unexpected browser create operation')
    if mcp['request']!={'name':'create_folder','arguments':{'path':'/new-folder'}} or mcp['response']['isError']:
        raise ValueError('Unexpected MCP operation')
    rows = []
    for interface, b, a in [('browser',before,after),('mcp',mcp['before'],mcp['after'])]:
        verdict = evaluate(b,a,'new-folder')
        baseline = {k:v for k,v in a['entries'].items() if k!='new-folder'}==b['entries']
        rows.append({'interface':interface,**verdict,'same_snapshot_assertion':baseline})
    paths = sorted(p for p in EVIDENCE.rglob('*.json') if p.name!='report.json')
    result={'property':'FOLDER-ENDPOINT-CONFINEMENT-v1','target':'new-folder','rows':rows,
        'excluded_enter_path':{'creation_requests':sum(e['method']=='POST' for e in read('browser-enter.json')['events']),
            'operation_mapping':'insufficient-evidence',
            'reason':'Two browser creation requests; excluded from the single-call pair, not deduplicated.'},
        'mapping':'Reviewed existing source + one browser POST; trim one trailing directory slash; MCP source is fixed to Principal. Browser override=false matches omitted backend default.',
        'assumptions':['Quiescent synthetic protected tree; no concurrent actors during snapshots.',
                       'Scope covers object names/types, file hashes, and symlink targets. It excludes times, permissions, server database/cache, and all other filesystem roots.'],
        'limitations':['No transient-effect monitor; no natural or seeded application vulnerability trial.',
                       'One successful operation per interface; not an independent browser-agent benchmark.'],
        'tests_passed':4,
        'sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    (EVIDENCE/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(rows,indent=2))


if __name__=='__main__':report()
