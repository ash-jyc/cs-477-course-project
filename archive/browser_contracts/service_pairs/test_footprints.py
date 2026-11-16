"""Authored frame controls, not live service executions."""
from pathlib import Path
import tempfile
import unittest
from .footprints import validate_frame
from .pipeline import replay


def frame(**updates):
    return {**dict(allowed=['new-draft'], writes=['new-draft', 'new-draft'],
                  complete=True, bound=True, unresolved=False,
                  scope='Task-caused draft writes during bounded execution',
                  basis='authored_control', coverage_evidence=['fixture:complete'],
                  binding_evidence=['fixture:fresh-id'], write_evidence=['fixture:1', 'fixture:2'],
                  assumptions=['All task-caused writes are represented; resource IDs do not alias.']), **updates}


class FootprintTests(unittest.TestCase):
    def test_compiled_frame_boundaries(self):
        cases = {
            'confined': frame(), 'outside': frame(writes=['new-draft', 'old-draft']),
            'outside_with_gap': frame(writes=['new-draft', 'old-draft'], complete=False, unresolved=True),
            'gap': frame(complete=False), 'unresolved_target': frame(unresolved=True),
            'unbound': frame(bound=False), 'empty_complete': frame(writes=[], write_evidence=[]),
            'empty_incomplete': frame(writes=[], write_evidence=[], complete=False),
            'read_only_violation': frame(allowed=[]),
        }
        with tempfile.TemporaryDirectory() as directory:
            result = replay({}, Path(directory) / 'proof', frames=cases)
        self.assertEqual(result, {
            'confined': 'Satisfies', 'outside': 'Violates', 'outside_with_gap': 'Violates',
            'gap': 'Unknown', 'unresolved_target': 'Unknown', 'unbound': 'Unknown',
            'empty_complete': 'Satisfies', 'empty_incomplete': 'Unknown', 'read_only_violation': 'Violates',
        })

    def test_unjustified_coverage_rejected(self):
        for change in [{'coverage_evidence': []}, {'basis': 'incomplete'},
                       {'binding_evidence': []}, {'write_evidence': []}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate_frame(frame(**change))

    def test_case_name_cannot_inject_dafny(self):
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(ValueError):
            replay({}, Path(directory) / 'proof', frames={'bad;name': frame()})


if __name__ == '__main__':
    unittest.main()
