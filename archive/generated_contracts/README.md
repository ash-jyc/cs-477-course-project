# Generated WebVerb action contracts

> **November 23, 2026:** broad contract generation is backlog. This corpus remains
> supporting material for [MXC containment and semantic enforcement](../../paper/mxc/RESEARCH.md);
> generated specifications are not evidence that either layer is implemented.

`archive/generated_contracts/` is the checked-in output of the source-to-Dafny generator in
[`archive/legacy_src/contract_generation.py`](../legacy_src/contract_generation.py). The generator reads
WebVerb descriptions, request/result types, implementation source, and shared
helpers; its active instructions are in [`prompt.md`](prompt.md).
It writes reusable action-level Dafny specifications. It does not run verbs, browser
tasks, or execution-trace experiments.

The source checkout is the [`verbs/`](../../verbs/) Git submodule, pinned to
`78b1945a698297a49e35d97553325126acb17931` from `OpenVerbs/VerbsCreation`.
Initialize it after cloning with `git submodule update --init --recursive`.
Generated files follow the source-relative tree: for example,
`verbs/<site>/<action>/<source>.py` maps to
`archive/generated_contracts/verbs/<site>/<action>/<source>.dfy`, while shared helpers under
`src/` map to `archive/generated_contracts/src/`. This keeps each generated contract beside the
same relative path in the source scaffold without copying verb implementations
into `archive/generated_contracts/`.

The retained catalog contains **173 verb contracts and 5 shared modules**. These
are candidate specifications requiring semantic review; a successful Dafny check
does not prove that a specification captures the intended behavior or that the
Python implementation conforms to it. The current corpus has not been regenerated
under the latest operation-focused prompt. The pinned source submodule currently
contains 160 verbs and two helpers; 13 verb and three helper inputs in the retained
catalog are absent from that pinned commit. The full source coverage gap is
recorded in [`GENERATION.md`](GENERATION.md).

## Contents

| Path | Purpose |
| --- | --- |
| `verbs/<site>/<action>/<source-stem>.dfy` | One candidate action specification per WebVerb source |
| `verbs/.../*.contract.json` | Source hashes, cited obligations, assumptions, unresolved semantics, and generation metadata |
| `src/webverb_mcp/verb_support/*.dfy` | Shared-helper specifications imported by dependent verb contracts |
| `manifest.json` | Source-relative inventory and per-module generation status |
| `all.dfy`, `verification.txt` | Combined Dafny validation input and retained verifier output |
| `generation-prompt.txt`, `generation-schema.json`, `generation-provenance.json` | Prompt, output schema, and identity for the retained generation run |
| `generation-history/` | Earlier prompt versions and their index |
| `GENERATION.md` | Scope, provenance, validation record, and known specification gaps |

These generated action contracts are not instantiated task policies. Older Gmail
revisions and the hand-authored S1 authority prototype are archived in
[`archive/contracts/`](../contracts/README.md). The supporting operation-
authority pilot is in [`archive/browser_contracts/service_pairs/`](../browser_contracts/service_pairs/);
the active runtime containment experiment is in [`experiments/mxc/`](../../experiments/mxc/README.md)
(while [`archive/browser_injection/`](../browser_injection/README.md) is backlogged).

## Generate

From the repository root, using the configured native Codex profile and the
existing Python environment:

```sh
.venv/bin/python archive/legacy_src/contract_generation.py \
  --source-root ./verbs \
  --output /path/to/new-contracts \
  --receipts /path/to/new-receipts
```

The source is parsed statically and never imported or executed. Generation makes
native Codex CLI calls and records requests, responses, candidates, failures, and
Dafny diagnostics in the selected receipts directory. The provider is not silently
substituted. See [`GENERATION.md`](GENERATION.md) for bounds, validation, and
assurance limitations.
