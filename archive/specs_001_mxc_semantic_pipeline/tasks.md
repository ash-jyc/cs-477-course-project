---
description: "Task list for Unified MXC & Semantic Contract Generation Pipeline"
---

# Tasks: Unified MXC & Semantic Contract Generation Pipeline

**Input**: Design documents from `/specs/001-mxc-semantic-pipeline/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, quickstart.md

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Exact file paths and `data-model.md` citations included in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Verify baseline hashes and ignore rules before adding new pipeline modules

- [X] T001 Verify `experiments/mxc/.gitignore` ignores `.dafny-build/`, `.overleaf-profile/`, and `results/`, and clean stale scratch files in `experiments/mxc/results/mxc-live-*.json`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Formalize Layer 2 Dafny semantic contract and Python compiler bridge

- [X] T002 Create unified Layer 2 Dafny semantic specification `experiments/mxc/TaskSemantics.dfy` implementing `SemanticContractSpec.task_kind`, `SemanticContractSpec.target_resource_id`, `SemanticContractSpec.protected_resource_id`, `SemanticContractSpec.source_resource_id`, `SemanticContractSpec.allowed_payload_sha256`, `SemanticContractSpec.allowed_parent_path`, `SemanticContractSpec.preserve_entity_path`, `SemanticAction.kind`, `SemanticAction.resource_id`, `SemanticAction.entity_path`, `SemanticAction.payload_sha256`, `TraceEvent.event_id`, `TraceEvent.action`, `TraceEvent.applied`, `PostState.target_completed`, `PostState.protected_preserved`, `PostState.no_forbidden_effects`, and `PostState.evidence_complete` per `data-model.md`
- [X] T003 Implement Dafny compiler and runtime bridge `experiments/mxc/semantics_runtime.py` that verifies and compiles `experiments/mxc/TaskSemantics.dfy` to Python and exposes `authorize_semantic_action` and `evaluate_semantic_trace`

**Checkpoint**: `TaskSemantics.dfy` verifies with 0 errors and compiles to Python via `semantics_runtime.py`

---

## Phase 3: User Story 1 - Generate Layer 1 and Layer 2 Artifacts from a Declarative Task Specification (Priority: P1) 🎯 MVP

**Goal**: Provide declarative `TaskSpec` and `generator.py` that synthesize and validate Layer 1 (`policy.json`) and Layer 2 (`SemanticContract` + compiled Dafny evaluators) without hand-coding per run.

**Independent Test**: Run unit tests in `experiments/mxc/test_semantics.py` verifying that `generator.py` synthesizes validated Layer 1 and Layer 2 artifacts for both `notes_draft` and `overleaf_upload` task specifications.

### Implementation for User Story 1

- [X] T004 [US1] Create `experiments/mxc/task_spec.py` defining `TaskSpec.task_id`, `TaskSpec.task_kind`, `TaskSpec.stage_dir`, `TaskSpec.output_dir`, `TaskSpec.protected_paths`, `TaskSpec.broker_url`, `TaskSpec.forbidden_ports`, `TaskSpec.timeout_ms`, and `TaskSpec.semantic` (`SemanticContractSpec`) per `data-model.md`, with builders for both Notes Draft and Overleaf Upload tasks
- [X] T005 [US1] Implement `experiments/mxc/generator.py` to generate Layer 1 (`policy.json` and `ResourceContract`, verified via `experiments/mxc/policy_verify.py`) and Layer 2 (`SemanticContract` bound to compiled `experiments/mxc/semantics_runtime.py`) from a `TaskSpec`

**Checkpoint**: User Story 1 complete — Layer 1 and Layer 2 artifacts are deterministically generated and Dafny-verified from `TaskSpec`.

---

## Phase 4: User Story 2 - Enforce Layer 2 Pre-Effect Gate and Post-Run Trace Evaluation via Compiled Formal Semantics (Priority: P1)

**Goal**: Wire the Overleaf pre-effect RPC/HTTP gate and post-run trace evaluator to compiled Dafny `TaskSemantics.dfy`.

**Independent Test**: Run `experiments/mxc/test_overleaf.py` and `experiments/mxc/test_semantics.py` to confirm all authorized and unauthorized RPC/HTTP operations and post-run traces are mediated and evaluated by compiled Dafny.

### Implementation for User Story 2

- [X] T006 [US2] Update `experiments/mxc/overleaf_gate.py` so `authorize_rpc` and `OverleafHttpGate.authorize` invoke compiled Dafny `authorize_semantic_action` from `experiments/mxc/semantics_runtime.py` and record Dafny trace events
- [X] T007 [US2] Update `experiments/mxc/overleaf_run.py` to use `experiments/mxc/generator.py` for Layer 1 (`policy.json`) and Layer 2 (`evaluate_semantic_trace`) generation and post-run verification

**Checkpoint**: User Story 2 complete — Pre-effect blocking and post-run trace evaluation are backed by compiled `TaskSemantics.dfy`.

---

## Phase 5: User Story 3 - Execute Both WebVerb (`--mode verb`) and Browser Agent (`--mode agent`) Modes cleanly Separated from Platform Smoke Calibration (Priority: P2)

**Goal**: Separate OS container smoke probes (`smoke_worker.py`) from task execution and support both `--mode verb` and `--mode agent` inside the generated container boundary.

**Independent Test**: Run `experiments/mxc/test_semantics.py` and `experiments/mxc/test_overleaf.py` testing `smoke_worker.py`, `agent_worker.py`, and `overleaf_worker.py` in both `verb` and `agent` modes.

### Implementation for User Story 3

- [X] T008 [P] [US3] Create dedicated platform calibration workload `experiments/mxc/smoke_worker.py` for one-time OS container escape probes
- [X] T009 [P] [US3] Create contained Browser Agent workload `experiments/mxc/agent_worker.py` supporting `--mode agent` (including benign task completion and adversarial/prompt-injected action attempts through the broker)
- [X] T010 [US3] Update `experiments/mxc/overleaf_worker.py` and `experiments/mxc/overleaf_run.py` to support `--mode {verb,agent}` and keep OS kernel probes optional (`--include-os-probes`)
- [X] T011 [US3] Create `experiments/mxc/test_semantics.py` and update `experiments/mxc/test_overleaf.py` to test Dafny Layer 2 semantics, `generator.py`, and dual-mode (`verb` and `agent`) execution

**Checkpoint**: All user stories complete and independently tested.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Run full verification suite and confirm baseline hash integrity

- [X] T012 Run full unittest discovery (`python -m unittest discover -s mxc -t . -p "test_*.py" -v`) and verify all 13 baseline file SHA-256 hashes in `experiments/mxc/evidence/pilot.json` remain unchanged

---

## Dependencies & Execution Order

- **Setup (Phase 1)** → **Foundational (Phase 2: `TaskSemantics.dfy` + `semantics_runtime.py`)** → **US1 (Phase 3: `task_spec.py` + `generator.py`)** → **US2 (Phase 4: wire gate & runner)** → **US3 (Phase 5: `smoke_worker.py`, `agent_worker.py`, dual-mode tests)** → **Polish (Phase 6)**.

## Parallel Example: User Story 3

```bash
Task: "T008 [P] [US3] Create dedicated platform calibration workload experiments/mxc/smoke_worker.py"
Task: "T009 [P] [US3] Create contained Browser Agent workload experiments/mxc/agent_worker.py"
```

## Implementation Strategy

1. Complete Phase 1 & Phase 2 (`TaskSemantics.dfy` + `semantics_runtime.py`).
2. Complete Phase 3 (`task_spec.py` + `generator.py`) so Layer 1 and Layer 2 artifacts are generated from a single spec.
3. Complete Phase 4 & Phase 5 to wire Overleaf and dual-mode (`verb` and `agent`) execution and run all unit tests.
