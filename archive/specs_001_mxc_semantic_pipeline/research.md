# Research & Architecture Decisions: Unified MXC & Semantic Contract Generation Pipeline

## Decision 1: Unified Dafny Layer 2 Model (`TaskSemantics.dfy`)
- **Decision**: Model Layer 2 task semantics in a single Dafny module `TaskSemantics.dfy` that defines `SemanticContract`, `SemanticAction`, `TraceEvent`, `PostState`, `AuthDecision`, and `TraceVerdict`, and exports executable methods `AuthorizeAction` (pre-effect gate) and `EvaluateTrace` (post-run evaluator) alongside formal lemmas `PreEffectSafety`, `TraceEventsAuthorized`, and `TraceSafetyAndGoal`.
- **Rationale**: Previously, pre-effect checks (`authorization.py`, `overleaf_gate.py`) and post-run trace checks (`contract.py`, `validate_overleaf_report`) were separate handwritten Python modules. Unifying them in Dafny and compiling via `dafny translate py` ensures mathematically that the pre-effect gate and post-run evaluator enforce identical task authority.
- **Alternatives considered**: Keeping handwritten Python checks (rejected because Layer 2 is the core task-semantics verification layer) or writing separate Dafny files per verb (rejected because task-level authority governs both WebVerb and Browser Agent modes across multiple actions).

## Decision 2: Task-to-Artifact Generator (`task_spec.py` + `generator.py`)
- **Decision**: Represent every task declaratively as a `TaskSpec` (`task_spec.py`) containing `ResourceBounds` (Layer 1) and `SemanticRules` (Layer 2). `generator.py` compiles a `TaskSpec` into:
  1. `policy.json` + `ResourceContract`, immediately verified by compiled `MxcPolicy.dfy` (`policy_verify.py`).
  2. `SemanticContract` bound to compiled `TaskSemantics.dfy` (`semantics_runtime.py`), returning a `GeneratedTaskArtifacts` bundle.
- **Rationale**: Eliminates duplicate hand-coded `request_for` and `resource_contract_for` functions per script and guarantees every task run uses generated, Dafny-verified Layer 1 and Layer 2 artifacts.
- **Alternatives considered**: Unverified LLM synthesis at runtime (rejected for non-determinism and lack of offline reproducibility).

## Decision 3: Separation of Platform Smoke Calibration from Dual-Mode (`verb` / `agent`) Execution
- **Decision**: Provide `smoke_worker.py` for one-time OS container calibration (`--mode smoke`), while task runs execute either `--mode verb` (contributed WebVerb) or `--mode agent` (Browser Agent) without running the 11 OS kernel probes by default (retaining an optional `--include-os-probes` flag for calibration regression).
- **Rationale**: Separates testing the TCB (MXC Seatbelt kernel enforcement) from evaluating task execution and semantic conformance across WebVerb and Browser Agent modes.
- **Alternatives considered**: Running 11 OS probes inside every task run (rejected because it conflates container calibration with task execution).
