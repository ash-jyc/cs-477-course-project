# Historical experiments

These experiments retain earlier research directions. Their findings do not
establish results for the active MXC containment and semantic-enforcement pilot.

| Directory | Historical / Backlogged scope |
| --- | --- |
| [browser_injection/](browser_injection/README.md) | Backlogged paired browser-only vs. WebVerb-enabled prompt-injection study (#33–#36) |
| [datasets/](datasets/README.md) | Backlogged source-backed MCP task and contract candidates |
| [generated_contracts/](generated_contracts/README.md) | Backlogged generated WebVerb Dafny action specifications (`prompt.md` + provenance) |
| [legacy_src/](legacy_src/contract_generation.py) | Legacy contract generator (`contract_generation.py`), `codex_agent.py`, `task_runner.py`, and generator tests (`openrouter_agent.py` removed) |
| [purchase/](purchase/README.md) | AG2 purchase demo and Dafny ledger |
| [merchant_mcp/](merchant_mcp/README.md) | Merchant/payment MCP workflows |
| [mcp_telemetry/](mcp_telemetry/README.md) | Source-backed MCP telemetry pilot |
| [personal_workflows/](personal_workflows/README.md) | Multi-agent personal-assistant contracts |
| [race_workflows/](race_workflows/README.md) | Scheduled concurrent workflows |
| [workflows/](workflows/README.md) | Stateful benchmark-derived workflows |
| [muse_experiments/](muse_experiments/README.md) | Synthetic browser workflow exploration |
| [tau_experiments/](tau_experiments/README.md) | Adapted benchmark tasks and harness |
| [browser_contracts/](browser_contracts/README.md) | Earlier browser/MCP contract pilots, code, and retained evidence |
| [contracts/](contracts/README.md) | Superseded Gmail contract revisions and task-authority prototypes |
| assets/ | Earlier repository artwork |

The earlier proposal is kept separately under [paper/proposal/](../paper/proposal/README.md).

## Reproduce historical work

These packages depend on one another and remain together. From the repository
root, enter `archive/` before running documented commands for packages that remain
runnable. Several browser-contract trials are now historical records only; their
new archive guide states that their original dependencies and package layouts may
no longer be available. Historical paths embedded in evidence are provenance, not
current commands. The shared Python environment is `../.venv/`.

```sh
cd archive
uv pip install --python ../.venv/bin/python -r purchase/requirements.txt
../.venv/bin/python -m unittest purchase.test_agents personal_workflows.test_world \
  personal_workflows.test_verification race_workflows.test_race \
  workflows.test_workflows tau_experiments.test_harness muse_experiments.test_server \
  merchant_mcp.test_mcp -q
```

Individual experiments have additional dependencies and live-service prerequisites.
Local results, caches, downloaded upstream code, and dependencies were preserved;
their ignore rules still apply. Archival does not delete or rerun experiments.
