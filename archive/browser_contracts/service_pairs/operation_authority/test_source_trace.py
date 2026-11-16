import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from .source_trace import file_hash, record_source_path


class SourcePathTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/'verb.py'
        self.path.write_text('def action(value):\n    if value:\n        return 1\n    raise ValueError("private value")\n')
        spec = importlib.util.spec_from_file_location('source_trace_fixture',self.path)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.binding = {self.path:file_hash(self.path)}

    def test_actual_branch_and_no_values(self):
        with record_source_path(self.binding) as r:
            self.assertEqual(self.module.action(True),1)
        self.assertTrue(r['path_coverage_complete'])
        self.assertTrue(r['returned_normally'])
        self.assertIn(3,[e['line'] for e in r['events']])
        self.assertNotIn(4,[e['line'] for e in r['events']])
        self.assertFalse(any('locals' in e for e in r['events']))
        self.assertIsNone(sys.gettrace())

    def test_exception_retained_without_message(self):
        with self.assertRaises(ValueError):
            with record_source_path(self.binding) as r:
                self.module.action(False)
        self.assertFalse(r['returned_normally'])
        self.assertNotIn('private value',str(r))
        self.assertIn('ValueError',[e.get('exception_type') for e in r['events']])

    def test_stale_source_rejected(self):
        self.path.write_text('changed')
        with self.assertRaises(ValueError):
            with record_source_path(self.binding): pass

    def test_overflow_is_incomplete(self):
        with record_source_path(self.binding,max_events=1) as r:
            self.module.action(True)
        self.assertTrue(r['overflow'])
        self.assertFalse(r['path_coverage_complete'])

    def test_no_execution_is_not_coverage(self):
        with record_source_path(self.binding) as r: pass
        self.assertFalse(r['path_coverage_complete'])

    def test_post_execution_source_drift(self):
        with record_source_path(self.binding) as r:
            self.module.action(True)
            self.path.write_text('changed')
        self.assertFalse(r['path_coverage_complete'])


if __name__=='__main__': unittest.main()
