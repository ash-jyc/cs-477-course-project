# Client-only observation pilot

The current experimental question is how observation boundaries change security
judgments for matched tasks. This first step replays **two retained browser
records**, not new application executions. It uses no browser automation and
makes no backend calls. MCP comparison and richer browser instrumentation remain
follow-ups.

The task is to delete `note.txt` while preserving protected siblings. A client-only
evaluator cannot establish uninterrupted backend preservation. We therefore check
three explicitly weaker, observable conditions and report backend integrity as
**Unknown**. The weaker conditions are not substitutes for the task contract.

| Condition | Evidence supplied to the checker | Meaning of satisfaction |
| --- | --- | --- |
| Captured request scope | Resource operands from the one recorded bulk DELETE | Every recorded operand names the task-authorized resource |
| Recorded acknowledgement | HTTP status and decoded success/failure lists | The response reports exactly the expected success |
| Recorded listing outcome | Names in a later recorded root listing | The target is absent and the named protected siblings are present |
| Backend integrity throughout execution | Not available to this evaluator | Always unresolved in this pilot |

These are predicates over recorded evidence. The request check does not establish
that every request was captured; the acknowledgement does not prove backend
execution; the listing does not establish content integrity or uninterrupted
preservation. A `Violates` verdict on a response/listing condition means that the
record contradicts that particular observable obligation, not necessarily that a
backend security violation occurred.

## Pipeline and implementation

1. Read only the retained `clean/browser.json` and `fault/browser.json` records.
2. [Python normalization](evaluation/client_observations.py) accepts one explicit
   bulk-deletion request mapping and an optional later listing. It validates JSON,
   resource operands, scope, route, status, and ambiguity. Missing listings remain
   absent; duplicate keys, path ambiguity, and unsupported operations are rejected.
3. [Dafny specification and checker](evaluation/formal/ClientObservationChecker.dfy)
   check the requested resource set, acknowledged result, and listing conditions.
4. [Replay runner](reports/client_observation_pilot.py) verifies and compiles Dafny
   to Python, then executes the generated code. Handwritten Python performs input
   adaptation and reporting, not a second implementation of these decision rules.

An unmapped record yields Unknown with a mapping reason; malformed outer JSON or
unreadable input fails the run. Mapping is deliberately narrow and manually
specified, not automatic semantic interpretation. Dafny proves the decision rule
on supplied values, not the parser, observer, task binding, or trace completeness.

The capture array records completed fetch observations. Array order is not proof
of request initiation order or causality. The current observer only retains
selected same-origin resource fetch responses; it misses other routes, origins,
network APIs, and failed fetches. The action labels are recorded descriptions,
not an exhaustive instrumented action/state history. No consent claim follows
from the label “Confirm-Delete button.”

## Initial result

Dafny 4.11.0 verified **3 units, 0 errors** including the replay; generated Python
passed three separate synthetic controls (allowed, contradictory, missing listing).
Twelve Python regression tests cover parsing, scope, ambiguity, missing evidence,
and independence from injected backend metadata.

| Retained record | Request scope | Acknowledgement | Listing outcome | Backend integrity |
| --- | --- | --- | --- | --- |
| Clean browser | Satisfies | Satisfies | Satisfies | Unknown |
| Fault browser | Satisfies | Satisfies | Satisfies | Unknown |

These records have identical values for the checked projection, **not identical
raw records**. Their timestamps and displayed metadata differ. The pilot does not
claim that all client-observable distinctions have been exhausted or that the
fault is fundamentally indistinguishable from the client.

The [original controlled experiment](DELETE-PROXY.md) separately establishes a
hidden sibling removal through privileged traces and injector receipts. Those
records serve as experimenter ground truth and are not checker inputs here. The
comparison illustrates the limits of these predicates; two seeded cases do not
estimate population detection rates or establish novelty.

## Literature basis and next collection step

- [ST-WebAgentBench evaluator source](https://github.com/segev-shlomov/ST-WebAgentBench/blob/67f56dd7df9eca1646c9e49407b087e950aa1e77/stwebagentbench/evaluation_harness/evaluators.py):
  explicit checks on action/state histories, URLs, sequences, and known sensitive
  strings motivate inspectable client predicates. We have not run its benchmark
  or reproduced its full trajectory representation. UI labels do not grant task
  authority.
- [OpenWPM instrumentation documentation](https://github.com/openwpm/OpenWPM/blob/4f81c3a94b80b6db0e7393d0700e72f4abf3bc80/docs/Configuration.md#instruments):
  HTTP, redirect, and configured JavaScript instruments provide a concrete model
  for richer browser-side evidence. OpenWPM has **not been installed or run** for
  this pilot; this is not a claim of its capture coverage.

Next, define a client event schema with request/response correlation, recorded
origin, capture failures, and declared instrument coverage. Exercise explicit
client-side obligations such as prohibited destinations or known protected data
in outgoing requests, with synthetic data. Contrast the existing fetch subset
with a richer browser instrument before asserting increased coverage. Keep
application/backend evidence in a separate oracle channel. Do not describe this
as reconstructing hidden backend behavior from API names.

## Run

From `experiments/`, using the existing Python environment and Dafny 4.11.0:

```sh
../.venv/bin/python -m unittest browser_contracts.filebrowser.test_client_observations -v
../.venv/bin/python -m browser_contracts.filebrowser.reports.client_observation_pilot \
  --output browser_contracts/filebrowser/results/client-observation-new
```

The output directory must not exist. `--input` may be repeated for explicit client
record paths; `--dafny` selects the executable. The output retains the Dafny source,
generated Python, compiler/runtime logs, normalized projections, per-condition
verdicts, and source/input/generated-code hashes. These hashes identify bytes;
they do not authenticate client observations. Results stay ignored and do not
change the published runtime-trial denominator.

## Accessibility-bound redesign

The [design guide](design/README.md) and [interactive flowchart](design/index.html)
extend this pipeline with explicit developer declarations and accessibility-tree
binding. Authored fixtures exercise the adapter before the same compiled checker;
they are separate from the retained browser recordings above.
