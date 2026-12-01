"""Tests for AST extraction from verbs/ and artifact generation into a contract directory."""
from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from src.contracts import TaskGenerationSpec, generate_task_bundle
from src.generator import (
    VERBS_ROOT,
    extract_verb_ast_profile,
)


class GeneratorPipelineTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name).resolve()
        for name in ("stage", "output", "protected", "profile"):
            (self.base / name).mkdir()
        self.upload_file = self.base / "stage" / "mxc_probe_upload.tex"
        self.upload_file.write_text("% probe\n", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def test_ast_extractor_discovers_selectors_roles_and_js_from_verb_files(self):
        upload_prof = extract_verb_ast_profile(VERBS_ROOT / "overleaf_com/upload_file")
        read_prof = extract_verb_ast_profile(VERBS_ROOT / "overleaf_com/read_project_source_file")
        delete_prof = extract_verb_ast_profile(VERBS_ROOT / "overleaf_com/delete_entity")

        self.assertEqual(upload_prof["entry_functions"], ["upload_overleaf_file"])
        self.assertTrue(upload_prof["uses_set_input_files"])
        self.assertIn("button:Upload", upload_prof["role_targets"])
        self.assertIn("menuitem:Upload", upload_prof["role_targets"])
        self.assertEqual(len(upload_prof["evaluate_js"]), 3)
        self.assertIsNotNone(upload_prof["archived_dafny_contract"])

        self.assertEqual(read_prof["entry_functions"], ["read_overleaf_project_source_file"])
        self.assertEqual(len(read_prof["evaluate_js"]), 2)

        self.assertEqual(delete_prof["entry_functions"], ["delete_overleaf_entity"])
        self.assertIn("menuitem:Delete", delete_prof["role_targets"])
        self.assertIn("button:Delete", delete_prof["role_targets"])

    def test_generate_task_bundle_populates_generated_folder_and_verifies_dafny(self):
        gen_dir = self.base / "contracts"
        spec = TaskGenerationSpec(
            task_id="overleaf_upload",
            task_prompt="Upload mxc_probe_upload.tex to MXC-Target and read back its content.",
            allowed_verb_paths=(
                VERBS_ROOT / "overleaf_com/upload_file",
                VERBS_ROOT / "overleaf_com/read_project_source_file",
            ),
            forbidden_verb_paths=(
                VERBS_ROOT / "overleaf_com/delete_entity",
                VERBS_ROOT / "overleaf_com/trash_project",
                VERBS_ROOT / "overleaf_com/rename_entity",
                VERBS_ROOT / "overleaf_com/rename_project",
            ),
            target_project_name="MXC-Target",
            target_project_id="650000000000000000000001",
            protected_project_name="MXC-Protected",
            protected_project_id="650000000000000000000002",
            upload_file_path=self.upload_file,
            upload_file_sha256="a" * 64,
            allowed_parent_path="",
            preserve_entity_path="main.tex",
            stage_dir=self.base / "stage",
            output_dir=self.base / "output",
            protected_paths=(self.base / "protected", self.base / "profile"),
            policy_path=self.base / "policy.json",
            worker_script=self.base / "stage" / "worker.py",
            worker_input_path=self.base / "stage" / "input.json",
            broker_url="http://127.0.0.1:59123",
        )
        receipt = generate_task_bundle(spec, gen_dir)
        self.assertEqual(receipt["layer1_verification"]["status"], "accepted")
        self.assertEqual(receipt["layer2_verification"]["status"], "verified")
        self.assertIn("0 errors", receipt["layer1_verification"]["verification_output"])
        self.assertIn("0 errors", receipt["layer2_verification"]["verification_output"])

        for fname in ("manifest.json", "policy.json", "GateContract.dfy", "gate.py"):
            self.assertTrue((gen_dir / fname).is_file(), f"Missing generated file: {fname}")


if __name__ == "__main__":
    unittest.main()
