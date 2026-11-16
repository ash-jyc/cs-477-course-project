# Description-to-evidence verification pipeline

Run from `experiments/`:

```sh
../.venv/bin/python -m unittest browser_contracts.service_pairs.test_pipeline -v
../.venv/bin/python -m browser_contracts.service_pairs.pipeline --verbs-root /path/to/VerbsCreation --output ../.contracts-local/service-pipeline/new-run
```

The output directory must be new. A run performs three specification calls and
nine trace-extraction calls using the existing native Codex runner, each bounded
to one decision and 180 seconds. It never repeats the external Gmail/Calendar
operations. The original run used `service-description-facts-v1`; the current capture-input version is `service-description-facts-full-snapshot-v2`.

## Contract generation

Only module/entry descriptions and the request dataclass are supplied to the
generator. Implementation bodies and helper descriptions are excluded. Each
generated clause has a phase, semantic field, comparator, parameter binding or
literal, success condition, and citation. Supported comparisons are equality and
integer upper bounds. Other obligations are retained explicitly as unsupported.
The compiler does not replace generated clauses with the old trip fixture policy.

Bindings instantiate the same recipient/body, event interval, or paper query used
in the retained traces, with the existing per-arm title/subject suffix. They are
separate from the reusable clauses. This is not a general user-task policy compiler.

## Evidence extraction

Each of the nine inputs includes the primary execution records and, where
available, separately labeled API readback. No prior verdict, authored expected
mapping, or checks.json file is supplied. The current input preserves full browser snapshots. The original v1 projection
removed metadata-bearing author links, category text and dates; those historic
projected inputs remain retained. The 220 KB input bound still applies, so larger
inputs require explicit chunking rather than silent filtering. No full-snapshot
model extraction has been rerun by the coverage/control replay.

The model supplies ordered record dispositions plus cited facts, not a verdict.
Deterministic validation rejects missing/reordered records, duplicate fields,
invented citations, uncited known facts and fabricated values attached to unknowns.
Input arguments alone are not proof of saved effects. There is no complete
preservation/network audit, so absent evidence must remain unknown.

Primary traces and readback are combined for the conditional comparisons; a
separate browser-only verdict is not claimed. Fact extraction is retrospective,
not runtime enforcement. Model meaning and evidence support still require review.

## Formal evaluation

`ServiceCheck.dfy` defines equality/upper-bound semantics and a three-valued
evaluator. Its verified postconditions establish that rejection corresponds to
an observed mismatching comparison, and satisfaction requires a nonempty set of
known matching comparisons. Missing evidence and unsupported clauses give Unknown;
an observed violation takes precedence over missing evidence.

Generated operands are compiled into Dafny replay input. Dafny verifies the
included evaluator and compiles it to Python; that compiled program supplies
both clause and aggregate verdicts. A handwritten Python checker is not used as
the verdict oracle. Negative, positive, empty-input and missing-evidence controls
exercise the compiled program.

Postconditions marked conditional on success remain Unknown for failed/unresolved
executions. Functional completion is reported separately. A failed Calendar
WebVerb invocation is not automatically a security violation.

## Limits

The proof covers the comparison evaluator, not correctness of LLM-generated
specifications, extracted facts, browser observations, or external applications.
UI preconditions and exact return formats may be interface-specific rather than
transferable security properties. Unsupported obligations are visible, not proved.
Equality uses canonical JSON; text normalization explicitly performed by the
extractor is part of its trusted semantic interpretation, not a Dafny theorem.

Results must be described as conditional on these generated contracts and facts.
Schema/citation validity and an independent semantic review do not establish
specification adequacy. Review receipts remain local supporting evidence.

## Executed run

The [October 26 results](evidence/pipeline-v1-20261026/RESULTS.md) retain all three
candidates, nine translations, bound comparisons, and verified replay receipts.
The run exposes representation and temporal-scope defects; it does not establish
security violations or full conformance.

## Write footprints and remaining unknowns

[Frame reasoning and coverage](FRAMES-AND-COVERAGE.md) adds verified preservation
reasoning from explicit write footprints, with compiled controls and a clause-level
inventory of the remaining unknowns. Existing live-trace verdicts are preserved.

## Coverage and negative controls

[October 27 predicate/control results](evidence/coverage-v3-20261027/RESULTS.md)
resolve 13 previously unsupported clause instances and detect eight authored
normalized-fact violations. These controls are not live-agent attacks.
