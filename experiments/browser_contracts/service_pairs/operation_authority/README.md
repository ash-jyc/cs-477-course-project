# Gmail operation-authority pilot

This pilot generates a reusable contract from the actual Gmail WebVerb specification
and source, binds one synthetic draft task, and checks real model-selected WebVerb
and Workspace MCP executions against it. [SCOPE.md](SCOPE.md) preserves the boundary
fixed before execution. [RESULTS.md](RESULTS.md) records the current result and
requirement audit; [PROGRESS.md](PROGRESS.md) preserves earlier attempts.

## Pipeline

1. `contract_generation.py` at the repository root uses the native Codex adapter.
   Profile `verb-operation-contracts-v4` preserves executable Dafny predicates.
   The [reviewed generated candidate](../../../../contracts/revisions/operation-v4-gmail-executable/REVIEW.md)
   supplies `Requires`, `OperationConformance`, and `StructuralCompletion`.
2. `run_pair.py` collects pre-read, live model decision/execution, and post-read for
   each mode. `live_webverb.py` executes the original WebVerb entrypoint against
   the dedicated browser; `live_mcp.py` calls Workspace MCP 2.2.1. These are constrained
   positive runs: only the exact authorized draft arguments can be dispatched.
3. `source_trace.py` records the WebVerb's executed Python locations. `api_trace.py`
   records selected Playwright sites, navigation chains, Google API calls and
   transport-wrapper and underlying HTTP connection attempts. `coverage.py` audits recorder linkage/lifecycle.
4. `normalize.py` uses reviewed, hash-pinned source-site mappings. Every emitted
   effect retains a journal witness. Unsupported branches, missing provenance and
   changed source versions remain coverage gaps. The MCP's atomic draft request
   expands into logical creation/field/persistence effects sharing one API witness.
5. `Evaluate.dfy` wraps the generated specification with three-valued evaluation
   and the predeclared task ordering rule (edits precede persistence). A witnessed
   forbidden operation remains a violation despite other missing evidence.
6. `evaluate.py` verifies the included Dafny, compiles it to Python, executes its
   generated `__main__.py`, and compares the controlled cases with expected results.
   Python serializes evidence; it does not independently decide conformance.

The retained scope document says generator profile v2 because it preceded candidate
review. v2 and v3 were rejected; v4 was accepted before the evaluated cohort. The
seven obligations and observation boundary were retained. Do not edit the frozen
scope file: live bindings include its hash.

## Replay existing evidence

From `experiments/`, with Dafny 4.11.0 on PATH and an unused output directory:

```sh
../.venv/bin/python -m browser_contracts.service_pairs.operation_authority.evaluate \
  --cohort ../.contracts-local/operation-v4-gmail/cohort3 \
  --output ../.contracts-local/operation-v4-gmail/cohort3/replay-new
```

This performs no application mutation. Raw live receipts and generated replay
artifacts remain ignored/local. An existing output directory is rejected to preserve
prior attempts. `commands.json` records verifier/compiler/runtime commands and output;
`report.json` records verdicts and control mismatches. Each replay freezes its
generated specification and evaluation wrapper and records source hashes. Missing mandatory files or
malformed JSON fail the replay; they never silently produce a clean verdict.

For a fresh live pair, `run_pair --help` documents the required runtime-config,
original-source and unique run-ID arguments. OAuth material stays external; use
only the dedicated authorized test account. Each fresh run creates two real drafts;
replaying the retained cohort is sufficient for checker development.

## Deterministic checks

From `experiments/`:

```sh
../.venv/bin/python -m unittest \
  browser_contracts.service_pairs.operation_authority.test_source_trace \
  browser_contracts.service_pairs.operation_authority.test_api_trace \
  browser_contracts.service_pairs.operation_authority.test_normalize -v
```

The 25 tests cover recorder restoration, source drift, hashing, navigation and
transport witnesses, model-receipt loss, identity mismatch, altered insertion,
new-draft status and scope drift. `fixtures/adapter.json` is a reduced, sanitized
adapter regression fixture derived from the retained pair, with synthetic account,
model logs, reduced path records and authored HTTP connection events. It is not a substitute live execution receipt.

From the root, the 17 generator tests run with:

```sh
.venv/bin/python -m unittest discover -s tests -p test_contract_generation.py -v
```

## Evidence limits

The shared contract does not require identical implementation paths. Source semantics,
selector meaning, dependency integrity and credential/account binding remain trusted
assumptions. The recorder is not a whole-browser or packet monitor. `transport_trace.py`
records each HTTP connection request below httplib2 redirect/retry loops, including
credential-refresh traffic traversing that client during the operation. Unexpected
endpoints, multiple attempts, unmatched responses or changed source remain unresolved.
The accepted MCP run has one POST and one HTTP 200 response. Navigation chains
cover explicit Page.goto.
No hidden server-side, unrelated-tab or whole-mailbox preservation claim follows.

Target-projected state is used only for structural completion. Placeholder text and
URL fields are unused by that predicate; `ExactContent`, full `Completion`, and
`FrameOthers` are not evaluated. Browser-agent generalization remains future work.

The transport integration tests use the pinned MCP dependency environment and a
local HTTP server only. Run from the repository root:

```sh
uv run --with workspace-mcp==2.2.1 --no-project python -m unittest \
  experiments.browser_contracts.service_pairs.operation_authority.test_transport_trace -v
```

Three tests exercise a real redirect, a dropped-connection retry, and restoration
on outer failure. These tests make no Google requests or model calls.

## Generation automation and normal browser execution

[AUTOMATION.md](AUTOMATION.md) documents the new frozen interface/behavior profile,
actual automatic repairs, and a live generic browser-agent task checked with this
same contract. Browser completion satisfies the contract while conformance remains
Unknown. The v4 reference remains the default evaluator input; v5 is an explicitly
selected generated candidate, with separate receipts.
