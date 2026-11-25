"""Protect provenance and task-contract links against malformed dataset edits."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from manage import ROOT, safe_target, validate_metadata, validate_sources


class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        base = Path(self.temp.name)
        self.root = base / "datasets/mcp_contracts"
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns("__pycache__", ".cache"))
        shutil.copytree(ROOT / ".cache/pdf", self.root / ".cache/pdf")
        model = base / "archive/browser_contracts/UploadContract.dfy"
        model.parent.mkdir()
        shutil.copyfile(ROOT / "../../../archive/browser_contracts/UploadContract.dfy", model)

    def tearDown(self):
        self.temp.cleanup()

    def mutate(self, name, change):
        path = self.root / name
        data = json.loads(path.read_text())
        change(data)
        path.write_text(json.dumps(data))

    def test_retained_sources_and_links_validate(self):
        self.assertEqual(validate_sources(self.root)["source_files_verified"], 24)

    def test_modified_source_is_detected(self):
        path = self.root / "sources/figma/src/utils/local-path.ts"
        path.write_text(path.read_text() + "\n// changed\n")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            validate_sources(self.root)

    def test_unknown_contract_is_rejected(self):
        self.mutate("tasks.json", lambda rows: rows[0].update(contract_ids=["missing"]))
        with self.assertRaisesRegex(ValueError, "unknown task contract"):
            validate_metadata(self.root)

    def test_wrong_tool_contract_is_rejected(self):
        self.mutate("tasks.json", lambda rows: rows[0].update(contract_ids=["EXCEL-READ-ONLY-v1"]))
        with self.assertRaisesRegex(ValueError, "does not apply"):
            validate_metadata(self.root)

    def test_unlicensed_source_cannot_be_marked_for_vendoring(self):
        self.mutate("catalog.json", lambda data: data["servers"][0]["files"][0].update(local_path="sources/pdf/file.py"))
        with self.assertRaisesRegex(ValueError, "local cache"):
            validate_metadata(self.root)

    def test_path_escape_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "invalid local source path"):
            safe_target(self.root, "../../outside.py")


if __name__ == "__main__":
    unittest.main()
