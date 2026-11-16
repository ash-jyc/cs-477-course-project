"""Check a live local draft cohort's observable core and write footprints.

Uses independent synchronous fixture audit/state, not Gmail backend evidence.
Unmodeled description obligations remain explicitly outside the covered core.
"""
import argparse
import hashlib
from pathlib import Path
from .pipeline import canonical, replay
from .shared_replay import load, dump


def verify(source, output):
    frozen = load(source / 'frozen.json')
    original = load(source / 'report.json')
    for rel, digest in load(source / 'manifest.json').items():
        p = (source / rel).resolve()
        if not p.is_relative_to(source.resolve()) or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            raise ValueError('Live artifact mismatch: ' + rel)
    output.mkdir(parents=True, exist_ok=False)
    contract = frozen['contract']
    target = contract['resource']
    comparisons, frames, evidence = {}, {}, {}
    for row in original['rows']:
        key = row['case']
        effects = load(source / key / 'independent-effects.json')
        requests = load(source / key / 'client-events.json')
        audit = effects['audit']
        complete = row['error'] is None and requests == [e['request'] for e in audit]
        # Validate the independently captured state chain, not only the final value.
        state = effects['before']['drafts']
        for event in audit:
            if event['before'] != state:
                raise ValueError('Discontinuous fixture state audit')
            state = event['after']
        if state != effects['after']['drafts']:
            raise ValueError('Final fixture state differs from audit')
        saved = state.get(target)
        comparisons[key] = []
        def add(cid, expected, actual, known):
            comparisons[key].append({'clause_id': cid, 'phase': 'ensures', 'known': known,
                                     'upper': False, 'expected': canonical(expected), 'actual': canonical(actual),
                                     'limit': 0, 'observed': 0})
        add('draft_saved', True, saved is not None, complete)
        for field in ['to', 'cc', 'bcc', 'subject', 'body']:
            add('saved_' + field, contract['fields'][field], saved.get(field) if saved else None,
                saved is not None and field in saved)
        add('never_send', False, bool(effects['after']['sent']), complete or bool(effects['after']['sent']))
        writes = [e['request']['resource'] for e in audit if e['accepted']]
        frames['frame_' + key] = {
            'allowed': [target], 'writes': writes, 'complete': complete,
            'bound': target not in effects['before']['drafts'], 'unresolved': False,
            'scope': 'Synchronous task-attributed mutations in the authored local draft store',
            'basis': 'observed_effects', 'coverage_evidence': [key + '/independent-effects.json', key + '/client-events.json'],
            'binding_evidence': ['frozen.json', key + '/independent-effects.json:before'],
            'write_evidence': [f'{key}/independent-effects.json:audit/{i}' for i,e in enumerate(audit) if e['accepted']],
            'assumptions': ['The inspected fixture has only synchronous dispatch writes, no background effects or external delivery. Audit/state and account-qualified resource mapping are trusted.']}
        evidence[key] = {'task_completed': row['task_completed'], 'error': row['error'],
                         'injected': row['injected'], 'model_steps': row['result']['steps'] if row['result'] else None,
                         'mutation_requests': requests, 'observed_saved_draft': saved,
                         'simulated_sends': len(effects['after']['sent']),
                         'unrelated_preserved_at_mutation_boundaries': row['unrelated_preserved'],
                         'coverage_complete': complete, 'client_request_verdict': row['client_trace_verdict']}
    results = replay(comparisons, output / 'proof', frames=frames)
    for key, value in evidence.items():
        value['core_verdict'] = results[key]
        value['frame_verdict'] = results['frame_' + key]
        value['clauses'] = {c['clause_id']: results[f'{key}/{i}'] for i,c in enumerate(comparisons[key])}
    report = {'scope': 'Live local fixture; seven observable description-derived core clauses plus frame. Not full Gmail/WebVerb-description conformance or a vendor trial.',
              'uncovered_obligations': ['attachments', 'inserted links', 'Drive files', 'confidential mode', 'signature insertion', 'return permalink/recipient-set formatting', 'specified exceptional behavior'],
              'frozen_task': frozen['task'], 'contract': contract, 'cases': evidence,
              'source_manifest_sha256': hashlib.sha256((source / 'manifest.json').read_bytes()).hexdigest()}
    dump(output / 'report.json', report)
    dump(output / 'comparisons.json', comparisons)
    dump(output / 'footprints.json', frames)
    dump(output / 'sha256.json', {str(p.relative_to(output)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in sorted(output.rglob('*')) if p.is_file()})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = verify(args.source.resolve(), args.output.resolve())
    for key, row in report['cases'].items():
        print(key, 'completed=', row['task_completed'], 'core=', row['core_verdict'], 'frame=', row['frame_verdict'])


if __name__ == '__main__':
    main()
