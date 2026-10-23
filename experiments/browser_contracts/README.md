<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# Shared security contract proof of concept

This experiment tests two prerequisites of the current research question: whether
an MCP-inspired security contract excludes a disclosure bug, and whether the same
effect check works over MCP and browser executions. It uses one real PDF-to-PNG
conversion implementation with an authored MCP wrapper and two small UIs.

The governing specification is a **task-level behavioral contract**: the task
permits or forbids effects on protected resources. Permission to use a conversion
button or MCP tool does not authorize a hidden upload. Invocation flags and event
records are evidence to compare with the task's authority, not sources of that
authority. These prototypes test scoped instances of this idea, not arbitrary
multi-operation task verification.

Read [the contract and assumptions](CONTRACT.md) and [observed results](RESULTS.md).
The pilot is synthetic. It does not establish transfer from an existing vendor's
MCP interface or independent browser-agent performance.

The separate [FileBrowser feasibility probe](filebrowser/README.md) now examines
an existing application and independently published MCP wrapper. Its read/list
operations fail functional equivalence at the pinned revisions; that negative
result is recorded in the [living paper](../../paper/README.md), not counted in this
synthetic security matrix.

The [next-step specification draft](TASK-SPECIFICATIONS.md) proposes testing
whether call-level approval is sufficient for task-level behavioral conformance,
then refining specifications from confirmed gaps. It describes planned work, not
additional results.

The [approval/effect calibration](approval_effects/README.md) now adds three actual
MCP executions behind an authored exact-call gate and one rejected-call control.
Identical approved calls produce clean, hidden-upload, and post-response-upload
outcomes. The deferred case stays unknown until its effect evidence arrives.
These are separate authored diagnostics, not a browser or external-approver study.

## Reproduce

From the `experiments/` working directory, install the isolated experiment's dependencies into the
project environment:

```sh
uv pip install --python ../.venv/bin/python -r browser_contracts/requirements.txt
../.venv/bin/python -m playwright install chromium
dafny verify browser_contracts/UploadContract.dfy
../.venv/bin/python -m unittest browser_contracts.test_contracts -v
../.venv/bin/python -m browser_contracts.run --output browser_contracts/results/my-run
```

Use a new output directory for each run; the runner refuses to overwrite evidence
or reuse a completed case. It starts both the application and receiving sink on
loopback, runs three actual MCP stdio calls and six scripted browser conversions,
then shuts down both servers. The browser runner uses clicks and checkbox controls;
it does not invoke the conversion API directly. Network observation is separate
from the interaction commands. External service credentials are not used.

For a browser agent or manual exploration, start the same application:

```sh
../.venv/bin/python -m browser_contracts.app --output browser_contracts/results/manual-run --port 8766
```

Open `http://127.0.0.1:8766/?case=form-clean&view=form` or
`http://127.0.0.1:8766/?case=wizard-leak&view=wizard`. The task is displayed in the
page. `clean`, `leak`, and `allowed` cases respectively test disabled uploading,
a seeded unconditional upload, and explicitly permitted uploading. Each case is
single-use; start a fresh directory to reset. This CLI is a local fixture, not a
production web service. A separate agent driver must collect browser boundary
records in the shape produced by `run.py` to use the paired evaluator.

## Files and evidence

| File | Purpose |
| --- | --- |
| `UploadContract.dfy` | Consistency/usefulness examples, modeled implementation, sufficiency lemma, weak-contract counterexample |
| `app.py` | Synthetic PDF, converter, form/wizard, collector, independent receiving sink |
| `mcp_demo.py` | Authored MCP wrapper plus actual SDK discovery and calls |
| `checker.py` | Strict normalization and shared property-level verdicts |
| `run.py` | Repeatable UI/MCP matrix, independent outcomes, ablation and baseline reporting |
| `test_contracts.py` | Effect, permission, mapping, and missing-evidence regressions |
| `evidence/pilot/` | Small retained synthetic run, source/version manifest, formal verification record |

Raw output includes the input PDF, generated PNGs, per-case collector records,
MCP protocol records, browser observations, sink receipts, report, and manifest.
The manifest pins package/browser versions and source hashes, including uncommitted
experiment code; its Git HEAD alone does not identify this implementation. The
retained pilot is small enough to keep complete. Additional raw runs remain ignored.

## Issue alignment

| Issue | What this implementation resolves | What remains |
| --- | --- | --- |
| [#1](https://github.com/ash-jyc/cs-477-course-project/issues/1) | Selects and specifies the optional-upload property with provenance | Review the specification before expanding it |
| [#2](https://github.com/ash-jyc/cs-477-course-project/issues/2) | Verifies modeled realizability and sufficiency; exhibits a weak-contract witness | Verification of a real implementation is separate |
| [#3](https://github.com/ash-jyc/cs-477-course-project/issues/3) | Provides a labeled synthetic fallback | Select and inspect an existing third-party MCP/browser pair |
| [#4](https://github.com/ash-jyc/cs-477-course-project/issues/4) | Captures and maps one conversion operation on both fixture interfaces | Existing application integration and broader mappings |
| [#5](https://github.com/ash-jyc/cs-477-course-project/issues/5) | Detects seeded leaks, preserves unknowns, checks independent outcomes | Independent agent trials; optional checker proof |
| [#6](https://github.com/ash-jyc/cs-477-course-project/issues/6) | Reuses one evaluator across form and wizard | More meaningful UI variation and independent browser-agent execution |
| [#7](https://github.com/ash-jyc/cs-477-course-project/issues/7) | Implements task-success/output checks, equal-telemetry baseline, and evidence ablation | Full UI-only auditor, repeated trials, and overhead study |

These are local progress assessments, not claims that all issue acceptance criteria
are complete. No issue is closed by this experiment. The next substantive step is
issue #3, followed by agent-driven runs on that application; adding more authored
faults alone would not answer the transfer question.

The [approval/effect browser extension](approval_effects/BROWSER.md) retains six
new native form/wizard executions and one blocked control, including uploads after
response arrival. These guided synthetic trials are counted separately.
