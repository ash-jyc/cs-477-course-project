# Current experiments

These experiments study task-scoped behavioral requirements across MCP and browser
execution. Allowing an invocation does not authorize all of its downstream effects.

| Experiment | Question | Evidence/status |
| --- | --- | --- |
| [Existing verb across sites](browser_contracts/cross_site/README.md) | Can an existing WebVerb and ordinary browser actions share an outcome-based task contract? | Pinned upstream search implementation, synthetic sites and scripted fault controls |
| [PDF conversion](browser_contracts/README.md) | Can a shared no-upload check evaluate MCP and two browser UIs? | Initial synthetic pilot and scoped Dafny model |
| [Approval/effects](browser_contracts/approval_effects/README.md) | Can permitted calls cause hidden or deferred forbidden effects? | Three MCP conversions and one blocked control |
| [Browser approval/effects](browser_contracts/approval_effects/BROWSER.md) | Does the same checker work through native form/wizard interactions? | Six browser conversions and one blocked control |
| [FileBrowser](browser_contracts/filebrowser/README.md) | Can existing-interface operations be checked for resource confinement? | Creation/deletion studies; incomplete observation remains explicit |
| [Source dataset](datasets/README.md) | Which source-backed tasks and contracts are candidates for additional pairs? | Metadata/source validation, not upstream execution results |

Generic task-scoped enforcement remains planned. Current argument rejection,
functional task completion, effect detection, and coverage uncertainty are separate
outcomes. Controlled fault branches do not estimate real-world violation rates.

## Working directory and environment

From the repository root:

```sh
cd experiments
```

Run all commands in the experiment guides from this directory, unless a guide
explicitly says otherwise. Python package names remain `browser_contracts` and
`datasets`; the existing shared environment is `../.venv/`.

Install the pinned experiment dependencies if needed:

```sh
uv pip install --python ../.venv/bin/python -r browser_contracts/requirements.txt
```

Focused approval/effect checks and retained-evidence replay:

```sh
../.venv/bin/python -m unittest browser_contracts.test_contracts browser_contracts.approval_effects.test_effects browser_contracts.approval_effects.test_browser -q
../.venv/bin/python -m browser_contracts.approval_effects.verify --evidence browser_contracts/approval_effects/evidence/pilot
../.venv/bin/python -m browser_contracts.approval_effects.browser_verify --evidence browser_contracts/approval_effects/evidence/browser-pilot
```

FileBrowser tests and optional deployment/formal prerequisites are documented in
its guides. No live service or independent agent run is implied by offline checks.

## Evidence and relocation

Experiment source, formal models, and evidence moved together without changing
bytes. Relative imports, package names, and manifest source hashes remain intact.
The paper builder runs validation from this workspace. Historical absolute paths
inside retained records are provenance, not current setup instructions.

Keep small sanitized evidence beside its experiment. Additional `results/` runs
remain ignored. Candidate dataset sources retain their existing license and
provenance handling. Current research notes live in
[paper/proposal/working-notes.md](../paper/proposal/working-notes.md).
