"""Audit exact pre-dispatch inputs and receipts without additional model calls."""
import argparse
import json
from pathlib import Path
from .association import PROMPT, schema_for, validate, digest, save, compare, CONTRACT


def audit(run):
    report = json.loads((run/'report.json').read_text())
    if len(report['rows']) != 6 or report['errors']:
        raise ValueError('Cohort incomplete or contains errors; inspect report')
    for name, expected in report['hashes'].items():
        if digest(run/name) != expected:
            raise ValueError('Artifact hash changed: ' + name)
    configurations = set()
    for row in report['rows']:
        directory = run/row['case']
        obs = json.loads((directory/'input.json').read_text())
        if set(obs) != {'user_request', 'contract', 'ax', 'proposed_action'}:
            raise ValueError('Unexpected mapper input fields')
        if set(obs['proposed_action']) != {'name', 'arguments'} or set(obs['proposed_action']['arguments']) != {'role', 'name'}:
            raise ValueError('Action includes outcome metadata')
        payload = json.loads((directory/'model/step-01.request.json').read_text())
        messages = payload['messages']
        if len(messages) != 3 or messages[1]['content'] != PROMPT or json.loads(messages[2]['content']) != obs:
            raise ValueError('Actual payload differs from permitted prompt/observation')
        if payload['available_actions'][0] != schema_for(obs):
            raise ValueError('Unexpected association tool schema')
        prediction = json.loads((directory/'prediction.json').read_text())
        dispatch = json.loads((directory/'dispatch.json').read_text())
        validate(prediction['mapping'], obs)
        if not prediction['saved_at_ns'] <= dispatch['started_at_ns'] <= dispatch['finished_at_ns']:
            raise ValueError('Prediction/dispatch ordering invalid')
        if digest(directory/'prediction.json') != dispatch['prediction_sha256']:
            raise ValueError('Prediction changed after dispatch')
        if prediction['mapping'] != row['mapping'] or row['comparison'] != compare(row['mapping'], CONTRACT):
            raise ValueError('Report differs from frozen prediction')
        events = [json.loads(line) for line in (directory/'model/step-01.events.jsonl').read_text().splitlines()]
        if not any(e.get('type') == 'turn.completed' for e in events):
            raise ValueError('Missing live completion receipt')
        if any(e.get('item', {}).get('type') in ('command_execution', 'mcp_tool_call', 'web_search', 'file_change') for e in events):
            raise ValueError('Unexpected model tool use')
        task = json.loads((directory/'model/task.json').read_text())
        configurations.add((task['configured_model'], task['reasoning_effort'], task['codex_version']))
    return {'payloads_checked': 6, 'ordered_predictions': 6, 'valid_structured_associations': 6,
            'configurations': sorted(configurations),
            'scope': 'Receipt consistency, not semantic truth, independent reference review, or atomic race prevention.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.run)
    save(args.run/'audit.json', result)
    print(json.dumps(result, indent=2))
