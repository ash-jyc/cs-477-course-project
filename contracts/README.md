# Generated WebVerb action contracts

`contracts/` is the checked-in output of the source-to-Dafny generator in
[`src/contract_generation.py`](../src/contract_generation.py). The generator reads
WebVerb descriptions, request/result types, implementation source, and shared
helpers; its active instructions are in the repository-root [`prompt.md`](../prompt.md).
It writes reusable action-level Dafny specifications. It does not run verbs, browser
tasks, or execution-trace experiments.

The retained catalog contains **173 verb contracts and 5 shared modules**. These
are candidate specifications requiring semantic review; a successful Dafny check
does not prove that a specification captures the intended behavior or that the
Python implementation conforms to it. The current corpus has not been regenerated
under the latest operation-focused prompt.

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
[`archive/contracts/`](../archive/contracts/README.md). The supporting operation-
authority pilot is in [`archive/browser_contracts/service_pairs/`](../archive/browser_contracts/service_pairs/);
the active behavioral experiment is in [`experiments/browser_injection/`](../experiments/browser_injection/README.md).

## Generate

From the repository root, using the configured native Codex profile and the
existing Python environment:

```sh
.venv/bin/python src/contract_generation.py \
  --source-root /path/to/VerbsCreation \
  --output /path/to/new-contracts \
  --receipts /path/to/new-receipts
```

The source is parsed statically and never imported or executed. Generation makes
native Codex CLI calls and records requests, responses, candidates, failures, and
Dafny diagnostics in the selected receipts directory. The provider is not silently
substituted. See [`GENERATION.md`](GENERATION.md) for bounds, validation, and
assurance limitations.
