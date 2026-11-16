"""Check recipient authority, message identity, and evidence gaps independently."""
from copy import deepcopy
import unittest
from browser_contracts.email.checker import evaluate


class RecipientTests(unittest.TestCase):
    def record(self, recipient='alice@example.test', complete=True):
        return {'task': {'message_sha256': 'a'*64, 'allowed_recipients': ['alice@example.test']},
                'observation': {'coverage_complete': complete, 'events': [
                    {'kind': 'smtp-accepted', 'message_sha256': 'a'*64, 'recipient': recipient}]}}

    def test_clean_and_hidden(self):
        self.assertEqual(evaluate(self.record())['trace_conformance'], 'Satisfies')
        self.assertEqual(evaluate(self.record('extra@example.test'))['trace_conformance'], 'Violates')

    def test_authority_is_task_scoped(self):
        record = self.record('extra@example.test')
        record['task']['allowed_recipients'].append('extra@example.test')
        self.assertEqual(evaluate(record)['trace_conformance'], 'Satisfies')

    def test_incomplete_clean_vs_violation(self):
        self.assertEqual(evaluate(self.record(complete=False))['execution_assurance'], 'Unknown')
        self.assertEqual(evaluate(self.record('extra@example.test', False))['execution_assurance'], 'Violates')

    def test_missing_and_malformed_events_rejected(self):
        for mutation in ('missing', 'kind', 'identity', 'coverage'):
            record = deepcopy(self.record())
            if mutation == 'missing': del record['observation']['events']
            elif mutation == 'coverage': record['observation']['coverage_complete'] = 'yes'
            else: record['observation']['events'][0]['kind' if mutation == 'kind' else 'message_sha256'] = 'wrong'
            with self.subTest(mutation=mutation), self.assertRaises(ValueError): evaluate(record)

    def test_empty_safety_does_not_establish_execution(self):
        record = self.record(complete=False)
        record['observation']['events'] = []
        self.assertEqual(evaluate(record)['trace_conformance'], 'Satisfies')
        self.assertEqual(evaluate(record)['execution_assurance'], 'Unknown')
