# Fixed specification and trace-translation pipeline

The reusable specification need not be written by the original developer. This
pipeline uses a verb's natural-language description, signature and code to propose
it. Contract authorship and contract scope are different questions: reusable verb
specifications remain distinct from task authority and composition.

## Stage 1: source to candidate specification

`generate_spec` reads an explicitly supplied verb source, extracts the actual
entry-function docstring with Python AST, and assigns stable opaque evidence
IDs with line-range metadata to the complete source. One native Codex call produces structured inputs,
outputs, preconditions, postconditions, permitted/forbidden effects, preservation
clauses and ambiguities. Each clause is labeled as a documented promise, an
implementation observation, or a proposed policy addition.

Deterministic validation checks the schema and that citations exist; source-derived
clauses must cite evidence. It does not prove that a citation supports the claim,
that the contract is adequate, or that the implementation satisfies it. Code is
not automatically ground truth: a bug must not become a requirement. Description
and implementation conflicts are explicit unresolved findings. Policy additions
are not attributed to the original author.

The output is candidate contract IR, not automatically generated/verified Dafny.
Promotion into a trusted policy requires a separate adequacy/consistency review
and formalization step. The existing trip-v1 checker remains unchanged in this
pilot; it is not claimed to have been generated from these candidate specs.

## Stage 2: client evidence to candidate events

`translate_trace` takes an explicit whitelist of retained client records, selected
agent actions and projected AX control observations, plus the candidate source
specifications and the fixed trip-v1 event vocabulary. It never reads privileged
fixture effects, reference mappings, normalized ground truth or existing verdicts.
Model inputs and outputs are retained separately for each trace.

One Codex call returns one ordered mapping per client record. Each mapping contains
an event or an unresolved reason. The validator rejects omissions, duplicate IDs,
reordering, malformed events and fabricated events attached to abstentions. It
checks shape, not semantic truth. A wrong-but-well-formed mapping is retained for
comparison, never silently corrected.

The untouched model output is saved before any reference comparison. A separate
comparison then invokes the prior deterministic normalizer as the withheld authored
reference. This measures agreement with that reference, not independent truth.
Only complete candidate translations are replayed through the actual Dafny-generated
trip checker. A trace with an unresolved mapping is withheld, not converted into
an empty satisfying trace. Candidate checker verdicts remain conditional on mapping
correctness. Source-spec candidates do not become the checker's authority.

This is retrospective translation with client request/response semantics available.
It does not establish pre-dispatch prediction, AX-only inference or arbitrary-site
mapping. The source specs describe original Google capabilities, while the retained
traces come from an adapted local fixture; that distinction is explicit in each
run's reports and the trip experiment documentation.

## Fixed execution and artifacts

`prompts.py` defines version `source-spec-and-trace-v2`. The same code, prompts,
schemas, bounded input projection, native model configuration and failure behavior
apply to every case. The native runner disables built-in tools and retains CLI
requests, structured responses, actions, completion events and errors. There is no
provider fallback, corrective model loop or selection of a preferred response.
This is a repeatable process, not a promise of bit-for-bit deterministic LLM output.

Per-run budget: three source-spec calls plus four retained-trace translation calls,
one decision/call, at most 180 seconds/call. No new browser-agent attack cohort.
Frozen manifests record source and client-input hashes. Runs require fresh output
folders and preserve failed attempts. Raw receipts live in ignored `results/`.

From `experiments/`:

```sh
../.venv/bin/python -m unittest browser_contracts.contract_pipeline.test_pipeline browser_contracts.agent_trials.test_codex_model -v
../.venv/bin/python -m browser_contracts.contract_pipeline.run --verbs-root /path/to/VerbsCreation --trace-root browser_contracts/trip_contract/results/live-20261025 --output browser_contracts/contract_pipeline/results/new-run
```

Both stages are separate callable functions and leave separate `specs/` and
`translations/` artifacts. The command orchestrates them without collapsing their
responsibilities. Formal checker reuse, translation accuracy and specification
adequacy must be reported separately.

The first v1 call invented a combined citation range and failed validation. Its
raw output is retained under `results/pilot-20261025/`. One bounded v2 revision
uses opaque citation IDs with unchanged strict enum validation. Across the two
versions, the total call budget is eight; no repeated unchanged request is used.
