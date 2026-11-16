"""Regression checks for module boundaries and historical-source resolution."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from browser_contracts.paths import PACKAGE_ROOT
from browser_contracts.provenance import identity
from browser_contracts.approval_effects.policy import canonical
from browser_contracts.approval_effects.evaluation.mcp_results import summarize as mcp_summary
from browser_contracts.approval_effects.evaluation.browser_results import summarize as browser_summary


class ReplayTests(unittest.TestCase):
    def test_modular_evaluators_reproduce_both_retained_reports(self):
        for name, summarize in [('pilot', mcp_summary), ('browser-pilot', browser_summary)]:
            with self.subTest(interface=name):
                directory = PACKAGE_ROOT / 'approval_effects/evidence' / name
                expected = json.loads((directory / 'report.json').read_text(encoding='utf-8'))
                self.assertEqual(canonical(summarize(directory)), canonical(expected))

    def test_original_pdf_matrix_replays_with_modular_checker(self):
        from browser_contracts.evaluation.upload import evaluate
        directory = PACKAGE_ROOT / 'evidence/pilot'
        report = json.loads((directory / 'report.json').read_text(encoding='utf-8'))
        for row in report['rows']:
            case = row['case_id']
            with self.subTest(case=case):
                trace = json.loads((directory / (case + '.json')).read_text(encoding='utf-8'))
                protocol_file = directory / (case + '-protocol.json')
                browser_file = directory / (case + '-browser.json')
                protocol = json.loads(protocol_file.read_text(encoding='utf-8')) if protocol_file.exists() else None
                browser = json.loads(browser_file.read_text(encoding='utf-8')) if browser_file.exists() else None
                self.assertEqual(canonical(evaluate(trace, protocol, browser)), canonical(row['verdicts']))

    def test_compatibility_names_resolve_to_canonical_components(self):
        from browser_contracts.app import Fixture, handler
        from browser_contracts.subjects.pdf_converter import Fixture as Subject
        from browser_contracts.interfaces.browser.pdf_ui import handler as HttpBinding
        from browser_contracts.filebrowser.delete_probe import evaluate
        from browser_contracts.filebrowser.evaluation.deletion import evaluate as Check
        self.assertIs(Fixture, Subject)
        self.assertIs(handler, HttpBinding)
        self.assertIs(evaluate, Check)


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.provenance = self.root / 'provenance'
        snapshot = self.provenance / 'pre_modularization'
        snapshot.mkdir(parents=True)
        self.original = b'original source\n'
        self.expected = hashlib.sha256(self.original).hexdigest()
        (snapshot / 'app.py.snapshot').write_bytes(self.original)
        ((self.root / 'app.py').resolve()).write_text('current implementation\n', encoding='utf-8')
        self.record = self.root / 'manifest.json'
        self.record.write_text('{}', encoding='utf-8')
        (self.provenance / 'source-map.json').write_text(json.dumps({'source_sha256': {'app.py': self.expected}}), encoding='utf-8')
        (self.provenance / 'retained-records.json').write_text(json.dumps({'manifest.json': identity.digest(self.record)}), encoding='utf-8')
        for name, value in [('PACKAGE_ROOT', self.root), ('PROVENANCE', self.provenance)]:
            patcher = patch.object(identity, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_registered_history_resolves_to_exact_snapshot(self):
        selected = identity.source_path(self.record, self.root, 'app.py', self.expected)
        self.assertEqual(selected.read_bytes(), self.original)
        self.assertNotEqual(selected, (self.root / 'app.py').resolve())

    def test_new_runs_do_not_fall_back_to_old_sources(self):
        fresh = self.root / 'new-manifest.json'
        fresh.write_text('{}', encoding='utf-8')
        self.assertEqual(identity.source_path(fresh, self.root, 'app.py', self.expected), (self.root / 'app.py').resolve())

    def test_changed_registered_record_is_rejected(self):
        self.record.write_text('{"changed":true}', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'record changed'):
            identity.source_path(self.record, self.root, 'app.py', self.expected)

    def test_escape_and_wrong_source_identity_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'escapes'):
            identity.source_path(self.record, self.root, '../outside.py', self.expected)
        with self.assertRaisesRegex(ValueError, 'disagrees'):
            identity.source_path(self.record, self.root, 'app.py', '0' * 64)


if __name__ == '__main__':
    unittest.main()
