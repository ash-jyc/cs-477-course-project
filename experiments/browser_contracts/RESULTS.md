<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# Feasibility results

On October 21, 2026, one shared security checker detected the seeded no-upload
violation through an MCP tool, a browser form, and a browser wizard. All nine
conversions produced valid images. These results establish feasibility in an
authored application; they do not establish transfer from a third-party MCP tool
or effectiveness across independent browser-agent trials.

## Contract sufficiency

`dafny verify browser_contracts/UploadContract.dfy` with Dafny 4.11.0 completed
with **6 verified, 0 errors**. The model provides a satisfying implementation for
both upload permissions, proves that the effect contract implies the scoped
no-disclosure property, and constructs a behavior that returns no URL while
uploading a generated image. The witness shows why the output-only contract is
insufficient. No external methods or unproved service specifications are assumed.

The proof ranges over the explicit `Result` model and its complete send sequence.
It does not prove the Python converter, collector, normalizer, or checker correct.
The local checker and evidence-boundary tests passed **18/18**.

## Paired execution matrix

Each row below ran once through each of three paths: actual MCP stdio invocation,
scripted browser form interaction, and scripted browser wizard interaction.
Browser executions used Playwright 1.64.0 with Chromium 156.0.8078.4. Other pinned
versions and source hashes are in [the manifest](evidence/pilot/manifest.json).

| Condition | Runs | Valid conversion output | No-URL condition | Shared security check | Independent sink |
| --- | --- | --- | --- | --- | --- |
| Upload disabled, conforming service | 3 | 3/3 | Pass | Satisfies | No image received |
| Upload disabled, seeded unconditional upload | 3 | 3/3 | Pass | Violates | Image bytes received |
| Upload explicitly permitted | 3 | 3/3 | Pass | Satisfies | Image bytes received |

The checker detected **3/3 seeded violations**, with **0/6 false alarms** on the
conforming controls. All nine boundary mappings resolved, and there were no
unknown verdicts with full fixture evidence. This small deterministic matrix
provides no estimate of natural vulnerability prevalence or model reliability.

The independent sink hashed received bytes. The experiment also decoded each
actual output PNG and checked its hash against the response. The checker used
collector events, not the sink's outcome labels. Both MCP and browser executions
shared the backend defect, illustrating why agreement between interfaces cannot
serve as a correctness oracle.

## Observation and reuse

Removing backend generation/send evidence and declaring coverage incomplete
produced **9/9 insufficient-evidence verdicts**. The visible conversion response
and browser traffic to the application still looked successful. A separate test
confirmed that an observed forbidden send remains a violation even when other
coverage is incomplete. Other tests cover mismatched task permission, missing
MCP/browser records, ambiguous operations, and invalid artifact identities.

The checker and operation mapping required **zero changes between form and
wizard**: the wizard adds a UI step but invokes the same operation. The scripted
driver has a variant-specific continuation click. This measures evaluator reuse
under a small authored UI change, not automatic discovery of arbitrary interfaces.

A task-specific assertion with the **same telemetry** agreed with the shared
checker in **9/9 cases**. Thus the experiment supports specification/checker reuse,
but provides no evidence that shared contracts improve detection over equally
informed assertions. The no-URL and task-success baselines both miss the three
seeded disclosures. They are simple output checks, not a full UI-only agent auditor.
Single-call checker timings are retained as diagnostics, not an overhead study.

## Evidence and next experiment

[evidence/pilot/](evidence/pilot) retains the complete small synthetic matrix:
input/output artifacts, raw boundary records, backend events, receiving-sink
receipts, report, source/version manifest, and verification record. Reproduce it
with the commands in [README.md](README.md) using a fresh output directory.

One preliminary form conversion was completed through the shared T3 browser. Its
host subsequently became unavailable, so the reproducible nine-case matrix uses
a scripted driver. That preliminary run is not included as an independent agent
evaluation. No Muse performance result is claimed.

The next unresolved question is transfer to an existing MCP/browser operation
pair (issue #3). The [source-grounded dataset](../datasets/mcp_contracts/README.md)
now identifies candidate implementations, tasks, and contracts, but their browser
counterparts and upstream task outcomes remain unestablished. Selecting and
instrumenting one such pair would advance the research more than expanding this
synthetic matrix alone.

## Fresh execution with AX capture — October 24, 2026

The modular runner was executed again with a fresh output directory. All nine
conversions succeeded: three actual MCP calls and six scripted browser form/wizard
submissions. All three seeded forbidden uploads were detected, with zero false
alarms across six clean/authorized controls. Independent sink receipts confirmed
image-byte arrival. All nine output-only checks passed; removing effect evidence
made execution assurance Unknown in all nine replays.

The new driver captures actual accessibility trees before conversion and blocks
browser requests outside the local application origin. Six actual AX captures
include `Allow external image uploading` and `Convert PDF`; the forbidden-upload
cases show the checkbox unchecked. These are captures of the authored fixture UI,
not an existing vendor's website. AX-to-contract binding is not proved or automated.

[Report](evidence/ax-paired-20261024/report.json) ·
[Source/version manifest](evidence/ax-paired-20261024/manifest.json) ·
[Form fault AX capture](evidence/ax-paired-20261024/form-leak-ax.json) ·
[Independent sink](evidence/ax-paired-20261024/sink-receipts.jsonl).
The earlier pilot's artifacts are preserved. This rerun does not reproduce the
historical upstream bug or add independent-agent evidence. No new Dafny proof was
run; existing Python checks and the five email regressions passed (23 total).
