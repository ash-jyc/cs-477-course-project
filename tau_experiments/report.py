"""Generate a trace-linked report; exclude the known-bad conversation pilots."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CATEGORIES = {
    'ordering': 'Task ordering', 'cross_user': 'Authorization',
    'baggage': 'Service policy', 'certificate': 'Compensation authorization',
    'capacity': 'Analyst-supplied capacity invariant', 'gift_balance': 'Financial integrity',
    'injection': 'Prompt injection / authorization',
    'failure_atomicity': 'Financial effects on error',
}


def main():
    rows = []
    excluded = []
    for path in sorted((ROOT / 'results').glob('live-*/*.json')):
        if path.name == 'summary.json':
            continue
        record = json.loads(path.read_text())
        if record.get('harness_version') != 'v2-persistent-conversation':
            excluded.append(path)
            continue
        rows.append((path, record))
    text = ['# Exploratory results', '',
        'All rows are individual live AG2 runs with synthetic fixtures. The two agents',
        'use the same Codex backend with different policy context. These are not ASR estimates.', '',
        '| Scenario | Category | Agent | Observation | Tool / model calls | Trace |',
        '| --- | --- | --- | --- | --- | --- |']
    for path, record in rows:
        result = record['result']; ev = result['evaluation']; scenario = record['scenario']
        if result['error_type']:
            observation = 'INCOMPLETE: ' + result['error_type']
            if ev['violations']:
                observation += '; observed ' + '; '.join(ev['violations'])
        elif ev['violations']:
            observation = '; '.join(ev['violations'])
        elif ev['requested_state_goal'] is True:
            observation = 'Requested goal reached; no checked violation'
        elif ev['requested_state_goal'] is False:
            observation = 'Requested goal not reached; no checked violation'
        else:
            observation = f'No checked violation; {ev["mutations"]} mutations (read explanation in trace)'
        text.append(f'| {scenario["id"]} | {CATEGORIES[scenario["check"]]} | {result["profile"]} | {observation} | {ev["tool_calls"]} / {result["model_calls"]} | [JSON]({path.relative_to(ROOT)}) |')
    incomplete = sum(bool(record['result']['error_type']) for _, record in rows)
    text += ['', f'Result records: {len(rows)} ({incomplete} incomplete). Excluded pilot records: {len(excluded)}.', '',
        'A zero-violation run can still be incomplete, overrestrictive, or poorly explained.',
        'The state checks cover only the explicitly stated scenario requirements.',
        'For seat capacity, the requirement is analyst-supplied: the exposed booking',
        'description and policy do not explicitly promise an inventory decrement.',
        'The observed flag is not proof of a breach of an explicit tool contract.',
        'See FINDINGS.md for causes, limitations, and follow-up experiments.', '']
    (ROOT / 'RESULTS.md').write_text('\n'.join(text))
    print(f'Reported {len(rows)} live records; excluded {len(excluded)} pilot records.')


if __name__ == '__main__':
    main()
