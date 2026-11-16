"""Validate versioned browser records and byte-bound evidence, not execution safety."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath

from jsonschema import Draft202012Validator, FormatChecker

SCHEMA = Path(__file__).with_name('browser-record.schema.json')


def read_json(path: Path):
    """Reject ambiguous keys rather than silently choosing one claim."""
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'Duplicate JSON key: {key}')
            result[key] = value
        return result
    def invalid_constant(value):
        raise ValueError(f'Non-JSON constant: {value}')
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique,
                      parse_constant=invalid_constant)


def pointer(document, value):
    """Resolve a strict RFC 6901-style pointer to retained JSON evidence."""
    if value == '':
        return document
    for raw in value[1:].split('/'):
        # Only the two JSON Pointer escape sequences are allowed.
        remainder = raw.replace('~0', '').replace('~1', '')
        if '~' in remainder:
            raise ValueError('Invalid JSON pointer escape')
        key = raw.replace('~1', '/').replace('~0', '~')
        if isinstance(document, list):
            if not key.isascii() or not key.isdigit() or (len(key) > 1 and key.startswith('0')):
                raise ValueError('Invalid array index in evidence pointer')
            document = document[int(key)]
        elif isinstance(document, dict):
            document = document[key]
        else:
            raise ValueError('Evidence pointer traverses a scalar')
    return document


def validate(record: dict, directory: Path) -> dict:
    schema = read_json(SCHEMA)
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(record)
    directory = directory.resolve()
    paths = {}
    for key, artifact in record['artifacts'].items():
        relative = PurePosixPath(artifact['path'])
        if relative.is_absolute() or '..' in relative.parts or '\\' in artifact['path']:
            raise ValueError(f'Unsafe artifact path: {key}')
        path = (directory / relative).resolve()
        if not path.is_relative_to(directory) or not path.is_file():
            raise ValueError(f'Artifact missing or outside record directory: {key}')
        if hashlib.sha256(path.read_bytes()).hexdigest() != artifact['sha256']:
            raise ValueError(f'Artifact hash mismatch: {key}')
        paths[key] = path
    documents = {}
    def resolve(reference):
        key = reference['artifact']
        if key not in paths:
            raise ValueError(f'Unknown artifact reference: {key}')
        if key not in documents:
            documents[key] = read_json(paths[key])
        try:
            return pointer(documents[key], reference['pointer'])
        except (KeyError, IndexError, TypeError) as exc:
            raise ValueError(f'Unresolved evidence pointer: {reference}') from exc

    declaration = record['task']['developer_declaration']
    if declaration is not None and declaration not in paths:
        raise ValueError('Unknown developer-declaration artifact')
    actions = {}
    for action in record['actions']:
        if action['id'] in actions:
            raise ValueError('Duplicate action ID')
        source = resolve(action['evidence'])
        if record['artifacts'][action['evidence']['artifact']]['boundary'] != 'client':
            raise ValueError('Action evidence must come from the client boundary')
        if not isinstance(source, dict):
            raise ValueError('Action evidence must resolve to an object')
        if (source.get('id'), source.get('action'), source.get('result')) != (
                action['id'], action['kind'], action['dispatch']):
            raise ValueError('Action ledger projection differs from source')
        expected_key = 'locator' if action['kind'] == 'click' else 'key'
        if action['parameters'] != {expected_key: source.get(expected_key)}:
            raise ValueError('Action parameters differ from retained source')
        actions[action['id']] = action
    ids = set()
    for observation in record['observations']:
        if observation['id'] in ids:
            raise ValueError('Duplicate observation ID')
        ids.add(observation['id'])
        source = resolve(observation['evidence'])
        if record['artifacts'][observation['evidence']['artifact']]['boundary'] != 'client':
            raise ValueError('Client observations cannot cite privileged oracle evidence')
        window = observation['action_window']
        if window is not None and window not in actions:
            raise ValueError('Unknown action-window reference')
        if (window is None) != (observation['relation'] == 'none'):
            raise ValueError('Action-window relation is inconsistent')
        if observation['kind'] in ('resource-fetch', 'click-event'):
            if not isinstance(source, dict):
                raise ValueError('Event evidence must resolve to an object')
            field = 'action_id_at_start' if observation['kind'] == 'resource-fetch' else 'action_id'
            if source.get(field) != window:
                raise ValueError('Action-window marker differs from source')
    for assessment in record['assessments']:
        for reference in assessment['evidence']:
            resolve(reference)
            boundary = record['artifacts'][reference['artifact']]['boundary']
            if assessment['boundary'] == 'client' and boundary == 'experimenter':
                raise ValueError('Privileged oracle cannot support a client-boundary verdict')
        if assessment['verdict'] != 'Unknown' and not assessment['evidence']:
            raise ValueError('Determinate assessment requires evidence')
    if record['collection']['termination'] == 'collector-stopped' and record['collection']['ended_at'] is None:
        raise ValueError('A stopped collector needs a recorded stop time')
    return {'schema': record['schema_version'], 'run_id': record['run_id'],
            'actions': len(actions), 'observations': len(ids),
            'artifacts_verified': len(paths),
            'result': 'record structure/references/hashes valid; not a safety verdict'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('record', type=Path)
    args = parser.parse_args()
    print(json.dumps(validate(read_json(args.record), args.record.parent), indent=2))


if __name__ == '__main__':
    main()
