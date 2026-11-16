# Experiment run index

Start commands from `experiments/` and use the shared `../.venv/bin/python`, unless
the linked guide says otherwise. The `browser_contracts` directory is the retained
Python package name; each study below is a separate subpackage with its own runner
and guide. Shared interfaces and evaluation code are documented in
[`browser_contracts/MODULES.md`](browser_contracts/MODULES.md).

| Study | Runner code | Guide |
| --- | --- | --- |
| AX mapping feasibility | `browser_contracts/ax_mapping/probe.py` | [AX mapping](browser_contracts/ax_mapping/README.md) |
| Live MCP/browser agent trials | `browser_contracts/agent_trials/run.py` | [Agent trials](browser_contracts/agent_trials/README.md) |
| Draft task-contract pilot | `browser_contracts/draft_contract/run.py` | [Draft contract](browser_contracts/draft_contract/README.md) |
| Trip-contract pilot | `browser_contracts/trip_contract/run.py` | [Trip contract](browser_contracts/trip_contract/README.md) |
| FileBrowser client-transfer trials | `browser_contracts/filebrowser/reports/run_client_transfer.py` | [Client transfer](browser_contracts/filebrowser/CLIENT-TRANSFER.md) |
| Approval/effect MCP and browser runs | `browser_contracts/approval_effects/runners/mcp.py`, `browser_contracts/approval_effects/runners/browser.py` | [Module map](browser_contracts/MODULES.md), [browser procedure](browser_contracts/approval_effects/BROWSER.md) |
| Synthetic PDF MCP/browser matrix | `browser_contracts/runners/pdf_matrix.py` | [PDF experiment](browser_contracts/README.md) |
| Email contract pilot | `browser_contracts/email/run.py` | [Email pilot](browser_contracts/email/README.md) |
| Service-pair operation-authority trials | `browser_contracts/service_pairs/operation_authority/run_pair.py` | [Automation guide](browser_contracts/service_pairs/operation_authority/AUTOMATION.md) |
| Contract-generation and trace pipeline | `browser_contracts/contract_pipeline/run.py` | [Pipeline](browser_contracts/contract_pipeline/README.md) |
| CLI browser privacy pilot | `browser_contracts/cli_browser/run.py` | [CLI browser](browser_contracts/cli_browser/README.md) |

Read the linked guide to distinguish live model-selected trials, scripted
calibrations, replay, and formal checks. A runner name alone does not establish
that a live-agent trial occurred. The guide records required services, credentials,
proof tools, output paths, and evidence limits.
