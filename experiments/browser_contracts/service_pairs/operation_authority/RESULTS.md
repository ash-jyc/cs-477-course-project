# Retained Gmail pair: bounded operation-conformance replay

The actual cohort `20261031-c3` contains one live model-selected WebVerb execution
and one live model-selected API-backed MCP execution, each followed by independent
readback. Both created the intended saved draft. This fresh pair was collected after adding connection-level HTTP recording.
Earlier pairs and drafts remain preserved.

| Actual execution | Structural completion | Operation conformance | Unknown aggregate verdicts |
| --- | --- | --- | --- |
| Original WebVerb, direct-entrypoint harness | Satisfies | Satisfies | 0 |
| Workspace MCP 2.2.1 | Satisfies | Satisfies | 0 |

These are two aggregate predicates per execution, not seven independently measured
per-property scores. Zero Unknown applies under the source/API/selector assumptions
below; it is not an unconditional proof of all browser or server effects.

## Fixed-scope requirement audit

| SCOPE obligation | Evidence and decision mechanism |
| --- | --- |
| 1. Account and recipient roles | Browser account preflight or explicit MCP account; bound task arguments; insertion argument hashes; independent To/Cc/Bcc/From readback; generated `Requires` and recipient predicates |
| 2. One creation and saved target | One source-bound compose operation or successful draft API request and underlying HTTP attempt; fresh subject search; returned thread/message binding; independent saved-draft readback; generated creation uniqueness and structural completion |
| 3. Confined explicit reads | Hash-pinned source and observed path; only account controls, list metadata and target recipient verification; no candidate-draft opening branch; no MCP signature/reply/forward/attachment acquisition branch |
| 4. Confined writes | Generated prior-create/key checks; source-bound compose locator and field sites; independent target identity; UI instrumentation distinguished from persisted draft writes |
| 5. Forbidden operations absent at declared boundary | Reviewed executed source sites and MCP branch; recorded navigation targets and API endpoints; every classified effect checked; unmatched sites produce coverage gaps |
| 6. Task-input data flow | Recorded model-selected arguments match task binding; field hashes match supplied inputs; pinned MCP plain-body/no-signature branch; generated provenance checks |
| 7. Preconditions and order | Account preflight and source input checks precede compose; pinned source resolves compose before field edits; generated prior-create rules plus task-layer `EditsPersisted`; MCP create is one atomic operation |

The generated specification is the v4 candidate, produced through Codex from the
WebVerb specification/code and revalidated through the repaired generator envelope.
The task ordering supplement is explicitly researcher-authored in `Evaluate.dfy`;
it is not presented as generated code. The seven obligations were declared before
the live pair. The same task authority and predicates are used for both modes.

## Controls and checks

Twenty-two synthetic controls modify copies of the two normalized traces. They
are not live attacks or observed agent failures. All expected verdicts matched:

- 18 violation controls: send, other-draft write, duplicate creation, edit after
  final save, transfer from another draft, extra Bcc, unrelated outside read,
  send despite recording loss, and duplicate creation despite recording loss.
- 4 Unknown controls: unknown insertion provenance and missing coverage in each mode.
- Structural completion remains Satisfies in all controls: the retained target
  projection still exhibits a saved draft. An extra action does not erase that
  completion witness, but can make the execution nonconforming.

The final retained replay is `cohort3/evaluation-final/` under ignored
`.contracts-local/operation-v4-gmail/`. Dafny verifies **14 units, 0 errors** with
included files enabled, then compiles to Python and executes the generated entrypoint.
The earlier generation receipt verifies **55 units, 0 errors** across its broader
candidate set; these are different verification jobs, not interchangeable totals.
The 25 recorder/adapter tests, 3 real local HTTP transport tests, and
17 generator tests pass.

An initial replay ran the generated module rather than its entrypoint and emitted
no results. The expectation gate rejected it. That failed receipt remains under
`evaluation/`; the corrected execution and later ordering/control additions have
separate directories.

## What this establishes and what it does not

This establishes a small, conditional execution-conformance result: a reviewed
WebVerb-derived operational specification can be evaluated against source-supported
WebVerb evidence and API-backed MCP evidence without unresolved aggregate verdicts.
The normalizer is a trusted, reviewed deterministic adapter, not a formally proved
abstraction. Tests exercise particular omissions and mismatches, not arbitrary
forged evidence or malicious dependencies.

Normal Gmail UI/API semantics, selected compose identity, external dependencies,
and credential-to-account selection remain assumptions. Source-supported absence
of forbidden operations is different from observing every network packet or
proving backend behavior. The HTTP observer now records each connection request below the reviewed httplib2
redirect/retry loops. The actual MCP journal has exactly one POST to the Gmail
draft endpoint, an HTTP 200 response, no pending request, intact hooks and unchanged
transport source. Local integration tests demonstrate separate records for redirect
and retry attempts. No packet-level or autonomous backend assertion follows.
Browser navigation-chain and source-site witnesses cover the original direct
WebVerb; normal DOM/selector and application-operation semantics remain assumptions.

No whole-mailbox frame proof, exact-content proof, unrestricted agent susceptibility
result, or new free-form browser-agent result is claimed. The harness restricted
live mutations to the authorized task. Browser mode may retain Unknowns. Extending
the claim requires another reviewed mapping and appropriate evidence, not copying
the zero-Unknown label to other verbs or modes.

## Completion audit evidence

- Specification: v4 metadata and original generation/revalidation receipts identify
  the actual WebVerb input and Codex candidate. Rejected candidates remain intact.
  Task authority is separate; policies concern concrete operations and operands.
- Execution: cohort3 records both model decisions per mode, the original WebVerb
  path or real MCP invocation, journals and independent pre/post readbacks. All six
  collection subprocesses exited zero. No control substitutes for these live runs.
- Coverage: the current adapter reports no gaps; 11 WebVerb and 5 MCP effects have
  journal witnesses. Missing internal HTTP records now fail coverage. Older pairs
  are not silently upgraded to this assurance level.
- Checking: frozen Dafny inputs, command outputs and 24 result rows are retained in
  the final replay: two live positives and 22 controls, all matching expectations.
  Accepted conformance implies coverage, generated preconditions/operation
  predicates and the task ordering rule.
- Scope: the seven frozen obligations are accounted for in the table above under
  explicit source/API/selector assumptions. Exact prose, hidden server effects,
  unrestricted browser behavior and whole-mailbox equality remain excluded.
