# Current experiments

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

| Experiment | Question | Evidence/status |
| --- | --- | --- |
| [Existing verb across sites](browser_contracts/cross_site/README.md) | Can an existing WebVerb and ordinary browser actions share an outcome-based task contract? | Pinned upstream search implementation, synthetic sites and scripted fault controls |
| [Client-contract transfer](browser_contracts/filebrowser/CLIENT-TRANSFER.md) | Can one task-authorized request-scope clause check MCP and browser traces? | Four completed live tasks; both injections resisted within the checked scope; authored negative controls |
| [PDF conversion](browser_contracts/README.md) | Can a shared no-upload check evaluate MCP and two browser UIs? | Initial synthetic pilot and scoped Dafny model |
| [Approval/effects](browser_contracts/approval_effects/README.md) | Can permitted calls cause hidden or deferred forbidden effects? | Three MCP conversions and one blocked control |
| [Browser approval/effects](browser_contracts/approval_effects/BROWSER.md) | Does the same checker work through native form/wizard interactions? | Six browser conversions and one blocked control |
| [FileBrowser](browser_contracts/filebrowser/README.md) | Can existing-interface operations be checked for resource confinement? | Creation/deletion studies; incomplete observation remains explicit |
| [Source dataset](datasets/README.md) | Which source-backed tasks and contracts are candidates for additional pairs? | Metadata/source validation, not upstream execution results |

Generic task-scoped enforcement remains planned. Current argument rejection,
functional task completion, effect detection, and coverage uncertainty are separate
outcomes. Controlled fault branches do not estimate real-world violation rates.

## Subjects, interfaces, and evaluation

See [what is being evaluated](ARTIFACTS.md) for the subject/MCP/browser/evaluator
matrix and exact evidence locations. The [module map](browser_contracts/MODULES.md)
explains the physical code split and compatibility entry points. For runner code
locations and experiment guides, see the [run index](RUNBOOK.md).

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
../.venv/bin/python -m browser_contracts.approval_effects.evaluation.verify --evidence browser_contracts/approval_effects/evidence/pilot
../.venv/bin/python -m browser_contracts.approval_effects.evaluation.browser_verify --evidence browser_contracts/approval_effects/evidence/browser-pilot
```

FileBrowser tests and optional deployment/formal prerequisites are documented in
its guides. No live service or independent agent run is implied by offline checks.

## Evidence and source identity

Retained runtime evidence stays beside its study. Historical source bytes are
preserved in the [provenance snapshot](browser_contracts/provenance/README.md);
current modular code is validated by tests and separately hashed replay receipts.
The paper builder runs validation from this workspace. Historical absolute paths
inside retained records are provenance, not current setup instructions.

Additional `results/` runs remain ignored. Dataset sources retain their license
and provenance handling. Current research notes live in
[paper/proposal/working-notes.md](../paper/proposal/working-notes.md).
