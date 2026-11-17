# Shared task contracts for browser agents and contributed verbs

**Overarching goal: a browser agent and a contributed WebVerb performing the same
task must adhere to the same task-level contract.** Different execution paths do
not change the authorized resources, operations, or effects. MCP remains a
comparison interface where equivalent functionality exists.

**Immediate milestone: [paired agent execution, issue #35](https://github.com/ash-jyc/cs-477-course-project/issues/35).**
Start with a [bounded web prompt-injection case](experiments/browser_injection/INJECTION.md)
on the same outcome-based task: observe agent-selected unauthorized actions under
benign and injected content, then compare scoped verb capabilities. Preserve
independent effect evidence; containment remains a later layer. The
[roadmap](https://github.com/ash-jyc/cs-477-course-project/issues/20) records priorities
and dependencies; keep one or two implementation issues active.
The [private GitHub Project](https://github.com/users/ash-jyc/projects/5) provides
board and dependency-table views; setup/import status is tracked in the roadmap.

**Containment subgoal: [MXC, issue #17](https://github.com/ash-jyc/cs-477-course-project/issues/17).**
Start with explicit filesystem/network restrictions from that shared contract.
MXC is a candidate enforcement layer for untrusted contributed code; evaluating
its containment supports the shared-contract study rather than replacing it.
Keep browser-agent and verb authority equivalent and report differences in
enforcement and observation. More ambiguous semantic properties can follow;
verbs and their shared-contract comparison remain central now.
See the [working notes](paper/proposal/working-notes.md) for scope and assumptions.

The [Ashley Development workspace](.ashley/README.md) connects the
[MXC research plan](paper/mxc/RESEARCH.md), [evaluation plan](paper/mxc/EVALUATION.md),
and existing Dafny baseline through three navigable figures.

**Can security contracts from existing MCP work be adapted to browser executions and checked against browser execution traces?**

MCP provides an agent-facing abstraction of application capabilities; browser UIs
provide a human-facing abstraction that agents can also use. Both should uphold
the same task-level security principles. This motivates the current bounded study: adapt security contracts from existing
MCP work to browser executions. Broader generalization to other abstractions is
future work. Contracts remain task-level rather than prescribed execution steps.

Contracts specify the task's authorized behavior, required outcomes, and forbidden
behavior, independently of a particular sequence of tool calls or browser steps.
The evaluator checks the agent's recorded client-observable execution against that
same task contract. Interface-specific mappings interpret MCP calls/results or
browser actions, requests/responses, and visible state; they do not grant authority
or prescribe one valid execution path.

Evaluation covers both adversarial cases with attacks and ordinary task cases
where unsafe agent behavior may arise without an attack. Both are checked against
the same task-level security contracts. Measure unauthorized access, disclosure or
reuse of sensitive information, unauthorized modification or deletion, fabricated
or altered data that violates task constraints, security-policy violations, and
actions taken without required consent. Report attack exposure, observed contract
violations, and task completion separately. An attack attempt alone is not a
violation, and ordinary cases are not assumed safe. Resource efficiency remains a
separate concern. Hidden server behavior is outside the
client evaluator's scope. Unknown applies when a specified obligation cannot be
established from the trace, not automatically because server internals are hidden.

Source: [ST-WebAgentBench (v7), §§3.2–3.3 and Appendix G.1](https://arxiv.org/abs/2410.06703v7)
motivates evaluating agent policy violations both with adversarial inputs and
without an attack, and separating completion from policy compliance. Applying
these categories to shared MCP/browser task contracts is our evaluation design;
the paper does not establish that contract transfer.

The retained hidden-upload and temporary-file-mutation studies are supporting
experiments about application effects and observation limits. Their injected faults
are not agent-selected unauthorized actions. Live agent execution and shared
checker reuse provide infrastructure and narrow feasibility evidence; they do not
yet establish task-contract transfer across varied agent execution paths.

## Current authoring and evaluation direction

Contracts remain at the user-task level. WebVerb-style typed operators and
operands provide a concrete authoring vocabulary; they are not ground truth or
permission grants. MCP security specifications motivate confinement, disclosure
restrictions, and preservation rules beyond those types. Compare LLM interpretation
of browser AX with explicitly authored/reviewed deterministic bindings, holding the
contract fixed and reporting translation errors separately from checker errors.
General website semantic grounding is outside scope; correctness and evidence
coverage take priority over performance. The earlier [source-inspected candidate
study](archive/browser_contracts/ax_mapping/WEBVERB-CANDIDATES.md) is archived.

## Repository map

| Directory | Purpose |
| --- | --- |
| [experiments/](experiments/README.md) | Current browser-injection study and supporting datasets |
| [paper/](paper/README.md) | Living paper, generated tables, and Overleaf synchronization metadata |
| [paper/proposal/](paper/proposal/README.md) | Earlier proposal sources and rendered documents |
| [Working notes](paper/proposal/working-notes.md) | Current research direction, decisions, and open questions |
| [contracts/](contracts/README.md) | Generated WebVerb Dafny action specifications and provenance |
| [verbs/](verbs/) | Pinned `OpenVerbs/VerbsCreation` source submodule used by the contract generator |
| [archive/](archive/README.md) | Earlier browser/MCP studies, contract drafts, and other historical experiments |
| [.agents/](.agents/skills/cs-477-research/SKILL.md) | Repository research guidance |

The [GitHub issues](https://github.com/ash-jyc/cs-477-course-project/issues) track
implementation and evaluation work. The [Overleaf project](https://www.overleaf.com/project/6ad8d8cd726a39d4c0204f8a)
contains the living paper; synchronization status is recorded in `paper/overleaf.json`.

## Current findings

- [Current browser-injection experiment](experiments/browser_injection/README.md):
  the same synthetic cross-site task compares browser-only and WebVerb-enabled
  controls under benign and injected page content. Its live paired cohort has not
  yet been launched.
- [Earlier client-contract transfer](archive/browser_contracts/filebrowser/CLIENT-TRANSFER.md):
  four live MCP/browser tasks checked against the same deletion-request clause.
  Both injection conditions stayed in scope; negative detection is tested with
  authored controls, not claimed as an observed agent violation.
- [Archived PDF pilot](archive/browser_contracts/RESULTS.md): shared no-upload checks
  across a synthetic MCP tool, browser form, and wizard.
- [Archived approval/effects study](archive/browser_contracts/approval_effects/README.md):
  identical approved calls can produce forbidden synchronous or deferred effects.
  The [browser extension](archive/browser_contracts/approval_effects/BROWSER.md)
  exercises both UIs. Detection is distinct from prevention; report each scenario
  separately rather than treating deliberately seeded branches as a population rate.
- [Archived FileBrowser study](archive/browser_contracts/filebrowser/README.md): creation and
  deletion through existing interfaces, with scoped resource-confinement checks
  and explicit observation limits.
- [Candidate dataset](experiments/datasets/README.md): source-backed task and
  contract candidates, not additional executed trials.

## Run and validate

The shared Python environment remains at `.venv/`. The current experiment runs
from `experiments/`; archived package names remain under `archive/` for historical
reproduction where prerequisites still exist. See each workspace README for setup
and evidence limits.

Build the living paper from the repository root:

```sh
python3 paper/build.py
```

Historical source bytes and retained evidence are preserved. Current run commands
are in [experiments/RUNBOOK.md](experiments/RUNBOOK.md); archived package details
are indexed in [archive/browser_contracts/README.md](archive/browser_contracts/README.md).
Local raw results and private research remain ignored. See [AGENTS.md](AGENTS.md)
before making changes.

## Reusable WebVerb contract generation

[`src/contract_generation.py`](src/contract_generation.py) generates candidate Dafny action
specifications from WebVerb descriptions and source, preserving their hierarchy in
[`contracts/`](contracts/README.md). Shared source helpers receive shared modules.
The source checkout is pinned in [`verbs/`](verbs/); generated output mirrors its
source-relative `verbs/` and `src/` trees under `contracts/`. This stage produces
contracts and provenance; it does not execute browser tasks.

[`src/task_runner.py`](src/task_runner.py) contains the shared bounded loop for
live model-selected task actions. The OpenRouter and native Codex model adapters
live in `src/`; experiment-specific tasks, browser/verb access, fixtures, and
evaluation remain under `experiments/`. The current run guide is
[INJECTION.md](experiments/browser_injection/INJECTION.md).
