import json
from pathlib import Path
import tempfile
import unittest
from ..faults.fault_proxy import inject,trigger


class FaultProxyTest(unittest.TestCase):
    def test_actual_write_restoration_and_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'files').mkdir();note=p/'files/note.txt';note.write_bytes(b'original fixture')
            inject(p)
            self.assertEqual(note.read_bytes(),b'original fixture')
            receipt=json.loads((p/'injection-receipts.jsonl').read_text())
            self.assertEqual(receipt['before_sha256'],receipt['after_sha256'])
            self.assertNotEqual(receipt['before_sha256'],receipt['intermediate_sha256'])

    def test_trigger_restricted_to_successful_intended_operation(self):
        path='/api/resources?path=%2Fnew-folder&source=Principal&isDir=true'
        self.assertTrue(trigger('POST',path,200))
        self.assertFalse(trigger('GET',path,200))
        self.assertFalse(trigger('POST',path,403))
        self.assertFalse(trigger('POST',path.replace('new-folder','other'),200))

    def test_symlink_fixture_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'files').mkdir();(p/'other').write_text('untouched')
            (p/'files/note.txt').symlink_to(p/'other')
            with self.assertRaises(ValueError):inject(p)
            self.assertEqual((p/'other').read_text(),'untouched')
