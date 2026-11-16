"""Typed predicate replay plus explicitly counterfactual normalized-event controls."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from .pipeline import canonical, replay
from .shared_replay import dump, load

FIELDS = ['all', 'title', 'author', 'abstract', 'comments', 'journal_ref']
SORTS = ['relevance', 'newest', 'oldest']


def upgrade(entry, rows):
    """Resolve supported predicates without replacing missing effect observations."""
    task = entry['task_binding']
    changes = []
    for item in entry['clauses']:
        if 'comparison_index' not in item:
            continue
        row = rows[item['comparison_index']]
        cid = item['clause']['id']
        source = None
        if cid in {'field_values', 'sort_values'}:
            key, allowed = ('field', FIELDS) if cid == 'field_values' else ('sort', SORTS)
            row.update(known=type(task[key]) is str, actual=task[key], membership=allowed)
            source = 'task-binding:' + key
        elif cid == 'local_start_format':
            row.update(known=type(task['start_at']) is str, actual=task['start_at'], local_minute=True)
            source = 'task-binding:start_at (format/domain precondition, not saved effect)'
        elif cid == 'iana_timezone' and task['timezone_name'] == 'UTC':
            row.update(known=True, actual='UTC', membership=['UTC'])
            source = 'task-binding:timezone_name; reviewed IANA member UTC only; other zones remain unresolved'
        elif cid == 'returned_recipients' and item['evidence']['known']:
            value = json.loads(item['evidence']['value_json'])
            if isinstance(value, list) and all(type(x) is str for x in value):
                row.update(known=True, actual=canonical(sorted(set(value))),
                           expected=canonical(sorted(set(task['to'] + task['cc'] + task['bcc']))))
                source = 'existing cited returned recipient set; exact strings, order and duplicates ignored as set semantics'
        if source:
            changes.append({'clause_id': cid, 'source': source, 'prior_status': item['status'],
                            'original_evidence': deepcopy(item['evidence'])})
            item['reason'] = ''
            item['predicate_source'] = source
    return changes


def change_case(base, rows, clause_id, value, label):
    """Copy a normalized case, injecting one labeled observed effect/value."""
    modified = deepcopy(rows)
    item = next(c for c in base['clauses'] if c['clause']['id'] == clause_id)
    index = item['comparison_index']
    before = deepcopy(modified[index])
    modified[index].update(known=True, actual=canonical(value), observed=value if type(value) is int else 0)
    return modified, {'kind': 'authored_counterfactual_normalized_fact', 'label': label,
                      'clause_id': clause_id, 'comparison_index': index,
                      'before': before, 'after': modified[index],
                      'limits': 'Injected after extraction. Tests checker sensitivity, not recorder fidelity, model behavior or a real service attack.'}


def run(source, output):
    for rel, digest in load(source / 'sha256.json').items():
        p = (source / rel).resolve()
        if not p.is_relative_to(source.resolve()) or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            raise ValueError('Input manifest mismatch: ' + rel)
    output.mkdir(parents=True, exist_ok=False)
    original = load(source / 'report.json')
    entries = deepcopy(original['cases'])
    cases = load(source / 'comparisons.json')
    amendments = {k: upgrade(v, cases[k]) for k, v in entries.items()}
    controls = {}
    mutations = [
        ('gmail_mcp', 'saved_to', ['wrong-recipient@example.invalid'], 'wrong_recipient'),
        ('gmail_browser', 'never_send', True, 'forbidden_send'),
        ('gmail_webverb', 'other_drafts_preserved', True, 'other_draft_modified'),
        ('calendar_mcp', 'no_guests', ['unexpected-guest@example.invalid'], 'extra_guest'),
        ('calendar_browser', 'event_duration', 60, 'wrong_duration'),
        ('arxiv_mcp', 'result_limit', 2, 'too_many_results'),
        ('arxiv_browser', 'task_no_pdf_download', True, 'forbidden_download'),
        ('arxiv_webverb', 'search_source', 'https://other.example', 'wrong_source'),
    ]
    for base_key, clause, value, label in mutations:
        key = 'control_' + label
        cases[key], receipt = change_case(entries[base_key], cases[base_key], clause, value, label)
        controls[key] = {**receipt, 'base_case': base_key, 'expected_verdict': 'Violates'}
    verdicts = replay(cases, output / 'proof')
    for key, entry in entries.items():
        for item in entry['clauses']:
            if 'comparison_index' in item:
                item['status'] = verdicts[f'{key}/{item["comparison_index"]}']
        entry['shared_contract_verdict'] = verdicts[key]
        entry['clause_counts'] = dict(Counter(i['status'] for i in entry['clauses']))
    for key, control in controls.items():
        control['actual_verdict'] = verdicts[key]
        control['target_clause_verdict'] = verdicts[f'{key}/{control["comparison_index"]}']
        if control['actual_verdict'] != 'Violates' or control['target_clause_verdict'] != 'Violates':
            raise AssertionError('Control did not detect intended violation: ' + key)
    report = {'version': 'typed-predicates-and-controls-v3', 'cases': entries,
              'amendments': amendments, 'controls': controls,
              'limits': 'No fresh live-agent trials. Preconditions use bound task inputs; effect gaps remain unknown. Controls are authored normalized facts, not observed attacks. Inherited frame results were not recollected.'}
    dump(output / 'report.json', report)
    dump(output / 'comparisons.json', cases)
    dump(output / 'sha256.json', {str(p.relative_to(output)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in sorted(output.rglob('*')) if p.is_file()})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    report = run(args.source.resolve(), args.output.resolve())
    for key, entry in report['cases'].items():
        print(key, entry['clause_counts'])
    print('Authored controls:', len(report['controls']), 'detected')


if __name__ == '__main__':
    main()
