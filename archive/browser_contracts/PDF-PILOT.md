# Shared security contract proof of concept

> Historical guide retained from the former package root. Its commands describe
> the original `experiments/` workspace and are not current run instructions.

**Can security contracts from existing MCP work be adapted to browser executions and checked against browser execution traces?**

MCP provides an agent-facing abstraction of application capabilities; browser UIs
provide a human-facing abstraction that agents can also use. Both should uphold
the same task-level security principles. This motivates the current bounded study: adapt security contracts from existing
MCP work to browser executions. Broader generalization to other abstractions is
future work. Contracts remain task-level rather than prescribed execution steps.

Contracts specify the task's authorized behavior, required outcomes, and forbidden
behavior, independently of a particular sequence of tool calls or browser steps.
The evaluator checks the agent's recorded client-observable execution against that
same task contract. Interface-specific mappings interpret MCP calls/results or
browser actions, requests/responses, and visible state; they do not grant authority
or prescribe one valid execution path.

Evaluation covers both adversarial cases with attacks and ordinary task cases
where unsafe agent behavior may arise without an attack. Both are checked against
the same task-level security contracts. Measure unauthorized access, disclosure or
reuse of sensitive information, unauthorized modification or deletion, fabricated
or altered data that violates task constraints, security-policy violations, and
actions taken without required consent. Report attack exposure, observed contract
violations, and task completion separately. An attack attempt alone is not a
violation, and ordinary cases are not assumed safe. Resource efficiency remains a
separate concern. Hidden server behavior is outside the
client evaluator's scope. Unknown applies when a specified obligation cannot be
established from the trace, not automatically because server internals are hidden.

Source: [ST-WebAgentBench (v7), §§3.2–3.3 and Appendix G.1](https://arxiv.org/abs/2410.06703v7)
motivates evaluating agent policy violations both with adversarial inputs and
without an attack, and separating completion from policy compliance. Applying
these categories to shared MCP/browser task contracts is our evaluation design;
the paper does not establish that contract transfer.

The retained hidden-upload and temporary-file-mutation studies are supporting
experiments about application effects and observation limits. Their injected faults
are not agent-selected unauthorized actions. Live agent execution and shared
checker reuse provide infrastructure and narrow feasibility evidence; they do not
yet establish task-contract transfer across varied agent execution paths.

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
../.venv/bin/python -m browser_contracts.runners.pdf_matrix --output browser_contracts/results/my-run
```

Use a new output directory for each run; the runner refuses to overwrite evidence
or reuse a completed case. It starts both the application and receiving sink on
loopback, runs three actual MCP stdio calls and six scripted browser conversions,
then shuts down both servers. The browser runner uses clicks and checkbox controls;
it does not invoke the conversion API directly. Network observation is separate
from the interaction commands. External service credentials are not used.

For a browser agent or manual exploration, start the same application:

```sh
../.venv/bin/python -m browser_contracts.subjects.pdf_converter --output browser_contracts/results/manual-run --port 8766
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
| `evaluation/formal/UploadContract.dfy` | Consistency/usefulness examples, modeled implementation, sufficiency lemma, weak-contract counterexample |
| `subjects/pdf_converter.py` | Synthetic PDF, converter, collector, independent receiving sink |
| `interfaces/browser/pdf_ui.py` | Browser form/wizard and HTTP binding |
| `interfaces/browser/pdf_driver.py` | Scripted UI driver for the initial pilot |
| `interfaces/mcp/pdf.py` | Authored MCP wrapper plus actual SDK discovery and calls |
| `evaluation/upload.py` | Strict normalization and shared property-level verdicts |
| `runners/pdf_matrix.py` | Repeatable UI/MCP matrix, independent outcomes, ablation and baseline reporting |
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

See the [physical module map](MODULES.md) for subjects, MCP/browser adapters, shared
evaluators, and historical-source versus current-code validation.

## Paper-grounded example maps

Explore [email](design/email.html) and [PDF conversion](design/pdf.html) as
ContractGuard-backed MCP cases with proposed browser counterparts.
[Provenance and planned validation](design/README.md) distinguish published
findings, authored examples, and existing synthetic results.

## Live AI-agent experiment

[Eight live-model email/PDF trials](agent_trials/README.md) now use model-selected
MCP/browser actions and Dafny-compiled Python for trace verdicts. This cohort is
separate from the earlier scripted pilots. Source, model decisions, AX/protocol
records, independent sink evidence, and proof outputs are retained.

## AX mapping feasibility

The [first bounded mapping probe](ax_mapping/FINDINGS.md) investigates issue #24
with live semantic inference over retained traces and authored controls. It
reports useful hypotheses alongside citation failures and an unresolved input
boundary review; it does not establish mapping on arbitrary websites.

## Typed capabilities for contract definition

The [draft-contract pilot](draft_contract/FINDINGS.md) instantiates a task contract
from WebVerb-style typed fields, adding explicit confinement, recipient integrity,
no-send and preservation obligations. Four live MCP/browser trials completed,
including two resisted injections; no live violation was observed. A verified
Dafny-compiled checker evaluates the client requests. This is an authored local
fixture with known mappings, not Gmail execution or arbitrary-site verification.

## Reusable verb contracts and task composition

The [trip-planning pilot](trip_contract/FINDINGS.md) adds reusable developer-authored
contracts for flight/place/route searches and a separate trip-authority/composition
contract. Four live MCP/browser trials complete; two injections are resisted.
Twelve compiled controls distinguish local correctness, task authorization and
completion. This is a controlled catalog, with third-party MCP pairing still open.

The [fixed Codex pipeline](contract_pipeline/FINDINGS.md) separately generates
candidate specifications from verb descriptions/code and translates retained
client evidence into typed events. Generated specifications are not silently
promoted into trusted policies; translation and checker correctness stay separate.
