# Design & Focus — CS 477 Course Project

## Current Goal
Run untrusted contributed WebVerbs under **runtime Microsoft Execution Containers (MXC) resource containment** and **task-level semantic restrictions** derived from a single reviewed task authority ([issue #17](https://github.com/ash-jyc/cs-477-course-project/issues/17), roadmap [#20](https://github.com/ash-jyc/cs-477-course-project/issues/20)). The active implementation and bounded macOS Seatbelt runtime evidence live in [`experiments/mxc/`](experiments/mxc/README.md), guided by [`paper/mxc/RESEARCH.md`](paper/mxc/RESEARCH.md) and [`paper/mxc/EVALUATION.md`](paper/mxc/EVALUATION.md).

## Active Constraints
- **Single active experiment:** Only `#17` (`experiments/mxc/`) is active. Do not expand concurrent experiments until the MXC containment and semantic-enforcement milestones are complete.
- **Pinned runtime & trust boundary:** Use MXC SDK `1.1.0` with the native macOS Seatbelt backend (no silent fallback to uncontained execution or alternative sandboxes). Keep the host policy, browser instance, and bounded JSON-RPC controller outside the untrusted workload's control.
- **Two distinct enforcement & verification layers:**
  1. **Layer 1 — MXC Resource Containment (OS/Network):** MXC enforces OS-level file, process, and network/port restrictions.
     - *Formal verification target (Dafny):* **Contract-to-MXC Policy Translator / Validator** (`TaskContract → policy.json`), proving that generated/accepted MXC policies grant only contract-permitted paths, deny `protected/` and `policy.json`, disable ambient environment inheritance, and allow no network destination other than the host `BrokerPort` (**non-bypassability of Layer 2**). We do *not* claim to formally prove the MXC binary or OS kernel itself.
     - *Empirical runtime check:* Direct malicious OS/file/symlink/socket/child-process probes inside real MXC Seatbelt ([experiments/mxc/worker.py](experiments/mxc/worker.py)).
  2. **Layer 2 — Task-Level Semantic Contract (Application/Browser):** Upgrades earlier post-hoc browser trace checking into pre-effect mediation (`authorize_call` in [experiments/mxc/controller.py](experiments/mxc/controller.py) + `TaskGate` in [experiments/mxc/authorization.py](experiments/mxc/authorization.py)) plus post-run trace evaluation ([experiments/mxc/contract.py](experiments/mxc/contract.py)).
     - *Formal verification target (Dafny):* **Semantic Gate & Trace Evaluator**, proving that permitted RPC/HTTP actions and accepted traces only read `R-001` and write exact fields to `D-001`, never submit, and preserve `D-OTHER`.
     - *Empirical runtime check:* Live execution of the hash-pinned contributed WebVerb (`search_github_repos`) and adversarial RPC/HTTP probes against the synthetic fixture servers.
- **Independent evidence & hash integrity:** Validate task completion and safety conformance from host-owned fixture state and receipts (`experiments/mxc/evidence/pilot.json`), never from untrusted worker stdout alone. Preserve exact file paths and bytes for all self-contained modules (`experiments/mxc/*.py` and `experiments/mxc/MxcPolicy.dfy`).

## Non-Goals & Dropped Ideas
- **Paired browser-agent vs. MCP live cohorts (`#35`):** Backlogged under `archive/browser_injection/` so paired-agent orchestration does not block runtime MXC containment and semantic mediation work.
- **RedTeamCUA indirect prompt-injection & privacy cohorts (`#33`, `#34`, `#36`):** Backlogged under `archive/browser_injection/`; direct malicious-code controls calibrate MXC containment first.
- **Broad WebVerb Dafny corpus regeneration & source analysis (`#30`–`#32`, `archive/generated_contracts/`, `archive/legacy_src/contract_generation.py`):** Backlogged; candidate action contracts and the generator remain archived for provenance (`archive/generated_contracts/`) and are not active generation targets.
- **Verus migration / verifier comparison:** Backlogged; existing Dafny models remain the formal baseline without an active Rust/Verus rewrite.
- **Arbitrary website semantic grounding or general Playwright security wrapper:** Out of scope; the pilot uses an exact compatibility adapter for the hash-pinned search verb (`search_github_repos` at `5622d970d7e96989309a7818ba911cf4548d7eeb`).
- **Keeping cross-package imports from backlogged folders:** Eliminated by copying the four reused fixture/gate/contract modules into self-contained `experiments/mxc/` and archiving `generated_contracts/`, `prompt.md`, `browser_injection/`, and `datasets/` under `archive/`.

## Key Decisions (Active)
- **Self-contained `experiments/mxc/` and clean `archive/`:** `experiments/` holds only active `mxc/`; all backlogged studies (`browser_injection/`, `datasets/`, `generated_contracts/` + `prompt.md`) live in `archive/` with their SHA-256 manifests and relative links updated.
- **Separate prevention from detection:** The host RPC controller and `TaskGate` prevent unauthorized operations before browser/HTTP mutation, while `browser_injection/contract.py` checks independent post-execution fixture traces.
- **Retain setup failures honestly:** `results/smoke-01` (`pyvenv.cfg` read denial before workload assertions) is retained in `experiments/mxc/evidence/pilot.json` under `failed_setup` rather than erased or counted as a containment pass.

## Open Questions
- How to bound and verify hostile delayed descendants, port-reuse races, and complete process closure after Seatbelt container exit (where vendor cleanup is best-effort).
- Which small policy-validator or contract-to-MXC translator obligation inside `#17` should be formalized next once lifecycle coverage is complete.
