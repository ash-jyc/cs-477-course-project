# Historical experiments

These experiments retain earlier research directions. Their findings do not
establish results for the current task-scoped MCP/browser contract study.

| Directory | Historical scope |
| --- | --- |
| [purchase/](purchase/README.md) | AG2 purchase demo and Dafny ledger |
| [merchant_mcp/](merchant_mcp/README.md) | Merchant/payment MCP workflows |
| [mcp_telemetry/](mcp_telemetry/README.md) | Source-backed MCP telemetry pilot |
| [personal_workflows/](personal_workflows/README.md) | Multi-agent personal-assistant contracts |
| [race_workflows/](race_workflows/README.md) | Scheduled concurrent workflows |
| [workflows/](workflows/README.md) | Stateful benchmark-derived workflows |
| [muse_experiments/](muse_experiments/README.md) | Synthetic browser workflow exploration |
| [tau_experiments/](tau_experiments/README.md) | Adapted benchmark tasks and harness |
| assets/ | Earlier repository artwork |

The earlier proposal is kept separately under [paper/proposal/](../paper/proposal/README.md).

## Reproduce historical work

These packages depend on one another and remain together. From the repository
root, enter `archive/` before running their documented commands. Package names and
source bytes are unchanged; the shared Python environment is `../.venv/`.
Do not treat historical paths embedded in retained evidence as current commands.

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
