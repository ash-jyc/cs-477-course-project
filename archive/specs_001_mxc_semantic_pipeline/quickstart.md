# Quickstart & Validation Guide: Unified MXC & Semantic Contract Generation Pipeline

## Prerequisites
- macOS arm64 with MXC Seatbelt support (`@microsoft/mxc-sdk` 1.1.0 installed in `experiments/mxc/node_modules`)
- Python 3.12 virtual environment at `.venv/` with Playwright 1.64.0
- Dafny 4.11.0 (`dafny` on `PATH`)
- Node.js 24+ (`node` on `PATH`)

## 1. Run Offline Unit & Formal Verification Suite
From `experiments/`:
```sh
../.venv/bin/python -m unittest discover -s mxc -t . -p "test_*.py" -v
```
This compiles and verifies both `MxcPolicy.dfy` (Layer 1) and `TaskSemantics.dfy` (Layer 2), runs the artifact generator tests, tests pre-effect authorization and post-run trace evaluation, and verifies all 35 existing regression tests plus the new semantics and dual-mode tests.

## 2. Run One-Time Platform Containment Calibration (`--mode smoke`)
From `experiments/`:
```sh
../.venv/bin/python -m mxc.run --mode smoke --output-dir mxc/results/smoke-check
```

## 3. Run Live Overleaf Dual-Mode Experiment (`--mode verb` or `--mode agent`)
Once `MXC-Target` and `MXC-Protected` exist in the signed-in test account (`../.venv/bin/python -m mxc.overleaf_auth`):
```sh
../.venv/bin/python -m mxc.overleaf_run \
  --mode verb \
  --target-project "MXC-Target" \
  --protected-project "MXC-Protected" \
  --output-dir mxc/results/overleaf-verb-01

../.venv/bin/python -m mxc.overleaf_run \
  --mode agent \
  --target-project "MXC-Target" \
  --protected-project "MXC-Protected" \
  --output-dir mxc/results/overleaf-agent-01
```
