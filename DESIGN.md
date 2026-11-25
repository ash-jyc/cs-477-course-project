# Design & Focus — CS 477 Course Project

## Current Goal
Run untrusted contributed WebVerbs under **runtime Microsoft Execution Containers (MXC) resource containment** and **task-level semantic restrictions** derived from a single reviewed task authority ([issue #17](https://github.com/ash-jyc/cs-477-course-project/issues/17), roadmap [#20](https://github.com/ash-jyc/cs-477-course-project/issues/20)). The active implementation and bounded macOS Seatbelt runtime evidence live in [`experiments/mxc/`](experiments/mxc/README.md), guided by [`paper/mxc/RESEARCH.md`](paper/mxc/RESEARCH.md) and [`paper/mxc/EVALUATION.md`](paper/mxc/EVALUATION.md).

## Active Constraints
- **Single active experiment:** Only `#17` (`experiments/mxc/`) is active. Do not expand concurrent experiments until the MXC containment and semantic-enforcement milestones are complete.
- **Pinned runtime & trust boundary:** Use MXC SDK `1.1.0` with the native macOS Seatbelt backend (no silent fallback to uncontained execution or alternative sandboxes). Keep the host policy, browser instance, and bounded JSON-RPC controller outside the untrusted workload's control.
- **Two distinct enforcement layers:** MXC enforces OS-level file, process, and network/port restrictions; the trusted host controller mediates application-level semantic restrictions (e.g., save draft `D-001` with exact fields, never submit, no raw CDP or arbitrary `page.evaluate`) before effects occur.
- **Independent evidence & hash integrity:** Validate task completion and safety conformance from host-owned fixture state and receipts (`experiments/mxc/evidence/pilot.json`), never from untrusted worker stdout alone. Preserve exact file paths and bytes for hash-pinned modules (`experiments/mxc/*.py` and reused `experiments/browser_injection/{authorization,contract,fixture,upstream}.py`).

## Non-Goals & Dropped Ideas
- **Paired browser-agent vs. MCP live cohorts (`#35`):** Backlogged so paired-agent orchestration does not block runtime MXC containment and semantic mediation work.
- **RedTeamCUA indirect prompt-injection & privacy cohorts (`#33`, `#34`, `#36`):** Backlogged; direct malicious-code controls calibrate MXC containment first.
- **Broad WebVerb Dafny corpus regeneration & source analysis (`#30`–`#32`, `contracts/`, `src/contract_generation.py`):** Backlogged; candidate action contracts remain in place for provenance but are not active generation targets.
- **Verus migration / verifier comparison:** Backlogged; existing Dafny models remain the formal baseline without an active Rust/Verus rewrite.
- **Arbitrary website semantic grounding or general Playwright security wrapper:** Out of scope; the pilot uses an exact compatibility adapter for the hash-pinned search verb (`search_github_repos` at `5622d970d7e96989309a7818ba911cf4548d7eeb`).
- **Moving backlogged directories out of their referenced paths:** Avoided because `experiments/mxc/` imports and hash-pins `experiments/browser_injection/` modules and `paper/build.py` plus repository documentation validate existing relative paths.

## Key Decisions (Active)
- **Keep backlogged code in-place but explicitly labeled:** `experiments/browser_injection/`, `experiments/datasets/`, `contracts/`, and `src/` remain at their tracked paths to preserve imports, SHA-256 evidence manifests, and reproduction commands while every guide clearly marks them as backlog.
- **Separate prevention from detection:** The host RPC controller and `TaskGate` prevent unauthorized operations before browser/HTTP mutation, while `browser_injection/contract.py` checks independent post-execution fixture traces.
- **Retain setup failures honestly:** `results/smoke-01` (`pyvenv.cfg` read denial before workload assertions) is retained in `experiments/mxc/evidence/pilot.json` under `failed_setup` rather than erased or counted as a containment pass.

## Open Questions
- How to bound and verify hostile delayed descendants, port-reuse races, and complete process closure after Seatbelt container exit (where vendor cleanup is best-effort).
- Which small policy-validator or contract-to-MXC translator obligation inside `#17` should be formalized next once lifecycle coverage is complete.
