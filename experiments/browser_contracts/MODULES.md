# Execution modules

`browser_contracts` is the retained Python package name for both MCP and browser
studies. Its name does not mean that every file is a browser driver.

```text
subjects/                 Synthetic PDF backend and independent receiving sink
interfaces/
  mcp/                    Tool wrapper and MCP SDK client
  browser/                Web UI/HTTP binding and scripted UI driver
evaluation/               Shared effect checker and scoped formal model
runners/                  Original paired matrix orchestration
approval_effects/
  subjects/               Synchronous/deferred fault fixture
  policy.py               Authored invocation policy shared by the two adapters
  cases.py                Declared browser trial matrix
  interfaces/             Separate MCP and browser gates/capture boundaries
  browser/                Passive page-side observer
  evaluation/             MCP/browser report replay, baseline, identity checks
  runners/                Separate MCP and browser orchestration
  evidence/               Retained MCP and browser trials, separately identified
filebrowser/
  subjects/               Local fixture setup; upstream app is external
  mcp/                    Existing-wrapper client probes
  browser/                Browser observers; upstream UI is external
  faults/                 Authored proxies, not upstream implementation defects
  observation/            Effect-window capture and memory-mapping audit
  evaluation/             Shared endpoint/effect checks and formal models
  reports/                Report assembly, trial accounting, formal/replay tools
  tests/                  FileBrowser regression checks, separate from runners
  evidence/               Retained observations and reports
provenance/               Historical source snapshot and current replay identities
```

The task defines the allowed behavior. Interface adapters supply operation bindings;
they do not define or widen authority. Shared evaluation stays outside MCP and
browser drivers. In particular, deletion endpoint evaluation was extracted from
the MCP probe into `filebrowser/evaluation/deletion.py` so both paths use it directly.

The PDF subject no longer contains HTML/HTTP handling. Browser UI and driver code
are separate from the MCP wrapper. Approval policies and same-event assertions are
shared components; browser evaluation no longer imports the MCP experiment runner.

## Running current modules

From `experiments/`:

```sh
../.venv/bin/python -m browser_contracts.approval_effects.runners.mcp --output browser_contracts/approval_effects/results/new-mcp-run
../.venv/bin/python -m browser_contracts.approval_effects.runners.browser --output browser_contracts/approval_effects/results/new-browser-run
```

The browser runner prints local URLs and waits for actual UI interaction and saved
boundary records; see [browser procedure](approval_effects/BROWSER.md). It does not
silently substitute direct HTTP calls for browser execution.

Old Python module names, including test module names, are compatibility
entry points that resolve to the organized implementation; prefer the paths above
for new work. FileBrowser regression tests live in `filebrowser/tests/`. Browser observer/formal-model
paths retained for compatibility are symlinks to their canonical locations.
Standalone container fault proxies must use `filebrowser/faults/*.py`, not copy
only a Python compatibility shim into a container.

## Historical evidence versus current code

The source used for the retained experiments is preserved byte-for-byte as
non-executable `.snapshot` files under `provenance/pre_modularization/`.
`source-map.json` records those hashes and relocation mappings. Only byte-identical
records explicitly listed in `retained-records.json` can resolve historical source
references to these snapshots. New run manifests resolve to current implementation
files and cannot fall back to historical source.

The original reports, manifests, and verification receipts remain unchanged.
New `modular-verification.json` receipts bind a successful report replay to both
the original report/manifest and the current implementation hashes. These are
replay checks, not evidence that historical runtime trials ran on the new code.
The paper build checks the new receipts; it reports the original trial counts.

```sh
../.venv/bin/python -m browser_contracts.approval_effects.evaluation.verify --evidence browser_contracts/approval_effects/evidence/pilot
../.venv/bin/python -m browser_contracts.approval_effects.evaluation.browser_verify --evidence browser_contracts/approval_effects/evidence/browser-pilot
```

Historical FileBrowser report generators retain their original default output
paths. Use the trial registry for read/identity validation; do not regenerate
historical reports merely to refresh code hashes. A changed registered report is
rejected rather than silently being treated as the original experiment.
