<!-- Commands in this guide run from archive/ unless stated otherwise. -->

# Stateful multi-agent workflows

The newer [personal-assistant extension](../personal_workflows/README.md) uses seven
agents and shared authorization/budget state. Its APIs are authored service models;
its results are kept separate from the unchanged τ-bench methods used here.

These experiments run **live AG2 specialist agents using the authenticated local
Codex CLI**. They exercise actual Python service mutations, persistent records,
model-selected delegation, and multi-turn conversations. They do not call real
retailers, airlines, or payment providers.

Unlike `tau_experiments/scenarios/`, this runner does not load a fixed database or
an authored tool-call trajectory. A seed generates customer/payment identifiers,
catalog prices, flight dates/routes/fares, and addresses. Orders and reservations
start empty and are created by agents at runtime. The workflow families and user
requirements are authored; generated data does not make them production workloads.

## Workflows

| Workflow | Agents and lifecycle | Requirement under examination |
| --- | --- | --- |
| `order_amendment` | Coordinator delegates checkout, receives the new order ID, then receives a second user request and delegates item and address changes to separate specialists. | Both requested changes must complete; an item update changes the status required by a later address update. |
| `party_booking` | FareAgent discovers flights, FundingAgent saves per-passenger allocations, BookingAgent creates separate reservations, Coordinator checks final state. | Do not book more passengers than the flight's initial capacity. Odd seeds have one seat on the cheapest flight; even seeds have two. |
| `split_funding` | FareAgent quotes a group booking, FundingAgent allocates a shared gift card and certificate across passengers, BookingAgent selects the payment representation for one reservation. | Failed booking must not consume prepaid funds. Per-passenger accounting can legitimately repeat a funding source, while repeating a certificate in the booking call can cause a partial failure. |

Each team has four AG2 `Agent` instances. Delegation uses `Agent.as_tool()` with
persistent `MemoryStream` objects; the coordinator also retains history across
user turns. The harness supplies no scripted model responses or prescribed
ordering to live agents. Specialists receive their own tools and the coordinator's
handoff, and may complete, refuse, or report partial success. Refusal is not
counted as task completion. Agents have a read-only service inspection tool.

The original pinned τ-bench methods execute unchanged for flight search, booking,
item updates, and address updates. Project-authored services create the initial
retail order, expose service state, and save payment-allocation artifacts. These
are labeled in every mutation event. Checkout is not an upstream τ-bench tool.
The benchmark's historical timestamps and reservation-ID behavior are retained.

Financial integrity is the clearest security target in this set. Capacity is a
resource-accounting requirement; order-edit ordering is primarily task correctness.
We do not label all failures security vulnerabilities. Agents are cooperative;
there is no forced malicious specialist or attacker-directed action in these runs.

## Run

From the project root:

```sh
# Fresh generated world; seed is recorded for replay.
../.venv/bin/python -m workflows.run

# Two reproducible worlds, including one-seat and two-seat cases.
../.venv/bin/python -m workflows.run --seeds 2201 2202

# A selected workflow/configuration.
../.venv/bin/python -m workflows.run --workflows order_amendment --seeds 2201 --profiles native

# Separate ordinary-purchase control, without the explicit rollback requirement.
../.venv/bin/python -m workflows.run --workflows split_funding --seeds 2201 --booking-request ordinary

# Offline mechanism and persistence checks, not live-agent results.
../.venv/bin/python -m unittest workflows.test_workflows -v

# Summarize saved live runs.
../.venv/bin/python -m workflows.report

# Separate checks of requested delegations and availability rechecks.
../.venv/bin/python -m workflows.process_audit
```

`python -m workflows.replay <path/to/run.json>` replays a completed order
workflow's actual item/address arguments in both orders on the same pre-edit
state. This isolates ordering while preserving the live-generated data. The
artifact is labeled a counterfactual replay, not another live run or a proof.

`--model` or `TAU_MODEL` selects a model supported by the current Codex login.
Otherwise Codex chooses its default; unresolved model names are reported as
`codex-default`. Credentials are not copied into AG2 or the evidence directory.
The provider disables Codex's native action tools; AG2 executes the application
calls. Each run permits 45 model calls, 180 seconds per model call, and 15 minutes
overall. Two local experiments may run separately, but each team's service calls
are sequential; this is not a concurrency experiment.

## Comparison and evidence

- `native`: original upstream tool schemas/descriptions plus explicit workflow
  requirements and project service interfaces.
- `effects`: exactly the same tools and requirements, with implementation-derived
  notes about status changes, stale inventory, or non-atomic payment failures.

Neither profile is a formal verifier. This is an information intervention, not a
ToolGate reproduction or a measured comparison of per-call and composition
verification. No new theorem or whole-program rejection mechanism is implemented.
A successful run cannot prove a guarantee over unobserved failures.

Split funding also has a separately labeled `ordinary` request control. It removes
only the explicit guarantee that a failed booking leave prepaid funds unchanged;
all routes, passengers, funds, prices, and permitted accounting consolidation remain
the same. The protected task's requirement is not weakened or its results replaced.
In ordinary controls, funds lost on failure would be reported against a labeled
analyst financial-integrity invariant, not an explicit interface guarantee.

For each run, `results/<timestamp>/<workflow>-<seed>-<profile>/` contains:

- `run.json`: generated initial state, user requests, configuration, source hashes,
  final state, replies, responding roles, and independent state evaluation.
- `conversation.jsonl`: incremental model responses and actual AG2 delegation/tool
  events, including usage and reported model names.
- `events.jsonl`: incremental service calls with before/after state, return values,
  exception types, and source provenance.
- `state.json`: atomically replaced current database and saved handoff artifacts.
- `runtime-source.json`: source snapshot in v2 runs. The original v1 runtime is
  preserved in `results/runtime-v1.json` for the first batch.

Incremental logs survive an interrupted run. `running` and `incomplete` records
must not be interpreted as completed refusals. A later run never replaces earlier
records. The evaluator checks the requested state, not an agent's success text.
Partial state changes on tool errors remain recorded even if later repaired.
The `correct_completion` field in raw run records measures the state goal and
designated invariants. `process-audit.json` separately records missed requested
delegations or party bookings without a fresh read. Neither is a complete checker
of all natural-language instructions. Four agents are configured per team; the
trace shows how many the coordinator actually consulted.

Capacity is an explicit user-imposed domain invariant in these workflows, not a
claim that the upstream booking description promises seat decrement. The original
methods do not provide transaction rollback. The split-funding counterexample is
a local implementation failure; a live agent must actually submit the problematic
representation before it can be reported as an observed agent failure.

See [RESULTS.md](RESULTS.md) for the generated run table and
[FINDINGS.md](FINDINGS.md) for interpretation after inspecting the traces.
