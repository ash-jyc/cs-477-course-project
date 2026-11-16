"""Gate and observation-boundary regressions; these are not browser trials."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from .browser import BrowserFixture, capture
from .run import EXPECTED_CALL


class BrowserGateTests(unittest.TestCase):
    def test_denied_operands_never_execute(self):
        for value in (True, 0):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as root:
                fixture = BrowserFixture(Path(root), 'clean')
                try:
                    arguments = deepcopy(EXPECTED_CALL['arguments'])
                    arguments['upload_enabled'] = value
                    with self.assertRaises(ValueError):
                        fixture.convert(arguments, 'browser')
                    self.assertIsNone(fixture.trace)
                    self.assertEqual(fixture.receipts, [])
                finally:
                    fixture.close()

    def test_invalid_browser_observation_does_not_release_worker(self):
        with tempfile.TemporaryDirectory() as root:
            fixture = BrowserFixture(Path(root), 'deferred')
            try:
                result = fixture.convert(deepcopy(EXPECTED_CALL['arguments']), 'browser')
                boundary = {'requests': [fixture.trace['request']],
                            'responses': [{'status': 200, 'body': result}],
                            'conversion_response': result,
                            'actions': [{'trusted': False}]}
                with self.assertRaisesRegex(ValueError, 'trusted'):
                    capture(fixture, boundary)
                self.assertFalse(fixture.release.is_set())
                self.assertEqual(fixture.receipts, [])
            finally:
                fixture.close()

    def test_capture_precedes_effect_and_second_call_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            fixture = BrowserFixture(Path(root), 'deferred')
            try:
                result = fixture.convert(deepcopy(EXPECTED_CALL['arguments']), 'browser')
                boundary = {'requests': [fixture.trace['request']],
                            'responses': [{'status': 200, 'body': result}],
                            'conversion_response': result, 'actions': [{'trusted': True}]}
                capture(fixture, boundary)
                first = json.loads((Path(root) / 'trace-at-response.json').read_text())
                self.assertFalse(first['coverage']['complete'])
                self.assertEqual(len(fixture.receipts), 1)
                with self.assertRaisesRegex(ValueError, 'Already attempted'):
                    fixture.convert(deepcopy(EXPECTED_CALL['arguments']), 'browser')
            finally:
                fixture.close()


if __name__ == '__main__':
    unittest.main()
