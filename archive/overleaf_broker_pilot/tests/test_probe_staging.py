from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from uuid import UUID

from experiments.overleaf.run import stage_probe


class ProbeStagingTests(unittest.TestCase):
    def test_repeated_runs_get_distinct_names_and_identical_payloads(self):
        with TemporaryDirectory() as directory:
            stage = Path(directory)
            modes = ("verb", "agent", "agent")
            probes = [stage_probe(stage, mode) for mode in modes]
            self.assertEqual(len(set(probes)), len(modes))
            self.assertEqual(len({probe.read_bytes() for probe in probes}), 1)
            for mode, probe in zip(modes, probes):
                self.assertEqual(probe.suffix, ".tex")
                self.assertEqual(UUID(probe.stem.removeprefix(f"mxc_probe_{mode}_")).version, 4)
