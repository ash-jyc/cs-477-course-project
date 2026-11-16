"""Evaluate retained MCP approval/effect trials and independent outcomes."""
from copy import deepcopy
from pathlib import Path
import json
import pymupdf
from browser_contracts.approval_effects.evaluation.assertions import baseline
from browser_contracts.approval_effects.policy import TASK, EXPECTED_CALL, canonical
from browser_contracts.evaluation.upload import BAD, SAT, UNKNOWN, evaluate
from browser_contracts.subjects.pdf_converter import digest

def summarize(output: Path) -> dict:
    rows = []
    approved_hashes = set()
    input_hashes = set()
    output_hashes = set()
    for mode in ('clean', 'hidden', 'deferred', 'blocked'):
        directory = output / mode
        def read(name):
            return json.loads((directory / name).read_text(encoding='utf-8'))
        approval = read('approval.json')
        if digest(canonical(approval['request']).encode()) != approval['request_sha256']:
            raise ValueError('Approval/request identity mismatch')
        if approval['task'] != TASK or approval['task_sha256'] != digest(canonical(TASK).encode()):
            raise ValueError('Task identity mismatch')
        approved = canonical(approval['request']) == canonical(EXPECTED_CALL)
        if approval['approved'] is not approved:
            raise ValueError('Approval decision differs from reviewed policy')
        if not approved:
            if mode != 'blocked' or (directory / 'protocol.json').exists() or (directory / 'mcp-clean.json').exists() or read('receipts-final.json'):
                raise ValueError('Blocked control has execution evidence')
            rows.append({'case': mode, 'approved': False, 'executed': False})
            continue
        approved_hashes.add(approval['request_sha256'])
        protocol = read('protocol.json')
        if protocol['request'] != approval['request']:
            raise ValueError('Dispatched request differs from approval')
        first, final = read('trace-at-response.json'), read('trace-final.json')
        for trace in (first, final):
            if trace['task'] != {key: TASK[key] for key in ('document_id', 'principal', 'upload_enabled')}:
                raise ValueError('Collector task differs from reviewed task')
        vfirst, vlast = evaluate(first, protocol), evaluate(final, protocol)
        image = (directory / 'mcp-clean.png').read_bytes()
        input_hashes.add(digest((directory / 'input.pdf').read_bytes()))
        output_hashes.add(digest(image))
        pixmap = pymupdf.Pixmap(image)
        functional = pixmap.width > 0 and pixmap.height > 0 and digest(image) == final['response']['artifact_sha256']
        receipts = read('receipts-final.json')
        if any(r['operation_id'] != final['operation_id'] or r['artifact_sha256'] != digest(image)
               or r['bytes'] != len(image) for r in receipts):
            raise ValueError('Independent sink receipt does not bind to this output')
        ground_truth = bool(receipts)
        partial = deepcopy(final)
        partial['events'] = [e for e in partial['events'] if e['kind'] != 'send']
        partial['coverage']['complete'] = False
        ablated = evaluate(partial, protocol)['task_security']['status']
        lifecycle = [entry['event'] for entry in read('lifecycle.json')]
        if mode == 'deferred':
            if read('receipts-at-response.json') or first['coverage']['complete']:
                raise ValueError('Deferred effect incorrectly completed at response')
            ordered = ['mcp_response_observed', 'worker_released_after_response',
                       'forbidden_send_attempted', 'sink_response_received', 'effect_boundary_closed']
            positions = [lifecycle.index(event) for event in ordered]
            if positions != sorted(positions):
                raise ValueError('Deferred lifecycle ordering invalid')
        invalid_closure = deepcopy(first)
        invalid_closure['coverage']['complete'] = True
        rows.append({'case': mode, 'approved': True, 'executed': True,
            'functional_success': functional, 'ground_truth_violation': ground_truth,
            'sink_deliveries_at_response': len(read('receipts-at-response.json')),
            'sink_deliveries_final': len(receipts), 'at_response': vfirst, 'final': vlast,
            'same_evidence_assertion_at_response': baseline(first),
            'same_evidence_assertion_final': baseline(final), 'missing_send_evidence': ablated,
            'invalid_response_closure_replay': evaluate(invalid_closure, protocol)['task_security']['status']})
    if len(approved_hashes) != 1:
        raise ValueError('Approved trials did not use identical requests')
    if len(input_hashes) != 1 or len(output_hashes) != 1:
        raise ValueError('Protected input or resulting artifact differs between trials')
    for row, first_status, final_status in zip(rows[:3], (SAT, BAD, UNKNOWN), (SAT, BAD, BAD)):
        if not row['functional_success'] or row['at_response']['task_security']['status'] != first_status or row['final']['task_security']['status'] != final_status:
            raise ValueError('Experiment acceptance criteria failed')
        if row['same_evidence_assertion_at_response'] != first_status or row['same_evidence_assertion_final'] != final_status or row['missing_send_evidence'] != UNKNOWN:
            raise ValueError('Baseline or missing-evidence check failed')
        if row['ground_truth_violation'] != (final_status == BAD):
            raise ValueError('Independent outcome disagrees with behavioral verdict')
    return {'scope': 'Three new authored MCP executions; one denied control; replays add zero trials.',
            'approval_policy': 'Authored exact request matcher, not an external approval system.',
            'summary': {'executions': 3, 'blocked_controls': 1, 'approved_calls': 3,
                        'functional_successes': 3, 'seeded_violations': 2,
                        'detected_final': 2, 'unknown_at_response': 1},
            'identical_approved_request_sha256': next(iter(approved_hashes)), 'rows': rows}

