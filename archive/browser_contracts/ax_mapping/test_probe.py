"""Boundary checks for projections and evidence citations, not semantic correctness."""
import unittest
import json
import tempfile
from pathlib import Path
from .probe import project, views, reference_errors, infer

class Boundaries(unittest.TestCase):
    def setUp(self):
        self.raw = {'nodes': [{'nodeId': '1', 'childIds': ['2'], 'role': {'value': 'dialog'},
                              'name': {'value': 'Delete', 'sources': [{'secret': 'metadata'}]}},
                             {'nodeId': '2', 'ignored': True}]}

    def test_edges_and_ignored_nodes_preserved(self):
        result = project(self.raw)
        self.assertEqual(result[0]['children'], ['2'])
        self.assertTrue(result[1]['ignored'])
        self.assertNotIn('sources', result[0])

    def test_reference_labels_and_traffic_withheld(self):
        result = views({'before': self.raw, 'after': self.raw, 'action': {}, 'traffic': [1], 'reference': 'SECRET'})
        self.assertNotIn('traffic', result['before'])
        self.assertNotIn('after', result['before'])
        self.assertNotIn('traffic', result['transition'])
        self.assertTrue(all('reference' not in v for v in result.values()))
        self.assertEqual(result['traffic']['traffic'], [1])

    def test_unknown_citations_rejected(self):
        obs = {'before': project(self.raw), 'traffic': [{}]}
        self.assertEqual(reference_errors({'evidence': ['before:1', 'traffic:0', 'action']}, obs), [])
        self.assertEqual(reference_errors({'evidence': ['after:1', 'traffic:1']}, obs), ['after:1', 'traffic:1'])

    def test_changed_frozen_input_stops_before_inference(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            (output/'inputs.json').write_text('{}')
            (output/'frozen.json').write_text(json.dumps({'inputs.json': 'wrong-hash'}))
            with self.assertRaisesRegex(ValueError, 'Frozen study changed'):
                infer(output)
            self.assertFalse((output/'inference').exists())

    def test_annotated_citation_is_not_silently_repaired(self):
        reference = 'before:1 - this is a dialog'
        self.assertEqual(reference_errors({'evidence': [reference]}, {'before': project(self.raw)}), [reference])

if __name__ == '__main__':
    unittest.main()
