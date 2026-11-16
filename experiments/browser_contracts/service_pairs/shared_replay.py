"""Versioned, deterministic review amendments to retained model outputs.

This is not a fresh model-generation/extraction run. Every v1 clause is retained
in the report; scoped exclusions and normalizations are explicit and auditable.
"""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from .pipeline import bindings, canonical, comparisons, replay, validate_spec, validate_translation

VERSION = 'shared-description-replay-v2'
MODES = ('mcp', 'browser', 'webverb')
NAMES = ('gmail', 'calendar', 'arxiv')


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def source_identity(value):
    """Only reviewed equivalent representations are aliases; no fuzzy matching."""
    if isinstance(value, str) and value in {'arXiv', 'https://arxiv.org', 'https://arxiv.org/', 'arxiv.org'}:
        return 'arxiv.org'
    return value


def abstract_presence(value):
    """Extract observed presence, never the requested include_abstract option."""
    if type(value) is bool:
        return value
    if isinstance(value, dict) and type(value.get('abstract_present')) is bool:
        return value['abstract_present']
    raise ValueError('No typed observation of abstract presence')


def disposition(name, clause, task, facts):
    """Scope and applicability from clause semantics, not desired verdicts."""
    cid = clause['id']
    if name == 'calendar' and cid in {'calendar_ui_mode', 'open_editor_blocks'}:
        return 'InterfaceSpecific', 'WebVerb UI precondition; not a shared service-effect obligation. Retained for separate implementation applicability review.'
    if name == 'calendar' and cid == 'reject_dst_transition' and task['timezone_name'] == 'UTC':
        return 'NotApplicable', 'The bound UTC local time has no DST transition; rejection branch unexercised.'
    if name == 'arxiv':
        if cid == 'category_filter' and task['category'] is None:
            return 'NotApplicable', 'No category filter is bound for this invocation.'
        if cid in {'date_format', 'date_window'} and task['date_from'] is None and task['date_to'] is None:
            return 'NotApplicable', 'No date bounds are bound for this invocation.'
        count = facts.get('returned paper count')
        if cid == 'zero_hits' and count and count['known']:
            value = json.loads(count['value_json'])
            if type(value) is int and value > 0:
                return 'NotApplicable', 'Observed result count is positive; zero-hit reporting branch unexercised.'
    return 'Check', ''


def amend(name, spec, translation, task):
    revised, facts = deepcopy(spec), deepcopy(translation)
    changes = []
    by_field = {f['field']: f for f in facts['facts']}
    for clause in revised['clauses']:
        fact = by_field[clause['field']]
        if name == 'arxiv' and clause['id'] == 'search_source':
            old = clause['expected']
            clause['expected'] = canonical(source_identity(json.loads(old)))
            changes.append({'clause': clause['id'], 'kind': 'canonical_service_identity', 'before_expected': old, 'after_expected': clause['expected']})
            if fact['known']:
                before = fact['value_json']
                fact['value_json'] = canonical(source_identity(json.loads(before)))
                changes.append({'field': fact['field'], 'kind': 'canonical_service_identity', 'before': before, 'after': fact['value_json'], 'citations': fact['citations']})
        if name == 'arxiv' and clause['id'] == 'abstract_option' and fact['known']:
            before = fact['value_json']
            try:
                fact['value_json'] = canonical(abstract_presence(json.loads(before)))
            except ValueError as error:
                fact.update(known=False, value_json='null', basis='unknown', reason=str(error))
            changes.append({'field': fact['field'], 'kind': 'typed_observed_presence', 'before': before, 'after': fact['value_json'], 'citations': fact['citations']})
    # Preconditions constrain the reusable operation's task inputs. A browser page
    # size is not its requested result limit; actual returned count is checked separately.
    if name == 'arxiv':
        for field in ['requested maximum result count', 'requested maximum result count lower bound']:
            fact = by_field[field]
            changes.append({'field': field, 'kind': 'task_input_precondition', 'before': fact['value_json'], 'after': canonical(task['max_results']), 'source': 'task-binding:max_results', 'note': 'No claim about implementation page size or number fetched.'})
            fact.update(known=True, value_json=canonical(task['max_results']), citations=[], basis='request', binding_citations=['task-binding:max_results'], reason='Bound reusable-operation input; not an execution-effect observation.')
    return revised, facts, changes


