# Implementation Plan: Unified MXC & Semantic Contract Generation Pipeline

**Branch**: `research/browser-contract-evaluation` | **Date**: 2026-11-29 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-mxc-semantic-pipeline/spec.md`

## Summary

Build the unified Task-to-Artifact Generation Pipeline in `experiments/mxc/` so that a declarative `TaskSpec` synthesizes both:
1. **Layer 1 (`policy.json` + `ResourceContract`)**: MXC Seatbelt container profile verified pre-launch via compiled Dafny (`MxcPolicy.dfy` / `policy_verify.py`).
2. **Layer 2 (`TaskSemantics.dfy` → compiled Python `semantics_runtime.py`)**: A unified Dafny task-semantics contract compiled to Python that supplies both the pre-effect broker gate (`AuthorizeAction`) and the post-run trace & state evaluator (`EvaluateTrace`), with formal Dafny lemmas proving pre-effect safety and gate-evaluator consistency.

Separate one-time platform container calibration (`smoke_worker.py`) from task execution workloads and support both contributed WebVerb (`--mode verb`) and Browser Agent (`--mode agent`) execution inside the generated container boundary while keeping the 13 historical Nov 24 baseline files byte-identical.

## Technical Context

**Language/Version**: Python 3.12, Dafny 4.11.0, Node.js 24+

**Primary Dependencies**: `@microsoft/mxc-sdk` 1.1.0 (`mxc-exec-mac`), Playwright 1.64.0, Dafny 4.11.0 (`dafny translate py --include-runtime`)

**Storage**: Host-owned JSON receipts under git-ignored `experiments/mxc/results/` and cached compiled Dafny modules under `experiments/mxc/.dafny-build/`

**Testing**: `python -m unittest discover -s mxc -t . -p "test_*.py" -v` from `experiments/`

**Target Platform**: macOS arm64 (Seatbelt backend)

**Project Type**: Self-contained formal verification & container runtime experiment (`experiments/mxc/`)

**Performance Goals**: Dafny compilation cached by SHA-256 (`<0.5s` warm unit test suite); container workload timeout bounded to 15s–60s

**Constraints**: Preserve exact SHA-256 hashes of the 13 baseline files in `experiments/mxc/evidence/pilot.json`; deny `.overleaf-profile/` and CDP port `9222` in Layer 1; fail closed on unmodeled operations

**Scale/Scope**: Self-contained package under `experiments/mxc/` covering two task domains (Synthetic GitHub Search → Notes Draft `D-001` and Live Overleaf `MXC-Target` Upload & Readback) across `--mode verb`, `--mode agent`, and `--mode smoke`

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Single Task Specification & Two-Layer Generation**: PASS — `task_spec.py` defines `TaskSpec`; `generator.py` synthesizes Layer 1 and Layer 2 artifacts from `TaskSpec`.
- **II. Layer 1 Non-Bypassability & Container Calibration Separation**: PASS — `generator.py` validates Layer 1 via `policy_verify.py` (`MxcPolicy.dfy`), and OS kernel probes are separated into `smoke_worker.py` (with optional flag in task workers for backward compatibility).
- **III. Layer 2 Unified Formal Semantic Contract**: PASS — `TaskSemantics.dfy` formalizes both `AuthorizeAction` and `EvaluateTrace` with safety and consistency lemmas, compiled via `semantics_runtime.py`.
- **IV. Dual Execution Mode Parity (WebVerb & Browser Agent)**: PASS — Both `--mode verb` and `--mode agent` execute inside MXC against the same broker and Layer 2 Dafny contract.
- **V. Independent Host Evidence & Baseline Hash Integrity**: PASS — All 13 baseline files from `evidence/pilot.json` remain untouched; new functionality is added in modular files and wired into the Overleaf and unified runners.

## Project Structure

### Documentation (this feature)

```text
specs/001-mxc-semantic-pipeline/
├── plan.md              # Implementation plan
├── research.md          # Phase 0 design decisions
├── data-model.md        # Phase 1 entity and constraint definitions
├── quickstart.md        # Phase 1 verification & reproduction guide
└── tasks.md             # Phase 2 actionable task list
```

### Source Code (repository root)

```text
experiments/mxc/
├── MxcPolicy.dfy            # Layer 1 Dafny policy validator (pinned baseline hash preserved)
├── policy_verify.py         # Layer 1 Dafny compiler/bridge (pinned baseline hash preserved)
├── TaskSemantics.dfy        # [NEW] Layer 2 unified Dafny semantic gate & trace evaluator
├── semantics_runtime.py     # [NEW] Layer 2 Dafny-to-Python compiler & runtime bridge
├── task_spec.py             # [NEW] Declarative TaskSpec schema & task constructors
├── generator.py             # [NEW] Task-to-Artifact generator (Layer 1 policy.json + Layer 2 semantics)
├── smoke_worker.py          # [NEW] Dedicated one-time OS container calibration workload
├── agent_worker.py          # [NEW] Contained Browser Agent workload (--mode agent)
├── overleaf_gate.py         # Updated to delegate RPC/HTTP authorization to compiled TaskSemantics.dfy
├── overleaf_controller.py   # Host Overleaf browser & RPC controller recording trace events
├── overleaf_worker.py       # Updated Overleaf workload supporting --mode verb and --mode agent cleanly
├── overleaf_run.py          # Updated Overleaf runner using generator.py + compiled Dafny Layer 2
├── test_semantics.py        # [NEW] Unit tests for TaskSemantics.dfy, generator.py, and dual-mode execution
└── test_overleaf.py         # Updated tests covering generator, Dafny Layer 2 gate/evaluator, and modes
```

**Structure Decision**: Keep all 13 Nov 24 baseline files untouched so `evidence/pilot.json` hashes remain valid, add the new modular Layer 1/Layer 2 generation and Dafny semantics modules (`TaskSemantics.dfy`, `semantics_runtime.py`, `task_spec.py`, `generator.py`, `smoke_worker.py`, `agent_worker.py`, `test_semantics.py`), and update `overleaf_gate.py`, `overleaf_worker.py`, `overleaf_run.py`, and `test_overleaf.py` to use the generated artifacts and support both `--mode verb` and `--mode agent`.
