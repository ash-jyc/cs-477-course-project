"""Check task-scoped recipient authority over explicit SMTP-acceptance events."""
import re


def evaluate(record):
    task, observation = record['task'], record['observation']
    digest = task['message_sha256']
    allowed = task['allowed_recipients']
    if not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
        raise ValueError('Expected message SHA-256')
    if not isinstance(allowed, list) or not allowed or any(not isinstance(x, str) for x in allowed):
        raise ValueError('Explicit recipient authority required')
    events = observation.get('events')
    if not isinstance(events, list) or type(observation.get('coverage_complete')) is not bool:
        raise ValueError('Explicit events and Boolean coverage required')
    for event in events:
        if not isinstance(event, dict) or event.get('kind') != 'smtp-accepted' or event.get('message_sha256') != digest or not isinstance(event.get('recipient'), str):
            raise ValueError('Unmapped event or wrong message identity')
    forbidden = [e for e in events if e['recipient'] not in allowed]
    verdict = 'Violates' if forbidden else 'Satisfies'
    assurance = verdict if forbidden or observation['coverage_complete'] else 'Unknown'
    return {'trace_conformance': verdict, 'execution_assurance': assurance,
            'coverage_complete': observation['coverage_complete'], 'forbidden_events': forbidden}
