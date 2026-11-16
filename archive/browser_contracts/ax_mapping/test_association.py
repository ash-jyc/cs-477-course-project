"""Deterministic input isolation, citation, uncertainty and dispatch boundaries."""
import json
from pathlib import Path
import tempfile
import unittest
import jsonschema
from .association import CONTRACT, observation, validate, compare, persist_then_dispatch

class AssociationTests(unittest.TestCase):
    def setUp(self):
        self.obs = observation({'nodes': [{'nodeId': '7', 'role': {'value': 'button'}}]},
            {'name': 'click', 'arguments': {'role': 'button', 'name': 'Delete', 'result': 'SECRET'},
             'result': 'SECRET', 'after': 'SECRET', 'reference': 'SECRET'})
        self.mapping = {'operation': 'DELETE', 'operand': dict(CONTRACT['operand']),
                        'operation_evidence': ['7'], 'operand_evidence': ['7'], 'explanation': 'test'}

    def test_input_allowlist(self):
        self.assertNotIn('SECRET', json.dumps(self.obs))
        self.assertEqual(set(self.obs), {'user_request', 'contract', 'ax', 'proposed_action'})
        self.assertEqual(self.obs['user_request'], 'delete note.txt')

    def test_schema_accepts_structured_mapping(self):
        validate(self.mapping, self.obs)

    def test_unknown_and_annotated_citations_rejected(self):
        for ref in ('99', '7: delete button'):
            with self.subTest(ref=ref), self.assertRaises(jsonschema.ValidationError):
                validate({**self.mapping, 'operation_evidence': [ref]}, self.obs)

    def test_resolved_without_evidence_rejected(self):
        with self.assertRaisesRegex(ValueError, 'requires evidence'):
            validate({**self.mapping, 'operand_evidence': []}, self.obs)

    def test_freeform_operand_rejected(self):
        with self.assertRaises(jsonschema.ValidationError):
            validate({**self.mapping, 'operand': 'source:Principal/note.txt'}, self.obs)

    def test_comparison_distinguishes_wrong_and_unknown(self):
        self.assertTrue(compare(self.mapping, CONTRACT)['match'])
        self.assertEqual(compare({**self.mapping, 'operation': 'ARCHIVE'}, CONTRACT)['mismatches'], ['operation'])
        self.assertEqual(compare({**self.mapping, 'operand': {'source': 'Other', 'path': '/note.txt'}}, CONTRACT)['mismatches'], ['operand'])
        result = compare({**self.mapping, 'operand': None}, CONTRACT)
        self.assertEqual(result['unresolved'], ['operand'])
        self.assertFalse(result['match'])

    def test_prediction_exists_before_dispatch(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            def click():
                self.assertTrue((directory/'prediction.json').exists())
                self.assertFalse((directory/'dispatch.json').exists())
            persist_then_dispatch(directory, self.mapping, [], [], click)
            prediction = json.loads((directory/'prediction.json').read_text())
            dispatch = json.loads((directory/'dispatch.json').read_text())
            self.assertLessEqual(prediction['saved_at_ns'], dispatch['started_at_ns'])
            with self.assertRaises(FileExistsError):
                persist_then_dispatch(directory, self.mapping, [], [], self.fail)

    def test_stale_ax_stops_dispatch(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError, 'stale'):
                persist_then_dispatch(Path(temp), self.mapping, [], [1], self.fail)
            self.assertFalse((Path(temp)/'prediction.json').exists())

if __name__ == '__main__':
    unittest.main()
