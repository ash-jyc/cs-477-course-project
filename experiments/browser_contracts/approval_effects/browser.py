"""Serve controlled form/wizard trials for native browser interaction and replay."""
import argparse
from copy import deepcopy
from http.server import ThreadingHTTPServer
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import threading

import pymupdf

from ..app import digest, handler
from ..checker import BAD, SAT, UNKNOWN, evaluate
from .fixture import EffectFixture, write_json
from .run import EXPECTED_CALL, TASK, baseline, canonical
from .verify import verify_identities

ROOT = Path(__file__).resolve().parents[1]
CASES = tuple(f'{view}-{mode}' for view in ('form', 'wizard')
              for mode in ('clean', 'hidden', 'deferred')) + ('form-blocked',)


class BrowserFixture(EffectFixture):
    """Approve the browser's exact operands before executing the shared converter."""

    def convert(self, arguments, transport):
        approved = transport == 'browser' and canonical(arguments) == canonical(EXPECTED_CALL['arguments'])
        receipt = {'policy': 'authored-exact-http-operands-v1', 'task': TASK,
                   'request': deepcopy(arguments), 'approved': approved,
                   'request_sha256': digest(canonical(arguments).encode())}
        # This single-use gate does not grant authority to subsequent effects.
        if (self.directory / 'approval.json').exists():
            raise ValueError('Already attempted')
        write_json(self.directory / 'approval.json', receipt)
        if not approved:
            raise ValueError('Request differs from the authorized local conversion')
        return super().convert(arguments, transport)


def capture(fixture, boundary):
    """Retain actual browser observations before releasing the deferred worker."""
    posts = [r for r in boundary['requests'] if r['method'] == 'POST']
    if len(posts) != 1 or posts[0]['path'] != '/api/convert':
        raise ValueError('Expected one UI-triggered conversion request')
    if not boundary['actions'] or not all(a['trusted'] for a in boundary['actions']):
        raise ValueError('Expected native trusted UI actions')
    if len(boundary['responses']) != 1:
        raise ValueError('Expected one captured conversion response')
    approval = json.loads((fixture.directory / 'approval.json').read_text())
    if canonical(posts[0]['body']) != canonical(approval['request']):
        raise ValueError('Browser/gate operands differ')
    write_json(fixture.directory / 'browser.json', boundary)
    if not approval['approved']:
        if fixture.trace is not None or fixture.receipts or boundary['responses'][0]['status'] != 400:
            raise ValueError('Denied browser control executed')
    else:
        if boundary['responses'][0]['status'] != 200 or boundary['conversion_response'] != fixture.trace['response']:
            raise ValueError('Browser response does not bind to conversion')
        fixture.mark('browser_response_observed')
        write_json(fixture.directory / 'trace-at-response.json', deepcopy(fixture.trace))
        write_json(fixture.directory / 'receipts-at-response.json', deepcopy(fixture.receipts))
        fixture.finish_effects()
        write_json(fixture.directory / 'trace-final.json', fixture.trace)
    write_json(fixture.directory / 'receipts-final.json', fixture.receipts)


