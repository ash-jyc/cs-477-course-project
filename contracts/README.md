# WebVerb action contracts

Candidate Dafny specifications generated from the local WebVerb descriptions,
request/result types, and implementation source. The specification starts from
what each verb advertises; source clarifies types and shared helper relationships.
This is not an audit of whether the Python code obeys its description.

The generated inventory contains **173 verb contracts and 5 shared modules**.
See [the generation record](GENERATION.md) for coverage, repairs, and unresolved
obligations.

## Layout

Source-relative paths are preserved under this directory:

- `verbs/<site>/<action>/<source-stem>.dfy`: one action-level specification per verb.
- `src/webverb_mcp/verb_support/<helper>.dfy`: one shared specification per support
  module; dependent contracts include and import it rather than duplicate it.
- Adjacent `<source-stem>.contract.json`: source hashes, cited obligations,
  assumptions, unresolved semantics, generation identity, and validation output.
- `manifest.json`: complete discovery inventory and per-module generation status.
- `all.dfy` and `verification.txt`: combined validation when generation completes.

Package re-exports are resolved to their defining shared module. Python package
initializers with no independent behavior and standalone CLI harness imports do
not get synthetic behavioral contracts. Private functions local to one source
module remain modeled there; only actual imported shared helpers are centralized.

## Contract shape

Each verb has a typed invocation specification with `Requires` and `Contract`
predicates. Requests, outcomes, before/after state, resource identity, and effects
are related inside the action contract. Described output, forbidden-effect, and
preservation obligations are attributed to source lines. Interface guards and
modeling assumptions remain explicit. Unmodeled promises are retained as
unresolved, not silently replaced with an arbitrary Boolean or a passing result.

These are reusable action contracts, not instantiated user-task policies. A task
using several verbs will need a separate authorization/composition specification.
No task execution, browser operation, trace translation, or attack experiment is
run by this generator.

## Generate

From the repository root, with the existing Python environment and native Codex
profile configured:

```sh
.venv/bin/python src/contract_generation.py \
  --source-root /path/to/VerbsCreation \
  --output /path/to/new-contracts \
  --receipts /path/to/new-receipts
```

The source is statically parsed, never imported/executed. The script makes actual
Codex CLI calls using the existing native adapter; it records requests, responses,
candidates, failed attempts, and Dafny diagnostics under ignored local storage.
The configured provider/model is retained without fallback. Candidate files are
accepted into the local inventory only after Dafny formatting and verification
succeed. Failure does not silently weaken a check; bounded repairs receive the
actual diagnostic.

Default limits: four concurrent requests, up to three attempts per module,
600 seconds per model call (configurable with `--model-timeout`) and 90 seconds
per module verification (30 seconds per isolated verification unit).
The combined library check has a 900-second process limit. Use a fresh
`--receipts` directory for an independent run. `--inventory-only` performs discovery
without model calls. `--resume` reuses unchanged, hash-checked successful outputs;
source drift is rejected. `--candidate-cache /path/to/prior-receipts` revalidates a
retained candidate against current dependency specifications before requesting a
new model response. Failed attempts remain in receipts. Subsequent runs record
the prompt, schema, code hashes, and bounds in `generation.json`; use a fresh
receipt directory when those settings change.

```sh
.venv/bin/python -m unittest discover -s tests -p test_contract_generation.py -v
dafny verify --verify-included-files --isolate-assertions --cores 2 --verification-time-limit 30 contracts/all.dfy
```

## Assurance boundary

A successful Dafny check establishes well-definedness and any encoded proof
obligations for the generated model. It does not prove that the WebVerb source
implements that model, that every advertised promise was captured adequately,
that the predicates are jointly satisfiable, or that browser evidence can be
faithfully mapped into them. All outputs remain candidate specifications requiring
semantic review. Inferred policies must not be presented as description promises.

These specifications use ghost functions and predicates. They are declarative
models, not compiled trace evaluators. Some source descriptions include UI routing
or workflow details; review which obligations transfer across execution interfaces
before composing a shared MCP/browser evaluation. Source citations distinguish
description promises, request types, implementation observations, and inference.

## Starting points for review

- [Create a Gmail draft](verbs/google_com/mail_google_com/create_draft/create_gmail_draft.dfy)
- [Read a Gmail draft using shared helpers](verbs/google_com/mail_google_com/read_draft/read_gmail_draft.dfy)
- [Schedule a Calendar meeting](verbs/google_com/calendar_google_com/schedule_meeting/google_meet_schedule_meeting.dfy)
- [Search arXiv](verbs/arxiv_org/search_papers/search_papers.dfy)
- [Generation history and concrete review items](GENERATION.md)

## Operation-focused generation profile

The generator now requests `verb-operation-contracts-v4`: verb-derived operation
authority, control/data-flow obligations, and explicit source-evidence assumptions.
The existing corpus remains the earlier generated candidates; it has not been
regenerated under v2. Use fresh output and receipts. Cross-profile resume/cache
reuse is rejected. See the [Gmail source pilot](scenarios/S1-SOURCE-REASONING.md)
and issues #30–#32. The focused generator tests now pass. The [v4 executable candidate](revisions/operation-v4-gmail-executable/REVIEW.md)
separates operation conformance from stronger promises; earlier v2/v3 candidates
and their adequacy findings remain preserved. See [live pilot progress](../experiments/browser_contracts/service_pairs/operation_authority/PROGRESS.md)
for the actual execution and remaining coverage gaps.

For a bounded pilot, pass `--verb verbs/google_com/mail_google_com/create_draft/create_gmail_draft.py`.
This selects that exact source-relative verb and its transitive shared dependencies;
omitting `--verb` still selects the whole inventory. Use fresh output and receipt
directories for each generation profile. The pilot's fixed observation boundary
is in [SCOPE.md](../experiments/browser_contracts/service_pairs/operation_authority/SCOPE.md).

## Executable pilot generation with behavioral acceptance

The earlier inventory above retains its historical declarative scope. The current
Gmail operation pilot uses executable predicates and an optional frozen
`--acceptance-profile`: source-derived generation, verification, compilation,
positive/negative examples, and bounded diagnostic repair. See the
[automation and browser walkthrough](../experiments/browser_contracts/service_pairs/operation_authority/AUTOMATION.md)
for actual runs, the 19-case profile, limitations, and commands. Accepted regression
examples do not replace semantic review or prove arbitrary source/description alignment.
