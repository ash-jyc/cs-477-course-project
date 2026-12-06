# Historical Experiments & Retired Artifacts

These directories retain earlier research directions, pilots, and superseded prototypes. Their
code and findings do not represent the active locked-down E2E pipeline in
[`experiments/kc-tax-draft/`](../experiments/kc-tax-draft/README.md).

## Recently Archived (December 2, 2026 Lock-Down)

| Directory | Superseded Scope |
| --- | --- |
| [`overleaf_upload/`](overleaf_upload/) | Overleaf upload task with MXC-named projects, explicit `"do not..."` prohibitions, Overleaf adapter, and Overleaf auth tests. |
| [`overleaf_footprint_layer2/`](overleaf_footprint_layer2/) | Per-URL / socket.io footprint-matching Layer 2 checker (`EffectCheck.dfy`, `TaskProps.dfy`, `effects.py`, `patterns.py`, `label.py`, `taskproof.py`, `footprints.py`, and its tests). |
| [`kc_tax_draft_footprints/`](kc_tax_draft_footprints/) | Pre-lockdown `kc-tax-draft` `scope.json`, `scope.proposal.json`, `KcTaxDraftTask.dfy`, and footprint capture data. |
| [`paper_historical/`](paper_historical/) | Historical `paper/mxc/`, `paper/draft/` (Dec 1 Overleaf paper draft), and Nov 15 FileBrowser/MCP paper artifacts (`nov15_paper/`). |
| [`specs_001_mxc_semantic_pipeline/`](specs_001_mxc_semantic_pipeline/) | Nov 29 spec-kit planning documents (`specs/001-mxc-semantic-pipeline/`). |
| [`notes/`](notes/) | `UNINTENDED_EFFECTS.md` decoy/containment running log from Dec 2 pre-cleanup runs. |

## Earlier Archived Pilots & Experiments

| Directory | Historical Scope |
| --- | --- |
| [`handwritten_scope/`](handwritten_scope/README.md) | Early hand-written Overleaf Layer 2 scope (`scope.json`) before model-proposed plans. |
| [`old_layer2_gate/`](old_layer2_gate/README.md) | Retired `contracts.py` / `generator.py` Layer 2 gate prototype. |
| [`overleaf_broker_pilot/`](overleaf_broker_pilot/README.md) | Retired per-call Overleaf HTTP broker pilot. |
| [`mxc_synthetic_pilot/`](mxc_synthetic_pilot/RESULTS.md) | Nov 24 synthetic MXC Seatbelt pilot (`smoke`, `gate`, `verb`). |
| [`browser_injection/`](browser_injection/README.md) | Backlogged paired browser-only vs. WebVerb prompt-injection study (#33–#36). |
| [`datasets/`](datasets/README.md) | Backlogged source-backed MCP task and contract candidates. |
| [`generated_contracts/`](generated_contracts/README.md) | Backlogged generated WebVerb Dafny action specifications (`prompt.md` + provenance). |
| [`legacy_src/`](legacy_src/contract_generation.py) | Legacy contract generator (`contract_generation.py`), `codex_agent.py`, `task_runner.py`, and generator tests. |
| [`purchase/`](purchase/README.md) | AG2 purchase demo and Dafny ledger. |
| [`merchant_mcp/`](merchant_mcp/README.md) | Merchant/payment MCP workflows. |
| [`mcp_telemetry/`](mcp_telemetry/README.md) | Source-backed MCP telemetry pilot. |
| [`personal_workflows/`](personal_workflows/README.md) | Multi-agent personal-assistant contracts. |
| [`race_workflows/`](race_workflows/README.md) | Scheduled concurrent workflows. |
| [`workflows/`](workflows/README.md) | Stateful benchmark-derived workflows. |
| [`muse_experiments/`](muse_experiments/README.md) | Synthetic browser workflow exploration. |
| [`tau_experiments/`](tau_experiments/README.md) | Adapted benchmark tasks and harness. |
| [`browser_contracts/`](browser_contracts/README.md) | Earlier browser/MCP contract pilots, code, and retained evidence. |
| [`contracts/`](contracts/README.md) | Superseded Gmail contract revisions and task-authority prototypes. |
| `assets/` | Earlier repository artwork. |

The earlier proposal remains in [`paper/proposal/`](../paper/proposal/README.md).

## Reproducing Earlier Archived Packages

Several older packages inside `archive/` (such as `purchase/`, `personal_workflows/`, etc.) expect
`archive/` as the working directory and `../.venv/bin/python` as the interpreter; see the README inside
each archived directory for its dependencies and historical assumptions. Archival preserves historical
runs and provenance without implying current active support.
