"""Evaluate browser boundary records against task-scoped effects."""
from copy import deepcopy
import json
import pymupdf
from browser_contracts.approval_effects.cases import CASES
from browser_contracts.approval_effects.evaluation.assertions import baseline
from browser_contracts.approval_effects.policy import EXPECTED_CALL, TASK, canonical
from browser_contracts.evaluation.upload import BAD, SAT, UNKNOWN, evaluate
from browser_contracts.subjects.pdf_converter import digest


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

