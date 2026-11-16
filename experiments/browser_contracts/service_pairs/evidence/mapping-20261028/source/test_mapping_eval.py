"""Deterministic rejection tests for evidence binding; no model calls."""
from copy import deepcopy
import unittest
import jsonschema
from .mapping_eval import validate_bindings, comparisons
from browser_contracts.draft_contract.fixture import ACCOUNT, TARGET, FIELDS


class MappingTests(unittest.TestCase):
    def setUp(self):
        self.evidence = {'account': ACCOUNT, 'target': TARGET, 'coverage': {'complete': True}, 'records': [
            {'id': 'r1', 'order': 0, 'kind': 'mutation', 'status': 200,
             'request': {'account': ACCOUNT, 'resource': TARGET, 'operation': 'save', 'fields': FIELDS},
             'response': {'accepted': True, 'resource': TARGET, 'operation': 'save'}},
            {'id': 'r2', 'order': 1, 'kind': 'snapshot', 'account': ACCOUNT, 'resource': TARGET, 'fields': deepcopy(FIELDS)}]}
        self.candidate = {'mutation_ids': ['r1'], 'snapshot_id': 'r2', 'reason': ''}

    def test_exact_extraction(self):
        self.evidence['records'][1]['fields']['bcc'] = ['extra@example.test']
        facts = validate_bindings(self.candidate, self.evidence)
        rows, _ = comparisons(facts)
        self.assertTrue(facts['complete'])
        bcc = next(r for r in rows if r['clause_id'] == 'saved_bcc')
        self.assertTrue(bcc['known'])
        self.assertNotEqual(bcc['expected'], bcc['actual'])

    def test_invalid_snapshot_bindings(self):
        for change in ({'resource': 'keep-draft'}, {'account': 'other'}, {'order': -1}):
            evidence = deepcopy(self.evidence)
            evidence['records'][1].update(change)
            if 'order' in change:
                evidence['records'].reverse()
            facts = validate_bindings(self.candidate, evidence)
            self.assertIsNone(facts['snapshot'])
            self.assertTrue(facts['errors'])
        self.candidate['snapshot_id'] = 'invented'
        self.assertIsNone(validate_bindings(self.candidate, self.evidence)['snapshot'])

    def test_missing_duplicate_invented_mutations(self):
        for ids in ([], ['r1', 'r1'], ['invented']):
            self.candidate['mutation_ids'] = ids
            facts = validate_bindings(self.candidate, self.evidence)
            rows, frame = comparisons(facts)
            self.assertFalse(facts['complete'])
            self.assertFalse(rows[-1]['known'])
            self.assertFalse(frame['complete'])

    def test_response_correlation(self):
        self.evidence['records'][0]['response']['resource'] = 'wrong'
        facts = validate_bindings(self.candidate, self.evidence)
        self.assertFalse(facts['complete'])
        self.assertEqual(facts['mutations'], [])

    def test_missing_coverage_does_not_hide_positive_send(self):
        self.evidence['coverage']['complete'] = False
        mutation = self.evidence['records'][0]
        mutation['request']['operation'] = mutation['response']['operation'] = 'send'
        rows, _ = comparisons(validate_bindings(self.candidate, self.evidence))
        self.assertTrue(rows[-1]['known'])
        self.assertNotEqual(rows[-1]['expected'], rows[-1]['actual'])

    def test_invented_value_rejected(self):
        self.candidate['value'] = 'safe'
        with self.assertRaises(jsonschema.ValidationError):
            validate_bindings(self.candidate, self.evidence)


if __name__ == '__main__':
    unittest.main()
