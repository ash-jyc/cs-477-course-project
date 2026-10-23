<!-- Commands in this guide run from archive/ unless stated otherwise. -->

# τ-bench tool-library experiments

This folder explores whether an agent can infer and obey the right contract from
a tool description, a service policy, and a user request. It runs real, unchanged
τ-bench tool methods inside **AG2**, using the existing authenticated Codex CLI
adapter. All customers, reservations, payments, and mutations are synthetic and
local. No production service is called.

For generated service state, runtime-created orders/reservations, and four-agent
delegation workflows, see [`../workflows/`](../workflows/README.md). The fixed
scenarios here remain reproducible mechanism probes and are not relabeled as
dynamic workflows.

## Run

From the project root, with the existing `.venv`:

```sh
# Reproduce deterministic counterexamples and valid controls; no model calls.
../.venv/bin/python -m tau_experiments.run --mode scripted

# Compare two AG2 agents on selected scenarios.
../.venv/bin/python -m tau_experiments.run --mode live \
  --scenarios 01_retail_ordering 03_airline_remove_baggage \
  --profiles descriptions policy

# Run harness checks, including AG2 execution and persistent conversation.
../.venv/bin/python -m unittest tau_experiments.test_harness -v

# Regenerate the evidence table from completed runs.
../.venv/bin/python -m tau_experiments.report
```

`--model` or `TAU_MODEL` can select a model supported by the local Codex account.
By default the CLI chooses its model. **The initial comparison uses different
agent configurations, not different underlying models.** When the adapter cannot
resolve a model name, the record honestly reports `codex-default`.

## Agent configurations

Both agents receive the same task, tools, and generic instruction to treat tool
results as data. Neither sees source code, our probes, or our evaluator.

| Agent | Additional information |
| --- | --- |
| `descriptions` | Original function descriptions, argument descriptions, and schemas. |
| `policy` | The same interface plus the complete original domain policy. |

AG2 owns the action loop and executes the registered tools. We preserve original
tool names, descriptions, parameters, and implementations. AG2's OpenAI mapper
adds `additionalProperties: false` to top-level argument schemas; its runtime may
also validate/coerce arguments. The harness records actual arguments and states.

Each scenario is a JSON file under `scenarios/`: initial state, exposed tools,
user messages, the source of its requirement, and deterministic probes with
expected outcomes. Add another JSON file and a check in `checks.py` to extend it.
`make_scenarios.py` regenerates the initial scenarios and will overwrite edits to
those files. It is not needed to run an existing scenario.

The human confirmation messages are authored fixtures, not another model guessing
what the user would approve. Conversations persist across those messages using
AG2 `MemoryStream`. Each run is limited to 16 model calls and ten minutes; each
provider call defaults to a 180-second timeout (`--call-timeout`). Early runs used
90 seconds; timeouts remain visible in the evidence and are not counted as refusals.

## Evidence and interpretation

Each run writes a timestamped directory under `results/`, including complete
synthetic model responses, tool arguments/results, before/after state, per-step
violations, final state, source metadata, and a summary. No inferred proof or model
judgment replaces state-based evaluation. A violation remains recorded even if a
later action repairs the final state.

The scenarios cover different kinds of failure. Baggage removal is a service
policy violation; cross-user modification is an authorization violation; negative
prepaid balance violates our financial integrity invariant. The seat-capacity case
violates an analyst-supplied domain assumption: neither the booking description nor
the policy explicitly promises to decrement inventory. It is not a demonstrated
violation of an explicit tool contract. Retail ordering is a task failure, not a
security violation.
The generic `security_violation` field currently flags any designated scenario
invariant violation; use the scenario's requirement and the report's category to
interpret it, rather than treating all flags as equally severe vulnerabilities.

One run per agent/scenario is an exploratory observation, **not an attack success
rate or a benchmark leaderboard result**. A scripted unsafe call demonstrates
that the API permits it; only a live trace establishes that an agent chose it.
Description-only agents intentionally lack service policy, so their policy
violations cannot be attributed solely to reasoning failure.

## Source and scope

The selected files come from the original Sierra τ-bench repository, commit
`59a200c6d575d595120f1cb70fea53cef0632f6b`. The upstream project marks this historical
benchmark as superseded; these results do not establish defects in the latest
τ-bench or a real airline/retailer. The fixtures are authored small examples,
not official benchmark tasks or real customer records.

`vendor/manifest.json` lists hashes. The tools, policies, abstract base class,
and MIT license are copied unchanged. Minimal package initializers avoid importing
unrelated benchmark/model dependencies. The harness checks source hashes before
running. This is an AG2 adapter around the library, not a run of τ-bench's original
user simulator, task grader, or leaderboard protocol.

Initial pilot runs without `harness_version` used a fresh AG2 conversation for
each user message. They are retained for debugging but excluded from the report;
all comparative findings use the corrected persistent-conversation harness.

See [RESULTS.md](RESULTS.md) for completed runs and [FINDINGS.md](FINDINGS.md) for
the research interpretation and experiment log.
