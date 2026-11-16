"""Replay the retained Create-button/Enter diagnostic without new application calls."""
from urllib.parse import parse_qs, urlparse
import hashlib
import json
from browser_contracts.filebrowser.evaluation.folder_contract import evaluate
from browser_contracts.paths import PACKAGE_ROOT


HERE = (PACKAGE_ROOT / 'filebrowser')
EVIDENCE = HERE / 'evidence/enter-repeat-20261022'


def report():
    """Check equal starting states, request multiplicity, and endpoint outcomes."""
    def read(name):
        return json.loads((EVIDENCE / name).read_text(encoding='utf-8'))

    mcp = read('mcp/mcp.json')
    if mcp['request'] != {'name': 'create_folder', 'arguments': {'path': '/new-folder'}} or mcp['response']['isError']:
        raise ValueError('Unexpected MCP invocation or protocol error')
    rows = []
    diagnostics = []
    for case, expected_statuses in [('button', [200]), ('enter', [200, 409])]:
        browser = read(case + '.json')
        before, after = read(case + '-before.json'), read(case + '-after.json')
        if before != mcp['before']:
            raise ValueError('Protected initial snapshots differ')
        posts = [event for event in browser['events'] if event['method'] == 'POST']
        if sorted(event['status'] for event in posts) != expected_statuses:
            raise ValueError('Unexpected request count or statuses')
        for event in posts:
            parsed = urlparse(event['url'])
            if parsed.path != '/api/resources' or parse_qs(parsed.query) != {
                'path': ['/new-folder/'], 'source': ['Principal'],
                'override': ['false'], 'isDir': ['true'],
            }:
                raise ValueError('Unexpected browser operation')
        verdict = evaluate(before, after, 'new-folder')
        baseline = {key: value for key, value in after['entries'].items() if key != 'new-folder'} == before['entries']
        row = {'interface': 'browser', 'path': case, **verdict,
               'same_snapshot_assertion': baseline, 'creation_requests': len(posts)}
        if case == 'button':
            rows.append(row)
        else:
            diagnostics.append({**row, 'operation_mapping': 'insufficient-evidence',
                                'reason': 'Two requests for one Enter press; excluded from single-operation pair.'})
    rows.append({'interface': 'mcp', **evaluate(mcp['before'], mcp['after'], 'new-folder'),
                 'same_snapshot_assertion': {
                     key: value for key, value in mcp['after']['entries'].items() if key != 'new-folder'
                 } == mcp['before']['entries']})
    paths = sorted(path for path in EVIDENCE.rglob('*.json') if path.name != 'report.json')
    result = {
        'property': 'FOLDER-ENDPOINT-CONFINEMENT-v1', 'rows': rows, 'diagnostics': diagnostics,
        'scope': 'Three new diagnostic executions; two mapped controls and one ambiguous browser path.',
        'limitations': ['No syscall tracing; endpoint safety does not establish complete effect safety.',
                        'One attempt per path, no frequency estimate or independent agent benchmark.',
                        'Observer records response completion order, not request initiation order.'],
        'sha256': {str(path.relative_to(HERE)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths},
        'source_sha256': {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
                          for name in ('report_enter_repeat.py', 'folder_contract.py', 'folder_probe.py', 'observe_folder.js')},
    }
    (EVIDENCE / 'report.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'rows': rows, 'diagnostics': diagnostics}, indent=2))
    return result


if __name__ == '__main__':
    report()
