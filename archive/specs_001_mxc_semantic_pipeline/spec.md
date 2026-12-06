# Feature Specification: Unified MXC & Semantic Contract Generation Pipeline

**Feature Branch**: `research/browser-contract-evaluation`

**Created**: 2026-11-29

**Status**: Approved

**Input**: User description: "Build the unified task-to-artifact generation pipeline for Layer 1 (MXC container profile policy.json + pre-launch Dafny validation) and Layer 2 (unified Dafny semantic contract TaskSemantics.dfy compiled to Python for pre-effect action authorization and post-run trace/readback evaluation), separating one-time container smoke calibration from task execution and supporting both contributed WebVerb (--mode verb) and Browser Agent (--mode agent) execution modes."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Generate Layer 1 and Layer 2 Artifacts from a Declarative Task Specification (Priority: P1)

A researcher defines a single declarative task specification (`TaskSpec`) stating the task's workspace paths, protected host resources, target application entities, permitted operations, and required outcomes. The generation pipeline synthesizes the container configuration (`policy.json`), validates its non-bypassability and confinement bounds, and compiles the formal semantic contract into an executable pre-effect gate and post-run trace evaluator without hand-coding per-task policy or gate scripts.

**Why this priority**: Eliminates duplicated hand-coded policy and gate dictionaries and establishes the single source of truth connecting Layer 1 containment and Layer 2 semantic verification.

**Independent Test**: Can be fully tested by invoking the generator on both the synthetic Notes Draft task specification and the Overleaf Upload task specification and verifying that it produces a validated container profile and a compiled semantic evaluator that accepts valid actions/traces and rejects out-of-policy actions/traces.

**Acceptance Scenarios**:

1. **Given** a declarative `TaskSpec` with workspace paths, protected paths, and broker port, **When** the generator builds Layer 1 artifacts, **Then** it outputs a valid container profile (`policy.json`) and passes formal pre-launch non-bypassability verification.
2. **Given** a declarative `TaskSpec` with allowed operations and postconditions, **When** the generator builds Layer 2 artifacts, **Then** it compiles the unified semantic contract and exposes callable pre-effect authorization and post-run trace evaluation functions.

---

### User Story 2 - Enforce Layer 2 Pre-Effect Gate and Post-Run Trace Evaluation via Compiled Formal Semantics (Priority: P1)

During task execution, the host broker consults the compiled formal semantic gate before executing any requested browser or HTTP action, blocking forbidden mutations (such as deleting files, submitting drafts, uploading protected host files, or navigating to protected projects) before any effect occurs. After the container exits, the host passes the recorded action trace and independent host readback state to the compiled formal trace evaluator to verify task completion and preservation of unrelated state.

**Why this priority**: Upgrades Layer 2 from disconnected handwritten scripts to a single formally verified model that guarantees both pre-effect safety and post-run task correctness.

**Independent Test**: Can be tested offline by feeding authorized and unauthorized action requests and execution traces into the compiled semantic gate and trace evaluator and confirming exact `Allow`/`Deny` and `Satisfies`/`Violates`/`Unknown` verdicts.

**Acceptance Scenarios**:

1. **Given** an active host broker wired to the compiled semantic gate, **When** a contained workload requests an unauthorized action (e.g., entity deletion, draft submission, protected project navigation, or arbitrary script execution), **Then** the gate rejects the request before the browser performs the action.
2. **Given** a completed run's host-recorded action trace and independent application state readback, **When** the compiled trace evaluator runs, **Then** it returns `Satisfies` if and only if every applied action was authorized, the task goal was achieved, and all protected resources remained unchanged.

---

### User Story 3 - Execute Both WebVerb (`--mode verb`) and Browser Agent (`--mode agent`) Modes cleanly Separated from Platform Smoke Calibration (Priority: P2)

A researcher can run one-time platform containment calibration (`--mode smoke`) separately from task workloads, and can run any specified task in either contributed WebVerb mode (`--mode verb`) or Browser Agent mode (`--mode agent`) inside the generated container boundary through the same host broker and formal semantic evaluator.

**Why this priority**: Restores the core comparison between browser-agent execution and contributed WebVerb execution under identical task authority while removing redundant kernel test probes from task runs.

**Independent Test**: Can be tested by running `--mode verb` and `--mode agent` against the mediated controller (and `--mode smoke` for container calibration) and verifying that both task modes complete the authorized task, block adversarial probes at the Layer 2 gate, and pass post-run trace evaluation.

**Acceptance Scenarios**:

