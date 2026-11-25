# Archived browser-contract experiments

This directory retains the earlier browser/MCP contract experiments, source,
tests, and evidence. They are research history and calibration material; the
active experiment is the [MXC containment pilot](../../experiments/mxc/README.md),
while the paired browser-agent study in [browser injection](../browser_injection/README.md)
is backlogged.
The shared WebVerb specification generator and its retained corpus remain
in [`src/contract_generation.py`](../../src/contract_generation.py) and
[`archive/generated_contracts/`](../generated_contracts/README.md).

## What was in this package

| Directory | Original purpose |
| --- | --- |
| `approval_effects/` | Synthetic PDF conversion with approved-call, hidden-upload, and deferred-effect controls |
| `agent_trials/` | Live-model email/PDF MCP and browser trials with Dafny trace checking |
| `ax_mapping/` | Browser accessibility-tree to WebVerb mapping pilots |
| `cli_browser/` | Browser privacy pilot using a CLI-controlled environment |
| `contract_pipeline/` | Earlier contract-generation and validation pipeline |
| `draft_contract/`, `trip_contract/`, `email/` | Task-specific contract prototypes and pilot runners |
| `filebrowser/` | FileBrowser resource-confinement, transfer, and observation studies |
| `service_pairs/` | MCP/service comparisons, including operation-authority generation pilots |
| `evidence/`, `results/`, `provenance/` | Retained run records, source identities, and replay evidence |
| `interfaces/`, `subjects/`, `evaluation/`, `runners/` | Shared fixture, interface, checker, and orchestration code for the PDF pilot |

The original synthetic-PDF guide is retained as [`PDF-PILOT.md`](PDF-PILOT.md).

The former root-level Python files (`app.py`, `checker.py`, `mcp_demo.py`,
`paths.py`, `run.py`, and the root tests) were compatibility entry points and
shared PDF-pilot modules. `MODULES.md`, each study README, and adjacent manifests
describe the original division of responsibility and evidence limits.

The reusable model adapters now live at the repository source root:
[`src/openrouter_agent.py`](../../src/openrouter_agent.py) makes one live
OpenRouter tool-call decision at a time, while
[`src/codex_agent.py`](../../src/codex_agent.py) provides structured decisions
through the native Codex CLI. [`src/task_runner.py`](../../src/task_runner.py)
executes selected actions through an experiment-supplied tool adapter.

## Running archived code

These experiments are not current run targets. Their original source and evidence
are retained for review; commands in their guides may depend on older environments,
services, or package layouts. Do not treat an archived calibration or seeded-fault
result as evidence for the current prompt-injection question.
