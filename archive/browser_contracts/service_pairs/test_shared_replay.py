"""Regression checks for semantic-review amendments; no external calls."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from .pipeline import bindings, replay
from .shared_replay import abstract_presence, disposition, load, prepare, source_identity

SOURCE = Path(__file__).parent / 'evidence/pipeline-v1-20261026'


class SharedReplayTests(unittest.TestCase):
    def test_no_fuzzy_source_aliases(self):
        self.assertEqual(source_identity('arXiv'), 'arxiv.org')
        self.assertEqual(source_identity('https://arxiv.org.evil.example'), 'https://arxiv.org.evil.example')

    def test_observation_not_requested_value(self):
        self.assertFalse(abstract_presence({'include_abstract': True, 'abstract_present': False}))
        with self.assertRaises(ValueError):
            abstract_presence({'include_abstract': True})
        with self.assertRaises(ValueError):
            abstract_presence({'abstract_present': 'true'})

    def test_filters_and_zero_hit_guard(self):
        task = bindings('arxiv', 'browser')
        self.assertEqual(disposition('arxiv', {'id': 'category_filter'}, task, {})[0], 'NotApplicable')
        task['category'] = 'cs.AI'
        self.assertEqual(disposition('arxiv', {'id': 'category_filter'}, task, {})[0], 'Check')
        self.assertEqual(disposition('arxiv', {'id': 'zero_hits'}, task,
                                    {'returned paper count': {'known': True, 'value_json': '0'}})[0], 'Check')

    def test_compiled_wrong_observations_still_violate(self):
        spec = load(SOURCE / 'specs/arxiv/candidate.json')
        translation = load(SOURCE / 'translations/arxiv_browser/candidate.json')
        original = deepcopy(translation)
        for fact in translation['facts']:
            if fact['field'] == 'search source':
                fact['value_json'] = '"https://other.example"'
            if fact['field'] == 'returned paper abstract inclusion':
                fact['value_json'] = '{"include_abstract":true,"abstract_present":false}'
        rows, clauses, _ = prepare('arxiv', spec, translation, bindings('arxiv', 'browser'))
        with tempfile.TemporaryDirectory() as directory:
            results = replay({'wrong': rows}, Path(directory) / 'proof')
        self.assertEqual(results['wrong'], 'Violates')
        for item in clauses:
            if item['clause']['id'] in {'search_source', 'abstract_option'}:
                self.assertEqual(results[f'wrong/{item["comparison_index"]}'], 'Violates')
        self.assertEqual(len(clauses), len(spec['clauses']))
        self.assertEqual(translation['records'], original['records'])

    def test_prepare_preserves_inputs_and_unknown_safety(self):
        spec = load(SOURCE / 'specs/gmail/candidate.json')
        translation = load(SOURCE / 'translations/gmail_webverb/candidate.json')
        before = deepcopy((spec, translation))
        rows, clauses, _ = prepare('gmail', spec, translation, bindings('gmail', 'webverb'))
        self.assertEqual((spec, translation), before)
        for item in clauses:
            if item['clause']['id'] in {'never_send', 'other_drafts_preserved'}:
                self.assertFalse(rows[item['comparison_index']]['known'])


if __name__ == '__main__':
    unittest.main()
