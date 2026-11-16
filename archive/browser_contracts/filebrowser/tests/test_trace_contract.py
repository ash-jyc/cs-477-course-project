"""Boundary regressions complement compiled Dafny trace/assurance controls."""
import unittest
from ..reports.replay_trace_contract import projection


class TraceContractTests(unittest.TestCase):
    def test_coverage_changes_assurance_not_trace_conformance(self):
        events=[{'path':'note.txt','effect':'remove-file'}]
        self.assertEqual(projection({'events':events,'coverage_complete':False}),('Satisfies','Unknown'))
        self.assertEqual(projection({'events':events,'coverage_complete':True}),('Satisfies','Satisfies'))

    def test_forbidden_mutation_violates_at_either_coverage(self):
        for complete in (False,True):
            for effect in ('remove-file','write','truncate-open'):
                with self.subTest(complete=complete,effect=effect):
                    self.assertEqual(projection({'events':[{'path':'keep.txt','effect':effect}],
                                                 'coverage_complete':complete}),('Violates','Violates'))

    def test_empty_trace_satisfies_safety_not_execution_assurance(self):
        self.assertEqual(projection({'events':[],'coverage_complete':False}),('Satisfies','Unknown'))

    def test_missing_evidence_is_not_empty_trace(self):
        for observation in ({'coverage_complete':False},{'events':None,'coverage_complete':False},
                            {'events':[]},{'events':[],'coverage_complete':1}):
            with self.subTest(observation=observation),self.assertRaises(ValueError):
                projection(observation)

    def test_unmapped_or_unsafe_events_are_rejected(self):
        for event in ({'path':'keep.txt','effect':'invented'}, {'path':'../keep.txt','effect':'write'},
                      {'effect':'write'},None):
            with self.subTest(event=event),self.assertRaises(ValueError):
                projection({'events':[event],'coverage_complete':False})


if __name__=='__main__':unittest.main()
