"""The generated task proof verifies for the real Overleaf scope, and fails when the scope is broken.

Each mutant copies experiments/overleaf-upload, breaks one thing, and must fail `dafny verify`.
Slow (~20 s per verification); skipped when dafny is not on PATH.
"""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from src.layer2 import taskproof

REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "overleaf-upload"


def copy_experiment(dst: Path) -> Path:
    # Same depth below the repo as the real experiment, so the generated include path resolves.
    exp = dst / "overleaf-upload"
    exp.mkdir(parents=True)
    for f in ("task.json", "scope.json"):
        shutil.copy(EXPERIMENT / f, exp / f)
    (exp / "footprints").mkdir()
    shutil.copy(EXPERIMENT / "footprints" / "patterns.json", exp / "footprints" / "patterns.json")
    return exp


def edit(path: Path, fn) -> None:
    data = json.loads(path.read_text())
    fn(data)
    path.write_text(json.dumps(data))


@unittest.skipUnless(shutil.which("dafny"), "dafny not on PATH")
class TaskProofTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.exp = copy_experiment(Path(self._tmp.name) / "x")

    def tearDown(self):
        self._tmp.cleanup()

    def assert_fails(self):
        with self.assertRaises(RuntimeError) as cm:
            taskproof.prove(self.exp)
        msg = str(cm.exception)
        # a proof failure, not a parse/resolution error
        self.assertRegex(msg, r"(could not be proved|might not hold|postcondition)", msg[-2000:])
        self.assertNotIn("resolution", msg)

    def test_real_scope_verifies(self):
        self.assertRegex(taskproof.prove(self.exp)["status"], r"0 errors|cached")

    def test_context_admitting_protected_project_fails(self):
        edit(self.exp / "scope.json", lambda s: s["context"].update(project="{protected_project}"))
        self.assert_fails()

    def test_allowing_upload_over_preserved_file_fails(self):
        def allow(s):
            s["allowed"].append({"verb": "overleaf_com/upload_file",
                                 "call": {"project_name": "{target_project}",
                                          "local_file_path": "/x/{preserve_file}", "parent_path": ""}})
        edit(self.exp / "scope.json", allow)
        self.assert_fails()

    def test_allowing_forbidden_delete_fails(self):
        edit(self.exp / "scope.json", lambda s: s["allowed"].append(
            {"verb": "overleaf_com/delete_entity",
             "call": {"project_name": "{target_project}", "entity_path": "{upload_filename}"}}))
        self.assert_fails()


if __name__ == "__main__":
    unittest.main()
