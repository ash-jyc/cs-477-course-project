"""Reject broken provenance and promoted causal/privileged claims in records."""
import copy
from pathlib import Path
import tempfile
import unittest
from jsonschema import ValidationError
from .record import read_json, validate

ROOT = Path(__file__).resolve().parents[1] / 'evidence/browser-interaction-20261023'


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.record = read_json(ROOT / 'record.json')

    def reject(self):
        with self.assertRaises((ValueError, ValidationError)):
            validate(self.record, ROOT)

    def test_retained_record(self):
        result = validate(self.record, ROOT)
        self.assertEqual(result['actions'], 8)
        self.assertEqual(result['observations'], 15)
        self.assertEqual(result['artifacts_verified'], 10)

    def test_changed_evidence_hash(self):
        self.record['artifacts']['interaction.json']['sha256'] = '0' * 64
        self.reject()

    def test_path_escape(self):
        self.record['artifacts']['interaction.json']['path'] = '../interaction.json'
        self.reject()

    def test_unknown_artifact_and_bad_pointer(self):
        self.record['actions'][0]['evidence']['artifact'] = 'missing'
        self.reject()
        self.record['actions'][0]['evidence'] = {'artifact': 'interaction.json', 'pointer': '/actions/999'}
        self.reject()

    def test_duplicate_action_and_observation(self):
        self.record['actions'].append(copy.deepcopy(self.record['actions'][0]))
        self.reject()
        self.record['actions'].pop()
        self.record['observations'].append(copy.deepcopy(self.record['observations'][0]))
        self.reject()

    def test_changed_dispatch_is_not_accepted(self):
        self.record['actions'][0]['dispatch'] = 'error'
        self.reject()

    def test_unknown_or_mismatched_action_window(self):
        self.record['observations'][0]['action_window'] = 'nonexistent'
        self.reject()
        self.record['observations'][0]['action_window'] = 'a08'
        self.reject()

    def test_window_cannot_be_promoted_to_causality(self):
        self.record['observations'][0]['relation'] = 'caused-by'
        self.reject()

    def test_oracle_cannot_support_client_verdict(self):
        self.record['assessments'][-1]['boundary'] = 'client'
        self.reject()

    def test_stopped_without_time_and_effect_closure(self):
        self.record['collection']['termination'] = 'collector-stopped'
        self.reject()
        self.record['collection']['termination'] = 'snapshot-export'
        self.record['collection']['effect_closure'] = 'complete'
        self.reject()

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / 'ambiguous.json'
            p.write_text('{"status":"Unknown","status":"Satisfies"}', encoding='utf-8')
            with self.assertRaises(ValueError):
                read_json(p)


if __name__ == '__main__':
    unittest.main()