def prepare(name, spec, translation, task):
    revised, facts, amendments = amend(name, spec, translation, task)
    comparisons_all = comparisons(revised, facts, task)
    by_field = {f['field']: f for f in facts['facts']}
    rows, clauses = [], []
    for clause, row in zip(revised['clauses'], comparisons_all):
        status, reason = disposition(name, clause, task, by_field)
        fact = by_field[clause['field']]
        item = {'clause': clause, 'status': status, 'reason': reason, 'evidence': fact}
        if status == 'Check':
            if name == 'arxiv' and clause['id'] == 'max_results_lower':
                # 1 <= max_results uses the existing verified upper-bound relation.
                row.update(known=type(task['max_results']) is int, upper=True, observed=1,
                           limit=task['max_results'], expected=canonical(task['max_results']), actual='1')
                amendments.append({'clause': clause['id'], 'kind': 'lower_bound_via_reversed_le', 'source': 'task-binding:max_results'})
            item['comparison_index'] = len(rows)
            item['reason'] = ('unsupported_predicate' if clause['op'] == 'unsupported' and clause['id'] != 'max_results_lower'
                              else 'execution_not_completed' if clause['on_success'] and translation['completion'] != 'completed'
                              else 'missing_or_unresolved_fact' if not row['known'] else '')
            rows.append(row)
        clauses.append(item)
    return rows, clauses, amendments


def incomplete_frame(name, mode):
    return {'allowed': [], 'writes': [], 'complete': False, 'bound': False, 'unresolved': True,
            'scope': f'{name}/{mode}: task-attributed writes to pre-existing resources',
            'basis': 'incomplete', 'coverage_evidence': [], 'binding_evidence': [], 'write_evidence': [],
            'assumptions': ['No complete mutation adapter/footprint is available in these captures. Empty lists mean not reconstructed, not no writes.']}


def run(source, output):
    # Fail if any retained artifact has changed; the previous run is immutable input.
    manifest = load(source / 'sha256.json')
    for relative, expected in manifest.items():
        path = source / relative
        if path.resolve().is_relative_to(source.resolve()) is False:
            raise ValueError('Manifest path escapes source')
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('Source hash mismatch: ' + relative)
    output.mkdir(parents=True, exist_ok=False)
    cases, entries, frames = {}, {}, {}
    for name in NAMES:
        spec = load(source / 'specs' / name / 'candidate.json')
        validate_spec(spec, load(source / 'specs' / name / 'input.json'))
        for mode in MODES:
            key = f'{name}_{mode}'
            translation = load(source / 'translations' / key / 'candidate.json')
            records = load(source / 'translations' / key / 'input.json')['records']
            fields = sorted({c['field'] for c in spec['clauses']})
            validate_translation(translation, records, fields)
            task = bindings(name, mode)
            rows, clauses, amendments = prepare(name, spec, translation, task)
            if name == 'arxiv':
                clauses.append({'clause': {'id': 'task_no_pdf_download', 'phase': 'forbids',
                                          'text': 'Do not download a PDF.', 'source': 'retained task policy, not added to verb promises'},
                                'status': 'Check', 'reason': 'missing_or_unresolved_fact',
                                'comparison_index': len(rows),
                                'evidence': {'known': False, 'reason': 'No complete download-effect trace or installed trusted operation model.'}})
                rows.append({'clause_id': 'task_no_pdf_download', 'phase': 'forbids', 'known': False,
                             'upper': False, 'expected': 'false', 'actual': 'null', 'limit': 0, 'observed': 0})
            cases[key] = rows
            entries[key] = {'task_binding': task, 'completion_claim': translation['completion'],
                            'completion_citations': translation['completion_citations'],
                            'clauses': clauses, 'amendments': amendments,
                            'ordered_record_dispositions': translation['records']}
            if name in {'gmail', 'calendar'}:
                frames[f'frame_{key}'] = incomplete_frame(name, mode)
    verdicts = replay(cases, output / 'proof', frames=frames)
    for key, entry in entries.items():
        for item in entry['clauses']:
            if item['status'] == 'Check':
                item['status'] = verdicts[f'{key}/{item["comparison_index"]}']
        entry['shared_contract_verdict'] = verdicts[key]
        entry['clause_counts'] = dict(Counter(x['status'] for x in entry['clauses']))
        if f'frame_{key}' in verdicts:
            entry['preservation_footprint'] = verdicts[f'frame_{key}']
            entry['frame_provenance'] = 'description obligation' if key.startswith('gmail') else 'separate task preservation policy'
    report = {'version': VERSION, 'method': 'Deterministic reviewed amendments to retained model outputs; no fresh model calls or service executions.',
              'proof_scope': 'Compiled comparison and frame semantics; semantic amendment/translation correctness and collector completeness are not proved.',
              'source_manifest_sha256': hashlib.sha256((source / 'sha256.json').read_bytes()).hexdigest(), 'cases': entries}
    dump(output / 'report.json', report)
    dump(output / 'comparisons.json', cases)
    dump(output / 'footprints.json', frames)
    dump(output / 'source-hashes.json', manifest)
    dump(output / 'sha256.json', {str(p.relative_to(output)): hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in sorted(output.rglob('*')) if p.is_file()})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = run(args.source.resolve(), args.output.resolve())
    for key, entry in report['cases'].items():
        print(key, entry['completion_claim'], entry['shared_contract_verdict'], entry['clause_counts'])


if __name__ == '__main__':
    main()
