# Overleaf per-call broker pilot (retired 2026-11-30)

The first Overleaf design ran a Python worker inside MXC Seatbelt and mediated every Playwright call
through a host broker checked by a generated Dafny gate. Because the model could not drive a browser
directly, each arm needed a custom tool layer and decision loop (`experiment/agent.py`,
`experiment/*-agent/worker.py`). That wrapper is what the current design removes: the browser itself is
now contained and Codex attaches to it.

- `experiment/`: runner, broker, workers, smoke calibration and the agent driver, as last run.
- `results/`, `results-overleaf/`: run receipts (gitignored), including `overleaf-webverb-02` (passed)
  and `overleaf-browser-02` (failed: the per-call gate denied the model's own `evaluate`/click choices).
- `generated/`: contract bundles that were written to the old top-level `generated/`.
- `tests/`: tests that exercised this pipeline.

Imports still point at the old `experiments.overleaf.*` package, so this code does not run in place.
The contract generator it used moved to [`src/contracts.py`](../old_layer2_gate/contracts.py), now archived in `archive/old_layer2_gate/`.
