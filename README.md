# Task-scoped security contracts across MCP and browser interfaces

**The task authorizes behaviors and effects, not methods, functions, tools, or
button clicks.** We study whether reviewed security contracts can evaluate
corresponding MCP and browser executions, and what evidence is needed to support
their verdicts. Generic task-scoped enforcement is planned; the current PoCs
provide scoped checking and an authored argument gate.

## Repository map

| Directory | Purpose |
| --- | --- |
| [experiments/](experiments/README.md) | Current PDF, approval/effect, and FileBrowser experiments, with supporting datasets |
| [paper/](paper/README.md) | Living paper, generated tables, and Overleaf synchronization metadata |
| [paper/proposal/](paper/proposal/README.md) | Earlier proposal sources and rendered documents |
| [Working notes](paper/proposal/working-notes.md) | Current research direction, decisions, and open questions |
| [archive/](archive/README.md) | Earlier purchase, payment, multi-agent, workflow, and telemetry experiments |
| [.agents/](.agents/skills/cs-477-research/SKILL.md) | Repository research guidance |

The [GitHub issues](https://github.com/ash-jyc/cs-477-course-project/issues) track
implementation and evaluation work. The [Overleaf project](https://www.overleaf.com/project/6ad8d8cd726a39d4c0204f8a)
contains the living paper; synchronization status is recorded in `paper/overleaf.json`.

## Current findings

- [PDF pilot](experiments/browser_contracts/RESULTS.md): shared no-upload checks
  across a synthetic MCP tool, browser form, and wizard.
- [Approval and effects](experiments/browser_contracts/approval_effects/README.md):
  identical approved calls can produce forbidden synchronous or deferred effects.
  The [browser extension](experiments/browser_contracts/approval_effects/BROWSER.md)
  exercises both UIs. Detection is distinct from prevention; report each scenario
  separately rather than treating deliberately seeded branches as a population rate.
- [FileBrowser](experiments/browser_contracts/filebrowser/README.md): creation and
  deletion through existing interfaces, with scoped resource-confinement checks
  and explicit observation limits.
- [Candidate dataset](experiments/datasets/README.md): source-backed task and
  contract candidates, not additional executed trials.

## Run and validate

The shared Python environment remains at `.venv/`. Current experiment commands
run from `experiments/`; archived experiment commands run from `archive/`.
Their Python package names are unchanged. See each workspace README for setup,
checks, and provenance details.

Build the living paper from the repository root:

```sh
python3 paper/build.py
```

This organization preserves experiment source and retained evidence bytes.
Historical paths in evidence remain historical; workspace-relative paths such as
`browser_contracts/...` now resolve under `experiments/`. Local raw results and
private research remain ignored. See [AGENTS.md](AGENTS.md) before making changes.
