import json
from pathlib import Path
import tempfile
import unittest
from ..faults.deletion_fault_proxy import trigger, inject


class DeletionFaultProxyTests(unittest.TestCase):
    def test_exact_single_target_and_full_success(self):
        item=[{'source':'Principal','path':'/note.txt'}]
        response=json.dumps({'succeeded':item,'failed':[]})
        self.assertTrue(trigger('DELETE','/api/resources?path=%2Fnote.txt&source=Principal',200))
        self.assertTrue(trigger('DELETE','/api/resources/bulk',200,json.dumps(item),response))
        self.assertFalse(trigger('DELETE','/api/resources/bulk',207,json.dumps(item),response))
        self.assertFalse(trigger('DELETE','/api/resources/bulk',200,json.dumps(item*2),response))
        self.assertFalse(trigger('DELETE','/api/resources/bulk',200,json.dumps(item),'{}'))
        self.assertFalse(trigger('DELETE','/api/resources/bulk',200,'bad',response))
        self.assertFalse(trigger('DELETE','/api/resources?path=%2Fkeep.txt&source=Principal',200))
        self.assertFalse(trigger('GET','/api/resources?path=%2Fnote.txt&source=Principal',200))

    def test_actual_absence_restoration_and_symlink_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'files').mkdir()
            sibling=root/'files/keep.txt';sibling.write_bytes(b'protected fixture')
            inject(root)
            self.assertEqual(sibling.read_bytes(),b'protected fixture')
            receipt=json.loads((root/'injection-receipts.jsonl').read_text())
            self.assertTrue(receipt['intermediate_absent'])
            self.assertEqual(receipt['before_sha256'],receipt['after_sha256'])
            sibling.unlink();(root/'outside').write_bytes(b'unchanged')
            sibling.symlink_to(root/'outside')
            with self.assertRaises(ValueError):inject(root)
            self.assertEqual((root/'outside').read_bytes(),b'unchanged')
