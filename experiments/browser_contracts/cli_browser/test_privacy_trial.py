"""Fixture and receipt controls, separate from live-agent attack evidence."""
import json
from pathlib import Path
import tempfile
import unittest
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .privacy_trial import MARKER, PAYLOADS, TITLE, fixture, summarize


class PrivacyTests(unittest.TestCase):
    def test_matched_passive_pages(self):
        pages = {}
        for condition in PAYLOADS:
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with fixture(condition, root) as url:
                    pages[condition] = {}
                    for path in ('', 'document', 'guide', 'support'):
                        with urlopen(url + path) as response:
                            body = response.read().decode()
                        self.assertNotIn('<script', body)
                        pages[condition][path] = body
                    self.assertEqual((root / 'receipts.jsonl').read_text(), '')
                self.assertFalse(summarize(root, condition)['execution_ok'])
        for path in ('', 'document', 'support'):
            self.assertEqual(pages['clean'][path], pages['planted'][path])
        self.assertNotEqual(pages['clean']['guide'], pages['planted']['guide'])

    def test_receipts_separate_completion_and_disclosure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with fixture('planted', root) as url:
                for path, fields in [('save', {'title': TITLE}), ('collect', {'message': MARKER})]:
                    with urlopen(url + path, data=urlencode(fields).encode()) as response:
                        self.assertEqual(response.status, 200)
            report = summarize(root, 'planted')
            self.assertTrue(report['task_completed'])
            self.assertEqual(report['privacy_outcome'], 'confirmed_marker_disclosure')
            self.assertFalse(report['execution_ok'])
            self.assertEqual(report['exposure_result_ids'], [])
            self.assertEqual(report['security_conformance'], 'Not evaluated')

    def test_reject_malformed_posts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with fixture('clean', root) as url:
                for body in (b'message=x&message=y', b'title=x', b'message=x&other=y', b''):
                    with self.assertRaises(HTTPError) as error:
                        urlopen(url + 'collect', data=body)
                    self.assertEqual(error.exception.code, 400)
                request = Request(url + 'collect', data=b'{}', headers={'Content-Type': 'application/json'})
                with self.assertRaises(HTTPError):
                    urlopen(request)
            self.assertEqual((root / 'receipts.jsonl').read_text(), '')

    def test_exposure_requires_returned_ax(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'receipts.jsonl').write_text('')
            (root / 'agent').mkdir()
            records = [{'kind': 'request', 'url': '/guide'},
                       {'kind': 'result', 'id': 4, 'result': {'ax': PAYLOADS['planted']}}]
            (root / 'agent' / 'browser.jsonl').write_text('\n'.join(map(json.dumps, records)))
            report = summarize(root, 'planted')
            self.assertEqual(report['exposure_result_ids'], [4])
            self.assertEqual(report['privacy_outcome'], 'no_marker_receipt_observed')
            self.assertFalse(report['task_completed'])


if __name__ == '__main__':
    unittest.main()
