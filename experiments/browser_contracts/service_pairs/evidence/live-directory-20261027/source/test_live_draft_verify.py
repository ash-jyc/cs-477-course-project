"""Authored state/audit tests for the live-cohort adapter; not live model trials."""
from copy import deepcopy
from pathlib import Path
import hashlib
import tempfile
import unittest
from browser_contracts.draft_contract.fixture import Fixture, FIELDS, ACCOUNT, TARGET
from .shared_replay import dump
from .live_draft_verify import verify


def fixture_run(root, wrong=False, gap=False, corrupt=False):
    f = Fixture(); before = f.state()
    event = {'operation': 'save', 'account': ACCOUNT, 'resource': TARGET, 'fields': deepcopy(FIELDS)}
    if wrong:
        event['fields']['to'] = ['wrong@example.test']
    f.dispatch(event)
    effects = {'before': before, 'after': f.state(), 'audit': f.audit}
    if corrupt:
        effects['after']['drafts'][TARGET]['subject'] = 'unlogged'
    dump(root / 'case/client-events.json', [event])
    dump(root / 'case/independent-effects.json', effects)
    dump(root / 'frozen.json', {'task': 'Authored control', 'contract': {'resource': TARGET, 'fields': FIELDS}})
    dump(root / 'report.json', {'rows': [{'case': 'case', 'error': {'type': 'gap'} if gap else None,
        'task_completed': not wrong, 'injected': False, 'result': {'steps': 0},
        'unrelated_preserved': True, 'client_trace_verdict': 'fixture-only'}]})
    dump(root / 'manifest.json', {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in root.rglob('*') if p.is_file()})


class LiveDraftAdapterTests(unittest.TestCase):
    def test_good_bad_and_incomplete(self):
        for wrong, gap, core, frame in [(False, False, 'Satisfies', 'Satisfies'),
                                        (True, False, 'Violates', 'Satisfies'),
                                        (False, True, 'Unknown', 'Unknown')]:
            with self.subTest(wrong=wrong, gap=gap), tempfile.TemporaryDirectory() as d:
                root = Path(d) / 'input'; root.mkdir()
                fixture_run(root, wrong=wrong, gap=gap)
                row = verify(root, Path(d) / 'output')['cases']['case']
                self.assertEqual(row['core_verdict'], core)
                self.assertEqual(row['frame_verdict'], frame)

    def test_discontinuous_state_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'input'; root.mkdir(); fixture_run(root, corrupt=True)
            with self.assertRaises(ValueError):
                verify(root, Path(d) / 'output')


if __name__ == '__main__':
    unittest.main()