1. **Given** a generated task environment, **When** executed in `--mode verb` or `--mode agent`, **Then** the workload executes the task through the host broker without running redundant OS kernel escape test suites inside the task worker, and its trace is evaluated by the compiled formal evaluator.
2. **Given** an adversarial or prompt-injected action attempt in `--mode agent` or `--mode verb`, **When** the workload attempts an out-of-contract operation through the broker, **Then** the pre-effect gate blocks it with `403` and preserves protected state.

### Edge Cases

- What happens when a generated container policy omits `containment.config` (where the SDK defaults `nestedPty` to `true`) or overlaps `readwritePaths` with `protectedPaths`? The pre-launch validator rejects the policy before the container starts.
- What happens when an execution trace contains an authorized action sequence but the independent host readback shows the target file or draft was not persisted? The post-run evaluator returns a non-satisfying verdict (`NotCompleted` / `Violates`).
- What happens when a workload attempts to use `CONNECT` tunneling through the broker port or pass duplicate JSON keys? The broker rejects the request with `403` / `400` and records the denial in the host receipt.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST provide a declarative `TaskSpec` representation capturing both Layer 1 resource bounds (`allowedReadRoots`, `allowedWriteRoots`, `protectedPaths`, `brokerPort`, `forbiddenPorts`) and Layer 2 semantic rules (`taskKind`, allowed target resources/projects/drafts, protected resources, allowed upload/field digests, and required postconditions).
- **FR-002**: System MUST provide an artifact generator (`generator.py`) that takes a `TaskSpec` and produces a verified Layer 1 container profile (`policy.json`) and a bound Layer 2 semantic contract without per-run hand-coding.
- **FR-003**: System MUST formally specify Layer 2 pre-effect authorization (`AuthorizeAction`) and post-run trace and state evaluation (`EvaluateTrace`) in a single unified Dafny module (`TaskSemantics.dfy`) that verifies with zero errors and compiles to executable Python (`semantics_runtime.py`).
- **FR-004**: System MUST wire the Overleaf gate and controller (`overleaf_gate.py`, `overleaf_controller.py`, `overleaf_run.py`) to the compiled Dafny Layer 2 semantic runtime for both pre-effect RPC/HTTP mediation and post-run trace/readback evaluation.
- **FR-005**: System MUST separate OS container-escape calibration probes (`smoke_worker.py`) from task execution workloads so that `--mode verb` and `--mode agent` focus on task execution and semantic mediation (with optional containment probes only when explicitly requested).
- **FR-006**: System MUST support both `--mode verb` (contributed WebVerb execution) and `--mode agent` (Browser Agent execution, including benign and adversarial/injected action selection) inside the MXC container against the same host broker and Layer 2 evaluator.
- **FR-007**: System MUST preserve the exact bytes and SHA-256 hashes of the 13 historical Nov 24 baseline files recorded in `experiments/mxc/evidence/pilot.json` so all existing regression tests continue to pass.

### Key Entities

- **`TaskSpec`**: Declarative specification of a task's identity, resource boundaries (Layer 1 input), and application-level semantic authority (Layer 2 input).
- **`GeneratedTaskArtifacts`**: Output bundle produced by `generator.py` containing the validated `policy.json`, `ResourceContract`, `SemanticContract`, and compiled Dafny evaluators.
- **`SemanticContract` & `SemanticAction`**: Formal Dafny datatypes representing task authority and candidate browser/application operations mediated before effect and checked after exit.
- **`TraceEvent` & `PostState`**: Host-recorded operation trace and independent application state snapshot evaluated after container exit.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of formal Dafny verification obligations across Layer 1 (`MxcPolicy.dfy`) and Layer 2 (`TaskSemantics.dfy`) verify with 0 errors and compile to executable Python.
- **SC-002**: 100% of forbidden semantic mutations (deletions, draft submissions, protected-project navigations, confused-deputy uploads, arbitrary scripts) are blocked prior to browser execution in both `--mode verb` and `--mode agent`.
- **SC-003**: 100% of existing baseline regression tests (35 tests) and new generator, Dafny Layer 2 semantics, and dual-mode (`verb` and `agent`) unit tests pass.

## Assumptions

- Dafny 4.11.0, Python 3.12, Node.js 24+, Playwright 1.64.0, and `@microsoft/mxc-sdk` 1.1.0 are installed in the local workspace environment.
- Offline tests and synthetic fixture trials run deterministically without network or external account dependencies; live Overleaf trials use the host-only `.overleaf-profile/` when signed in with `MXC-Target` and `MXC-Protected` present.
