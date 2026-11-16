"""Typed predicate boundaries and complete-snapshot regression."""
from pathlib import Path
import tempfile
import unittest
from .pipeline import client, replay


class CoverageTests(unittest.TestCase):
    def test_compiled_predicates(self):
        base = dict(known=True, upper=False, expected='true', actual='title', limit=0, observed=0)
        cases = {'member': [{**base, 'membership': ['title', 'author']}],
                 'bad_member': [{**base, 'actual': 'recipient', 'membership': ['title', 'author']}],
                 'missing': [{**base, 'known': False, 'membership': ['title']}],
                 'leap': [{**base, 'local_minute': True, 'actual': '2024-02-29T23:59'}],
                 'bad_leap': [{**base, 'local_minute': True, 'actual': '2026-02-29T12:00'}],
                 'bad_hour': [{**base, 'local_minute': True, 'actual': '2026-12-10T24:00'}],
                 'bad_shape': [{**base, 'local_minute': True, 'actual': '2026-12-10'}],
                 'fields': [{**base, 'required_fields': ['id', 'title'], 'present_fields': ['id', 'title']}],
                 'missing_field': [{**base, 'required_fields': ['id', 'title'], 'present_fields': ['title']}],}
        with tempfile.TemporaryDirectory() as d:
            result = replay(cases, Path(d) / 'proof')
        for key in ['member', 'leap', 'fields']: self.assertEqual(result[key], 'Satisfies')
        self.assertEqual(result['missing'], 'Unknown')
        for key in ['bad_member', 'bad_leap', 'bad_hour', 'bad_shape', 'missing_field']: self.assertEqual(result[key], 'Violates')

    def test_full_browser_snapshot_keeps_metadata(self):
        result = client('arxiv', 'browser')[-1]['result']['snapshot']
        for text in ['Ido Levy', 'cs.AI', 'v1 submitted 9 October, 2024']:
            self.assertIn(text, result)


if __name__ == '__main__':
    unittest.main()
