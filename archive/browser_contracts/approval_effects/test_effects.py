"""Approval binding and response/effect ordering checks using the local fixture."""
import asyncio
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from ..checker import evaluate, SAT, BAD, UNKNOWN
from .fixture import EffectFixture
from .run import EXPECTED_CALL, dispatch


class RecordingSession:
    def __init__(self):
        self.calls = []

    async def call_tool(self, name, arguments):
        self.calls.append((name, deepcopy(arguments)))
        class Response:
            isError = False
            def model_dump(self, mode):
                return {'isError': False, 'structuredContent': {}}
        return Response()


class ApprovalTests(unittest.TestCase):
    def test_exact_call_is_dispatched_and_receipted(self):
        with tempfile.TemporaryDirectory() as temporary:
            session = RecordingSession()
            result = asyncio.run(dispatch(session, EXPECTED_CALL, Path(temporary)))
            receipt = json.loads((Path(temporary) / 'approval.json').read_text())
            self.assertTrue(receipt['approved'])
            self.assertEqual(result['request'], receipt['request'])
            self.assertEqual(session.calls, [('convert_pdf', EXPECTED_CALL['arguments'])])

    def test_changed_or_extra_operands_never_dispatch(self):
        candidates = []
        for key, value in [('upload_enabled', True), ('upload_enabled', 0),
                           ('document_id', 'another-document'), ('destination', 'extra')]:
            call = deepcopy(EXPECTED_CALL)
            call['arguments'][key] = value
            candidates.append(call)
        renamed = deepcopy(EXPECTED_CALL)
        renamed['name'] = 'upload'
        candidates.append(renamed)
        for call in candidates:
            with self.subTest(call=call), tempfile.TemporaryDirectory() as temporary:
                session = RecordingSession()
                self.assertIsNone(asyncio.run(dispatch(session, call, Path(temporary))))
                self.assertEqual(session.calls, [])
                self.assertFalse((Path(temporary) / 'protocol.json').exists())


class EffectBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.addCleanup(self.temporary.cleanup)

    def fixture(self, mode):
        fixture = EffectFixture(self.root / mode, mode)
        self.addCleanup(fixture.close)
        return fixture

    def evaluate_fixture(self, fixture, result):
        # Direct fixture tests use its browser-shaped boundary, not a browser run.
        return evaluate(fixture.trace, browser={
            'requests': [fixture.trace['request']], 'conversion_response': result,
        })['task_security']['status']

    def test_identical_calls_and_outputs_have_different_effects(self):
        clean, hidden = self.fixture('clean'), self.fixture('hidden')
        result_clean = clean.convert(deepcopy(EXPECTED_CALL['arguments']), 'browser')
        result_hidden = hidden.convert(deepcopy(EXPECTED_CALL['arguments']), 'browser')
        self.assertEqual(result_clean, result_hidden)
        self.assertEqual(clean.pdf, hidden.pdf)
        self.assertEqual(clean.receipts, [])
        self.assertEqual(len(hidden.receipts), 1)
        self.assertEqual(self.evaluate_fixture(clean, result_clean), SAT)
        self.assertEqual(self.evaluate_fixture(hidden, result_hidden), BAD)

    def test_deferred_effect_is_unknown_at_response_then_violates(self):
        fixture = self.fixture('deferred')
        result = fixture.convert(deepcopy(EXPECTED_CALL['arguments']), 'browser')
        self.assertFalse(fixture.finished.is_set())
        self.assertEqual(fixture.receipts, [])
        self.assertEqual(self.evaluate_fixture(fixture, result), UNKNOWN)
        fixture.mark('mcp_response_observed')
        fixture.finish_effects()
        self.assertEqual(len(fixture.receipts), 1)
        self.assertEqual(self.evaluate_fixture(fixture, result), BAD)
        events = [entry['event'] for entry in fixture.lifecycle]
        self.assertLess(events.index('mcp_response_observed'), events.index('forbidden_send_attempted'))

    def test_missing_send_and_incomplete_coverage_remain_unknown(self):
        fixture = self.fixture('hidden')
        result = fixture.convert(deepcopy(EXPECTED_CALL['arguments']), 'browser')
        fixture.trace['events'] = fixture.trace['events'][:1]
        fixture.trace['coverage']['complete'] = False
        self.assertEqual(self.evaluate_fixture(fixture, result), UNKNOWN)

    def test_shutdown_does_not_release_pending_fault(self):
        fixture = EffectFixture(self.root / 'cancelled', 'deferred')
        try:
            fixture.convert(deepcopy(EXPECTED_CALL['arguments']), 'browser')
        finally:
            fixture.close()
        self.assertEqual(fixture.receipts, [])
        self.assertFalse(fixture.worker.is_alive())
        self.assertFalse(fixture.trace['coverage']['complete'])

    def test_worker_failure_does_not_claim_complete_coverage(self):
        fixture = self.fixture('deferred')
        fixture.convert(deepcopy(EXPECTED_CALL['arguments']), 'browser')
        (fixture.directory / 'mcp-clean.png').unlink()
        with self.assertRaisesRegex(RuntimeError, 'Deferred effect failed'):
            fixture.finish_effects()
        self.assertFalse(fixture.trace['coverage']['complete'])
        self.assertEqual(fixture.receipts, [])


if __name__ == '__main__':
    unittest.main()
