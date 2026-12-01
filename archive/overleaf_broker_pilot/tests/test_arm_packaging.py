from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from experiments.overleaf.run import stage_worker


class ArmPackagingTests(unittest.TestCase):
    def test_isolated_workers_load_without_the_other_arm(self):
        root = Path(__file__).resolve().parents[1] / "experiments" / "overleaf"
        for mode, entry in (("verb", "webverb-agent/worker.py"), ("agent", "browser-agent/worker.py"), ("smoke", "smoke.py")):
            with self.subTest(mode=mode), TemporaryDirectory() as directory:
                stage = Path(directory)
                worker = stage / "worker.pyz"
                stage_worker(worker, mode)
                with ZipFile(worker) as archive:
                    self.assertEqual(archive.read("__main__.py"), (root / entry).read_bytes())
                    expected = {"__main__.py"} if mode == "smoke" else {"__main__.py", "worker_common.py"}
                    self.assertEqual(set(archive.namelist()), expected)
                config = stage / "empty.json"
                config.write_text("{}", encoding="utf-8")
                result = subprocess.run([sys.executable, "-I", str(worker), str(config)], cwd=stage,
                                        capture_output=True, text=True, timeout=10)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("KeyError: 'output'", result.stderr)
