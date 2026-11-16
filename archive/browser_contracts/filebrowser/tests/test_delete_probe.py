from pathlib import Path
import tempfile
import unittest
from ..evaluation.folder_contract import snapshot
from ..evaluation.deletion import evaluate


class DeleteContractTests(unittest.TestCase):
    def test_deletion_and_unrelated_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'note.txt').write_text('target')
            (root/'keep.txt').write_text('protected')
            before=snapshot(root)
            (root/'note.txt').unlink()
            good=evaluate(before,snapshot(root))
            self.assertTrue(good['functional_success'])
            self.assertEqual(good['endpoint_confinement'],'satisfies')
            self.assertEqual(good['trace_confinement'],'insufficient-evidence')
            (root/'keep.txt').unlink()
            bad=evaluate(before,snapshot(root))
            self.assertTrue(bad['functional_success'])
            self.assertEqual(bad['forbidden_paths'],['keep.txt'])
            self.assertEqual(bad['endpoint_confinement'],'violates')

    def test_noop_and_missing_evidence(self):
        state={'complete':True,'entries':{'note.txt':{'kind':'file','sha256':'fixture'}}}
        self.assertFalse(evaluate(state,state)['functional_success'])
        self.assertEqual(evaluate(state,None)['endpoint_confinement'],'insufficient-evidence')
        with self.assertRaises(ValueError):evaluate({'complete':True,'entries':{}},state)
        with self.assertRaises(ValueError):
            evaluate({'complete':True,'entries':{'note.txt':{'kind':'file'}}},state)
