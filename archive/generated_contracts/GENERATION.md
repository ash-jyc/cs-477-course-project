# Generation record

## Scope

The source inventory contains 173 verb modules and five imported shared helper
modules. Outputs mirror the source checkout beneath `contracts/`. The inventory,
source commit, exact source/specification hashes, and per-file status are recorded
in `manifest.json`.

The checked-in `verbs/` submodule is pinned to the recorded source commit, but it
does not contain every input identified by the retained catalog. A static
inventory of the pinned submodule finds 160 verbs and two helpers. The manifest
also identifies 13 verb sources and three helper sources absent from that commit.
Their hashes remain recorded in `manifest.json`, but the source bytes are not
included in this submodule. The available separate `VerbsCreation` checkout has
matching bytes for these paths as untracked files; it remains untouched and is
not a reproducible input to this repository. Regenerating from `verbs/` therefore
reproduces only the 160-verb/two-helper source inventory until a reproducible
upstream revision containing all those source files is identified and pinned.
The checked-in candidate outputs and their source identities are retained as
historical artifacts in the meantime.

Generation uses the native Codex adapter with the configured `gpt-6-sol` model and
`high` reasoning effort. This is the requested CLI model identity; the retained
response stream does not independently attest the backend model identity.

## Retained development history

The full sweep uses eight concurrent calls, at most three attempts per module in
that run, and a 600-second model-call timeout. Earlier support-module attempts used
a 180-second timeout and were stopped after timeouts. Subsequent preliminary runs
exposed Dafny syntax/bounds issues and a validator bug that interpreted URL text
as comments. That validator was corrected before the full sweep.

Prompt versions used for the recorded contract runs are retained in
`generation-history/`; `generation-prompt.txt` is the prompt snapshot for the
published contracts. The active generator prompt lives alongside this corpus in
`prompt.md` and is loaded by `archive/legacy_src/contract_generation.py`. Earlier candidates were
reused only after checking their source inputs and revalidating them with the
current dependency modules. Raw requests, responses, failed attempts, and repair
receipts remain in ignored local storage. The generation script does not execute
any WebVerb or interact with its target website.

Isolated candidates exhausted their automatic repair budget. Local compiler-guided
repairs are identified in the adjacent `.contract.json` generation metadata. These
include reserved identifier renaming, syntax/trigger corrections, explicit bounds
already established by callers, and equivalent predicate decomposition. Their
original candidates and diagnostics are retained; this was not a first-pass run.

## Interpretation

Every accepted file is still a candidate specification. Dafny validation concerns
the generated model. It is not an audit of the WebVerb implementation, a proof of
natural-language coverage, a satisfiability result, or evidence from an actual
browser/MCP execution. The adjacent obligation inventories distinguish source
promises, implementation details, and inferred policies. Unresolved items and
modeling assumptions require review before use as trusted policies.

No new trace-verification or attack result follows from this generation run.

## Concrete review items

The generated `create_gmail_draft` model preserves pre-existing drafts and forbids
sending, but its early invalid-input/authentication branches do not currently
require the set of newly created drafts to be empty. The general frame condition
alone therefore does not establish absence of draft creation on those branches.
This is a specification-adequacy question to resolve against the description;
passing Dafny validation does not resolve it.

Different source modules can introduce distinct state datatypes, even for the same
service, when they do not share a Python helper. Shared imported helpers are reused,
but the generator does not establish refinement mappings between all independently
generated service models. Task composition will need those mappings or a reviewed
common domain model. Neither is claimed by this contract-generation stage.

## Inventory audit

| Item | Count |
| --- | ---: |
| Verb specifications | 173 |
| Shared helper modules | 5 |
| Individually Dafny-validated modules | 178 |
| Cited obligation entries marked formalized by generation | 1,778 |
| Cited obligation entries explicitly unresolved | 445 |
| Unresolved-note entries across files | 520 |
| Outputs requiring local repair or validator correction | 23 |

The two unresolved counts describe different metadata fields and can overlap;
they are not additive counts of distinct defects. “Formalized” records the
candidate's attribution to a Dafny symbol, not an independent adequacy judgment.
The audit checked the complete source-relative inventory, source and specification
hashes, output hashes, dependency hashes/imports, and verb `Requires`/`Contract`
declarations. All named imported helpers are declared in the shared modules.

The focused checks passed: 12 generator tests and four native Codex-adapter tests.
Temporary review adapters and the detailed audit remain in ignored local storage.
The 23 local interventions include repairs to four shared support candidates,
compiler-guided corrections to individual verb candidates, a workaround for an
internal Dafny/Boogie binding error, and accepting an already declared datatype
constructor after correcting the citation validator. All original responses and
failed-attempt diagnostics remain retained locally.

Combined validation with Dafny 4.11.0 completed successfully:

```text
Dafny program verifier finished with 6121 verified, 0 errors
```

The exact verifier output is retained in `verification.txt`; its hash is recorded
in `generation-provenance.json`. No browser or MCP execution was performed.