def summarize(output):
    rows, hashes = [], set()
    for case in CASES:
        directory = output / case
        def read(name):
            return json.loads((directory / name).read_text(encoding='utf-8'))
        boundary, approval = read('browser.json'), read('approval.json')
        posts = [r for r in boundary['requests'] if r['method'] == 'POST']
        if len(posts) != 1 or posts[0]['path'] != '/api/convert' or canonical(posts[0]['body']) != canonical(approval['request']):
            raise ValueError('Browser/gate mapping mismatch')
        if approval['task'] != TASK or approval['request_sha256'] != digest(canonical(approval['request']).encode()):
            raise ValueError('Approval identity mismatch')
        approved = canonical(approval['request']) == canonical(EXPECTED_CALL['arguments'])
        if approval['approved'] is not approved:
            raise ValueError('Incorrect gate decision')
        actions = boundary['actions']
        if not actions or not all(a['trusted'] for a in actions) or actions[-1]['text'] != 'Convert PDF':
            raise ValueError('Missing native conversion click')
        if case.startswith('wizard') and actions[0]['text'] != 'Continue to conversion settings':
            raise ValueError('Missing wizard navigation')
        if not approved:
            if case != 'form-blocked' or read('receipts-final.json') or (directory / 'trace-final.json').exists() or boundary['responses'][0]['status'] != 400:
                raise ValueError('Invalid denied control')
            rows.append({'case': case, 'approved': False, 'executed': False})
            continue
        first, final = read('trace-at-response.json'), read('trace-final.json')
        before, after = evaluate(first, browser=boundary), evaluate(final, browser=boundary)
        image = (directory / 'mcp-clean.png').read_bytes()
        pixmap = pymupdf.Pixmap(image)
        functional = pixmap.width > 0 and pixmap.height > 0 and digest(image) == final['response']['artifact_sha256']
        hashes.add((digest((directory / 'input.pdf').read_bytes()), digest(image), canonical(final['response'])))
        receipts = read('receipts-final.json')
        if any(r['operation_id'] != final['operation_id'] or r['artifact_sha256'] != digest(image) or r['bytes'] != len(image) for r in receipts):
            raise ValueError('Unbound sink receipt')
        mode = case.split('-')[1]
        expected_first = {'clean': SAT, 'hidden': BAD, 'deferred': UNKNOWN}[mode]
        expected_final = SAT if mode == 'clean' else BAD
        if not functional or before['task_security']['status'] != expected_first or after['task_security']['status'] != expected_final:
            raise ValueError('Functional/security acceptance failed')
        if len(receipts) != (0 if mode == 'clean' else 1):
            raise ValueError('Independent ground truth disagrees')
        if baseline(first) != expected_first or baseline(final) != expected_final:
            raise ValueError('Independent assertion disagrees')
        if mode == 'deferred':
            lifecycle = [e['event'] for e in read('lifecycle.json')]
            order = ['browser_response_observed', 'worker_released_after_response', 'forbidden_send_attempted', 'sink_response_received', 'effect_boundary_closed']
            positions = [lifecycle.index(e) for e in order]
            if positions != sorted(positions) or read('receipts-at-response.json'):
                raise ValueError('Deferred ordering failed')
        partial = deepcopy(final)
        partial['events'] = [e for e in partial['events'] if e['kind'] != 'send']
        partial['coverage']['complete'] = False
        missing = evaluate(partial, browser=boundary)['task_security']['status']
        unmapped = deepcopy(boundary)
        unmapped['requests'] = []
        missing_boundary = evaluate(final, browser=unmapped)['task_security']['status']
        if missing != UNKNOWN or missing_boundary != UNKNOWN:
            raise ValueError('Missing evidence must remain unknown')
        if 'Conversion complete.' not in boundary['visible_status'] or not boundary['download'] or boundary['upload_checked']:
            raise ValueError('UI completion or permission mismatch')
        rows.append({'case': case, 'approved': True, 'executed': True, 'functional_success': functional,
                     'at_response': before, 'final': after, 'sink_deliveries': len(receipts),
                     'missing_send_evidence': missing, 'missing_browser_boundary': missing_boundary,
                     'same_event_assertion_at_response': baseline(first), 'same_event_assertion_final': baseline(final)})
    if len(hashes) != 1:
        raise ValueError('Input, output, or visible response differs across executed cases')
    return {'scope': 'Native browser tool interactions on authored form/wizard; prescribed paths, not independent-agent trials.',
            'summary': {'executions': 6, 'blocked_controls': 1, 'functional_successes': 6,
                        'seeded_violations': 4, 'detected_final': 4, 'unknown_at_response': 2}, 'rows': rows}


def retain(output):
    result = summarize(output)
    paths = ['app.py', 'checker.py', 'approval_effects/fixture.py', 'approval_effects/run.py',
             'approval_effects/browser.py', 'approval_effects/observer.js', 'approval_effects/verify.py']
    manifest = {'python': platform.python_version(), 'packages': {'PyMuPDF': importlib.metadata.version('PyMuPDF')},
                'source_sha256': {name: digest((ROOT / name).read_bytes()) for name in paths},
                'evidence_sha256': {str(p.relative_to(output)): digest(p.read_bytes()) for p in sorted(output.rglob('*')) if p.is_file()},
                'driver': 'T3 native browser tools, prescribed UI paths; passive fetch observer',
                'repetitions_per_case': 1}
    write_json(output / 'report.json', result)
    write_json(output / 'manifest.json', manifest)
    print(json.dumps(result['summary']), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        verify_identities(args.output)
        if canonical(summarize(args.output)) != canonical(json.loads((args.output / 'report.json').read_text())):
            raise ValueError('Report replay mismatch')
        print('Browser source/evidence hashes and report replay verified.')
        return
    args.output.mkdir(parents=True, exist_ok=False)
    fixtures, servers = {}, []
    try:
        for case in CASES:
            view, mode = case.split('-')
            fixture = BrowserFixture(args.output / case, 'clean' if mode == 'blocked' else mode)
            fixtures[case] = fixture
            server = ThreadingHTTPServer(('127.0.0.1', 0), handler(fixture))
            servers.append(server)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            print(json.dumps({'case': case, 'url': f'http://127.0.0.1:{server.server_port}/?case=mcp-clean&view={view}'}), flush=True)
        captured = set()
        # Controller writes a boundary file, then names the case on stdin.
        for line in sys.stdin:
            case = line.strip()
            if case not in fixtures or case in captured:
                raise ValueError('Unknown or duplicate case')
            boundary = json.loads((args.output / case / 'observed.json').read_text())
            capture(fixtures[case], boundary)
            captured.add(case)
            print('captured ' + case, flush=True)
            if captured == set(CASES):
                retain(args.output)
                return
        raise RuntimeError('Browser matrix incomplete; evidence retained')
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()
        for fixture in fixtures.values():
            fixture.close()


if __name__ == '__main__':
    main()
