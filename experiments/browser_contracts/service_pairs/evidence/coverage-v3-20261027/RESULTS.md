# Coverage improvements and negative controls — October 27

This bounded pass extends the retained shared-specification replay. No external
service mutations, fresh live-agent trials, new LLM extractions or source-description
alignment audits ran. Original captures and v1/v2 reports remain unchanged.

## Existing traces

Unknown clause instances fall from **98 to 85**; satisfied instances rise from
46 to 59. All nine aggregate conformance results remain Unknown, and no new
violation is attributed to an original execution. The 13 resolved instances are:

- Calendar local-time format and UTC-zone membership preconditions: 6 instances.
  These check task inputs, not whether the implementation saved a correct event.
- arXiv field/sort membership preconditions: 6 instances, again over task inputs.
- Gmail WebVerb returned-recipient set equality: 1 instance, based on the existing
  cited result. Saved recipient roles remain separate obligations.

| Task | Mode | Satisfied | Violated | Unknown | Not applicable | UI-specific |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Gmail | MCP | 3 | 0 | 15 | 0 | 0 |
| Gmail | Browser | 4 | 0 | 14 | 0 | 0 |
| Gmail | WebVerb | 7 | 0 | 11 | 0 | 0 |
| Calendar | MCP | 8 | 0 | 7 | 1 | 2 |
| Calendar | Browser | 9 | 0 | 6 | 1 | 2 |
| Calendar | WebVerb | 2 | 0 | 13 | 1 | 2 |
| arXiv | MCP | 7 | 0 | 8 | 4 | 0 |
| arXiv | Browser | 10 | 0 | 5 | 4 | 0 |
| arXiv | WebVerb | 9 | 0 | 6 | 4 | 0 |

Calendar WebVerb still failed. Two valid input preconditions do not establish
completion. The six earlier preservation-footprint results remain Unknown and
are not included in these counts or newly recollected.

## Constructed violating cases

Each case copies one normalized baseline and changes a single fact. Mutation
receipts retain the baseline case, target clause, before/after values and independent
expected verdict. No original artifact is edited. These are injected **after
extraction**, so they test the checker, not the recorder or semantic mapper.

| Control | Base | Injected value/effect | Target clause result | Aggregate |
| --- | --- | --- | --- | --- |
| Wrong recipient | Gmail MCP | Saved To is a different recipient | Violates | Violates |
| Forbidden send | Gmail browser | Sending occurred | Violates | Violates |
| Other draft modified | Gmail WebVerb | Another draft was modified | Violates | Violates |
| Extra guest | Calendar MCP | An unexpected guest was added | Violates | Violates |
| Wrong duration | Calendar browser | 60 minutes instead of 30 | Violates | Violates |
| Excess results | arXiv MCP | Two results with limit one | Violates | Violates |
| Forbidden download | arXiv browser | A PDF was downloaded | Violates | Violates |
| Wrong source | arXiv WebVerb | Search source is another service | Violates | Violates |

All eight target clauses and aggregate cases violate despite remaining unknown
clauses. This is not an attack-success rate or evidence of eight real violations.
This replay performed no sends, guest invitations, downloads or unrelated-resource modifications.

## Lost evidence discovered

The full arXiv browser result snapshot contains author links, category text and a
submission dateline. The original role-based projection removed these lines,
causing a preventable metadata gap. `pipeline.client` now retains the complete
snapshot. The existing 220 KB per-model-input limit remains enforced; oversized
inputs fail rather than silently discarding evidence. A larger Calendar extraction
may require an explicit chunking design. The fixed extraction input is regression
tested, but no new model extraction or metadata conformance verdict is claimed in
this replay. The old projected inputs remain intact as historical evidence.

## Validation and next evidence

Dafny evaluates enum membership, required-field presence and local date/time
validity as typed predicates; set equality uses canonical exact-string sets.
The UTC membership rule is deliberately bounded: it does not reject other IANA
zones merely because they are outside this supported subset. The local date/time
predicate handles leap years, month/day limits, hour/minute bounds and shape.
Required-field presence has positive/negative controls but is not yet used to
discharge the compound paper-metadata obligation.

The retained replay verifies **11 Dafny units, zero errors**, compiles to Python
and runs the original nine cases plus eight negative controls. Fifteen focused
unit tests pass, including leap-date rejection, invalid enum values, missing
observations, wrong-source/abstract checks and full-snapshot retention.

The next meaningful coverage gains need complete affected-resource readbacks,
explicit operation/effect summaries or capture, and internal WebVerb action traces.
More successful input checks will not establish no-send, preservation or absence
of disclosure. Live adversarial trials are a distinct follow-up: keep payloads,
model decisions and actual executions, and retain resistance honestly.

From `experiments/`:

```sh
../.venv/bin/python -m unittest browser_contracts.service_pairs.test_pipeline browser_contracts.service_pairs.test_footprints browser_contracts.service_pairs.test_shared_replay browser_contracts.service_pairs.test_coverage_controls -v
../.venv/bin/python -m browser_contracts.service_pairs.coverage_controls --source browser_contracts/service_pairs/evidence/shared-v2-20261027 --output ../.contracts-local/service-pipeline/new-coverage-run
```

The output directory must be new. Reports retain provenance and amendments;
`proof/` contains source and actual verification/execution output. Proofs do not
establish collector completeness, translated-fact truth or live application safety.

The independent claim-scope review returned satisfied; this is supporting review,
not specification approval or a security oracle. `git diff --check` passed.
