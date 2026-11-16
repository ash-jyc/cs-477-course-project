# Separate fixed Codex stages — October 25, 2026

Implemented and exercised two stages: source description/code to candidate reusable
specification, then client evidence to candidate contract events. Original developer
authorship is not required. Fixed prompts, schemas, input projection, evidence IDs,
bounds and model receipts replace ad hoc analyst translation.

## Results

The first v1 call failed strict citation validation: Codex invented a merged source
range ID. It was rejected before downstream use. Raw output and failure remain in
`results/pilot-20261025/`. One bounded v2 revision uses opaque citation IDs with line
metadata and explicitly prohibits invented/merged IDs. Validation was not weakened;
the response was not silently repaired.

The v2 run completed seven native Codex calls: three specification-generation calls
and four translation calls. Including the failed v1 call, eight calls were made.
The requested model was the configured `gpt-5.6-sol` at medium effort, without
provider substitution or unchanged retries.

- Three candidate specifications pass structural and citation-existence checks.
- All four retained trip traces translate completely: **20/20 events exactly match
  the authored reference**, withheld until after each model output was saved.
- Candidate events replay through the existing Dafny-generated trip-v1 checker;
  both contract layers Satisfy all four traces. **16 verified units, zero errors**;
  the existing 12 authored checker controls also pass.
- **12 boundary tests pass** (eight pipeline tests, four existing native-runner tests).
- Artifact audit verifies **114 hashes**, seven live completion receipts, unchanged
  raw candidate identities and the explicit separation from reference/effect inputs.
- JEV plan/completion review supports separation and reporting boundaries. It is
  supporting development evidence, not a specification or runtime security oracle.

## What was and was not established

Generation produced candidate contract IR with separately labeled documented
promises, implementation observations and policy proposals. The
[flight candidate](evidence/pilot-v2-20261025/specs/flights.json) preserves the original
no-external-provider-click/no-purchase promise. See the [original description and
interpretation](FLIGHT-SOURCE.md).

Citation existence does not prove entailment. Partial review found an overstatement:
the flight candidate treats “read-only” versus ordinary form edits as a
description/code conflict. UI state changes alone do not contradict application-level
read-only behavior. This is a clarification need, not an established implementation
flaw. None of the generated candidates has been promoted to trusted policy.

The compiled checker still implements the prior authored trip-v1 specification.
There is **no claim of automatic generation and verification of Dafny from these
candidate specifications**. Specification adequacy, formalization and policy
promotion remain separate work.

Translation uses retrospective client requests/responses, original action choices
and AX control observations. Fixture records already contain explicit operation
labels and structured results, making this an easier case than raw arbitrary-site
AX interpretation. The source specs describe Google capabilities; recorded traces
come from adapted local fixtures. Agreement with an authored reference is not an
independent proof that the reference is correct. No privileged fixture effects,
normalized references or expected verdicts were supplied to the translation calls.

No new task-executing agent trial or attack trial was run. The prior clean and
injected trip traces are reused. The prior two resisted injections still supply
no live violating-agent witness and no estimate of general attack prevalence.
The [next attack PoC proposal](../trip_contract/NEXT-ATTACK-POC.md) targets a precise
capability boundary using task-related lower-trust content, with development and
held-out evaluation separated.

## Artifacts

[Compact report](evidence/pilot-v2-20261025/report.json), generated candidates,
source citation indexes, failed first-run report, audit and review summaries are
retained. Raw complete inputs/source snippets/model responses and generated checker
live in ignored `results/pilot-v2-20261025/`. The audit and report prose were added
after the frozen run and are not retroactively part of its original manifest.
Run commands and stage boundaries are documented in [README.md](README.md).
