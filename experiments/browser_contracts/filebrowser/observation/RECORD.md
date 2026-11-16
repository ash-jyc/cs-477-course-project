# Browser execution record v1

An **execution record is a versioned, evidence-linked account of one bounded
attempt to perform a task**. It preserves what the agent issued, what each
instrument observed, how observations were associated, and what remains unknown.
It is not a reconstruction of hidden reasoning, a proof of causal execution, or
a claim that all effects were captured.

The machine definition is [browser-record.schema.json](browser-record.schema.json).
The [validator](record.py) checks that definition plus evidence hashes, references,
and selected semantic constraints. The first concrete instance is
[record.json](../evidence/browser-interaction-20261023/record.json), containing
8 issued actions, 15 observation references, and 10 byte-bound artifacts.

## What belongs in a record

| Part | Required meaning |
| --- | --- |
| Task and run identity | One attempt, requested outcome, protected resources, and developer declaration reference if actually available |
| Execution environment | Application/version, driver, browser location, application isolation, and authentication setup |
| Collection window and coverage | Actual start, known stop or null, instruments, included/excluded evidence, errors, drops, truncation, and unresolved effect closure |
| Issued actions | Stable IDs, click/key parameters, dispatch outcome, and pointer to the retained action ledger |
| Observations | Stable IDs, type, raw evidence reference, and a recorded action-window marker where available |
| Artifact inventory | Relative paths, SHA-256, evidence boundary, and captured/derived/authored origin |
| Assessments | Separate obligation/verdict/evidence/limitation entries; client and experimenter claims remain distinct |

All references resolve to a named artifact and JSON Pointer. For example:

```json
{
  "id": "resource-fetch-1",
  "kind": "resource-fetch",
  "action_window": "a08",
  "relation": "active-action-window",
  "evidence": {
    "artifact": "interaction.json",
    "pointer": "/trace/events/0"
  }
}
```

This says that the collector recorded a resource request while marker a08 was
active. It does **not** say a08 caused every effect of that request. The referenced
raw record retains method, resource arguments, response, request ID, and start/end
timestamps. Other observations retain UI snapshots and control attributes. Raw
values stay in those artifacts, avoiding a second ambiguous copy of the evidence.

The actions array is the agent's issued-command order. The observations array is
serialization order, not a total chronological or causal order across instruments.
Wall-clock and monotonic times remain labeled in raw records; missing times are
not invented. `dispatch: succeeded` means the interaction tool accepted/completed
the command, not that the task progressed. The retained a05 Delete keypress is the
concrete example: the key was dispatched, but no confirmation opened.

## Scope each assessment to its trace

Every assessment must identify the evaluated trace and contract clause. A clean
normalized mutation trace satisfies the preservation clause over its recorded
events; coverage is a separate collection property. This does not establish
whole-execution conformance or conformance of other/future traces. Existing v1
records retain historical coverage-aware assessments; their `Unknown` preservation
values concern whole-execution assurance, not the truth of the `Safe` predicate
on the clean supplied sequence. See [trace-verdict definitions](../TRACE-VERDICTS.md).
Historical schema-v1 records and assessments are preserved. The current proof
replay report (schema v2) separately records `trace_conformance`,
`coverage_complete`, and `execution_assurance`; the legacy checker retains its
coverage-aware output. See the [proof snapshot](../evidence/trace-contract-v2/README.md).

## Recording procedure

1. **Declare the task and boundary first.** Assign a fresh run ID; identify target,
   protected resources, exact app environment, instruments, and expected coverage.
   A method/button name does not supply permission. Reference a real developer
   contract if provided; otherwise retain null rather than generate one from labels.
2. **Prepare an isolated initial state.** Record its identity separately. Authenticate
   before task capture when credentials cannot be recorded safely. Document that
   exclusion. Keep backend oracle evidence in its own boundary.
3. **Start collection before the task actions.** Record installation/start time,
   collector source hash/version, frame/document scope, capture limits and failures.
   For this first run, the observer starts after login; a full AX collector is absent.
4. **Record every issued action and the returned observation.** Assign the action ID
   before dispatch. Preserve no-ops, failures, cancellations, and retries. Record
   click/key arguments and dispatch outcome, then retain actual page/network
   evidence. Do not replace ordinary UI actions with HTTP calls and label it a
   browser task. Do not store private chain-of-thought or invent hidden reasoning.
5. **Preserve association uncertainty.** Per-request IDs, action-window markers,
   timestamps, and selected controls are evidence. Use `active-action-window` only
   when that marker was recorded; otherwise use null/none. Version 1 cannot express
   a proved `caused-by` relationship. DOM attributes are not a captured CDP AX tree.
6. **End or export explicitly.** Prefer stopping collectors and recording a stop
   time in future runs. The current run exported an observer snapshot without
   uninstalling it: `termination: snapshot-export`, `ended_at: null`. The video stop
   time is not repurposed as a network-collector stop time. Version 1 requires
   `effect_closure: unknown`; recording completion never proves backend completion.
7. **Package, validate, then assess.** Retain sanitized raw evidence, immutable hashes,
   coverage gaps, and screenshots. Exclude auth headers, cookies, tokens and personal
   data at collection time. Validate structure/references, then run property-specific
   evaluators on the appropriate evidence subset. Report Unknown when unsupported.

The current record was assembled after the live capture from preserved source
artifacts; it does not pretend this schema was installed before that run. The
collector already supplied action markers, request IDs and timestamps. The schema
makes the existing evidence and omissions explicit and defines future capture.

## Trust and validation boundary

The validator rejects schema violations, duplicate JSON keys, escaping/missing
paths, stale hashes, unresolved pointers, duplicate IDs, inconsistent action
projections, unknown/mismatched action windows, and privileged oracle references
used to support client-boundary observations/verdicts. A stopped collector must
have a recorded stop time. It rejects causal and closed-effect claims unsupported
by this version's vocabulary.

Validation establishes **record integrity and consistency**, not observation
truthfulness, contract satisfaction, complete capture, or backend safety. The
observer and recorder remain trusted instrumentation. SHA-256 binds bytes but
does not authenticate the author. The validator is not a privacy scanner or a
Dafny proof, and it cannot establish the adequacy of a declared contract.

The bundle may contain a separately labeled experimenter oracle for comparison.
Client evaluation must receive only its permitted artifact subset. In this run,
only `client.json` entered the client normalizer and Dafny replay; the endpoint
oracle did not. Merely packaging both in the same record does not combine their
observation boundaries.

## Run validation

From `experiments/`, using dependencies in `browser_contracts/requirements.txt`:

```sh
../.venv/bin/python -m browser_contracts.filebrowser.observation.record \
  browser_contracts/filebrowser/evidence/browser-interaction-20261023/record.json
../.venv/bin/python -m unittest browser_contracts.filebrowser.observation.test_record -v
```

This v1 format describes our narrow browser pilot. MCP-specific events, complete
CDP collection, richer task schemas, authenticated developer declarations, and
proved causal bindings require explicit extensions and validation; they are not
implied by this record.

## Subsequent actual AX captures

The [matched preservation runs](../BROWSER-EFFECT-COMPARISON.md) also retain actual
main-frame CDP AX snapshots as client `page-state` evidence in v1 records. This
does not retrofit the first guided run with an AX tree or supply the missing
developer contract. Privileged syscall verdicts remain separate assessments.
