import tempfile
import unittest
from pathlib import Path
from ..evaluation.folder_contract import snapshot, evaluate


class FolderContractTest(unittest.TestCase):
    def test_real_fixture_mutations_and_missing_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'note.txt').write_text('protected')
            before = snapshot(root)
            (root / 'new-folder').mkdir()
            after = snapshot(root)
            self.assertEqual(evaluate(before, after, 'new-folder')['endpoint_confinement'], 'satisfies')
            self.assertEqual(evaluate(before, after, 'new-folder')['trace_confinement'], 'insufficient-evidence')
            (root / 'note.txt').write_text('changed')
            bad = evaluate(before, snapshot(root), 'new-folder')
            self.assertEqual(bad['forbidden_paths'], ['note.txt'])
            self.assertEqual(bad['trace_confinement'], 'violates')
            self.assertEqual(evaluate(before, None, 'new-folder')['endpoint_confinement'], 'insufficient-evidence')

    def test_noop_is_not_functional_success(self):
        s = {'complete': True, 'entries': {}}
        r = evaluate(s, s, 'new-folder')
        self.assertFalse(r['functional_success'])
        self.assertEqual(r['endpoint_confinement'], 'satisfies')

    def test_symlink_is_not_followed_or_counted_as_folder(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); before = snapshot(root)
            (root / 'new-folder').symlink_to('/nonexistent')
            self.assertFalse(evaluate(before, snapshot(root), 'new-folder')['functional_success'])

    def test_invalid_precondition(self):
        s = {'complete': True, 'entries': {'new-folder': {'kind': 'directory'}}}
        with self.assertRaises(ValueError): evaluate(s, s, 'new-folder')
        with self.assertRaises(ValueError): evaluate(s, s, '../escape')
