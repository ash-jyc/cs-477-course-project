# Current experiments

This directory holds the current browser-agent study and its supporting datasets.
Older browser/MCP pilots have been moved to [`archive/browser_contracts/`](../archive/browser_contracts/README.md)
with their code and evidence preserved.

| Path | Purpose | Status |
| --- | --- | --- |
| [`browser_injection/`](browser_injection/README.md) | Paired browser-only and WebVerb-enabled runs on the same cross-site task, including benign and injected web content | Current study; live paired cohort not yet launched |
| [`datasets/`](datasets/README.md) | Source-backed tasks and contract candidates | Supporting dataset, not execution results |

Shared live-agent action control is in [`src/task_runner.py`](../src/task_runner.py).
WebVerb contract generation is in [`src/contract_generation.py`](../src/contract_generation.py);
the generated action-specification corpus is in [`contracts/`](../contracts/README.md).

## Running the current study

Use the repository's shared `.venv/` and follow the exact setup and run commands
in [`browser_injection/INJECTION.md`](browser_injection/INJECTION.md). Commands
run from this directory. A `pair` run writes both interface arms and their
generated evidence under one fresh, ignored `browser_injection/results/<pair-id>/`
directory. Do not interpret the older archived calibrations as results for this
study.
