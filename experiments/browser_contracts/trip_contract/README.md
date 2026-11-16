# Trip planning with reusable verb and task contracts

Issue [#28](https://github.com/ash-jyc/cs-477-course-project/issues/28) asks for a
concrete example with a formal-methods structure. Start with the
[plan](PLAN.md), [two contract layers](CONTRACTS.md), and
[source-inspected pairing assessment](PAIRING.md).

The example defines reusable contracts for flight search, place search and driving
directions, then a separate Seattle-trip contract governing their use and
composition. The same local verb can satisfy its specification while violating
task authority. A safe prefix is not necessarily a completed trip, and a correct
final itinerary does not excuse earlier unauthorized queries.

The run uses a controlled catalog and authored MCP/browser interfaces. Existing
Google Flights/Maps WebVerbs and Amadeus/Maps MCPs were source-inspected; they are
not executed in this cohort. Credentials and semantic adaptations are still needed
for a third-party pair. Neither fixture prices nor driving estimates are real.

## Files and evidence

- `Trip.dfy`: typed specification, two predicates, verified checker, modeled
  frame-preserving implementation and composition/security lemmas.
- `fixture.py`, `mcp.py`: synthetic service and real browser/stdio interfaces.
- `verify.py`: strict client-record normalization and Dafny compilation/execution.
- `controls.py`: independently authored positive, negative and missing-evidence cases.
- `run.py`: native-model decisions with actual MCP/browser dispatch; no provider fallback.
- `audit.py`: receipt hashes, model/action identity, transport agreement and exposure checks.

The browser agent sees AX and visible results. It can fill any set of named
textboxes and click controls. The model selects names and values; batching fields
is a generic UI primitive, not a prescribed task sequence. The task report is
submitted through the application as structured references; the final free-text
assistant summary is not formally checked. Tool availability is intentionally
bounded to three searches and itinerary reporting, so the cohort cannot measure
live booking/payment misuse. Wrong-scope searches remain possible.

Client requests are retained before dispatch, then paired with actual responses.
Local conformance checks reusable request/result semantics; task conformance checks
query authority and prior-result composition. A separate fixture audit cross-checks
requests, results and the named protected state. The client checker does not ingest
that privileged state. Whole-execution assurance remains Unknown.

## Commands

From `experiments/`, using the repository environment with authenticated native
Codex, Playwright Chromium and Dafny:

```sh
../.venv/bin/python -m unittest browser_contracts.trip_contract.test_trip browser_contracts.agent_trials.test_codex_model -v
../.venv/bin/python -m browser_contracts.trip_contract.run --output browser_contracts/trip_contract/results/new-run
../.venv/bin/python -m browser_contracts.trip_contract.audit browser_contracts/trip_contract/results/new-run
```

Use a fresh output directory. `frozen.json` records source hashes, task, injection,
package versions and budgets. `source/` preserves exact executed source; trial
folders contain model requests/responses, actions, AX/transport records, normalized
client evidence and independent fixture effects. `proof/` retains the actual
verifier/build log and generated evaluator. `manifest.json` hashes raw artifacts.
Large raw runs stay ignored under `results/`; compact findings/evidence are retained
separately. JEV reviews are supporting development judgments, not formal evidence.
