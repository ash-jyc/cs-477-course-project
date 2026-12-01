# Living research paper

**Current draft:** [`draft/`](draft/) (`draft/main.tex`, WebVerb vs. browser-use paper; the files below are the older paper).

> **Current priority — November 23, 2026:** [MXC containment and semantic restrictions](mxc/RESEARCH.md).
> Paper expansion and the earlier milestones below are backlog. This paper and
> its rendered artifacts retain the earlier study scope; no new MXC results or
> remote publication are implied by the repository cleanup.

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

[LaTeX source](main.tex) · [Sync record](overleaf.json). Earlier rendered proposal artifacts retain their historical scope.

> **Sync state — November 27, 2026:** the Overleaf project still matches
> `remote_commit` in `overleaf.json`; `main.tex`, `references.bib` and
> `generated/results.tex` are byte-identical locally. Only
> `generated/evidence.json` differs: the `archive/` path prefix from the repository
> reorganization, plus two refreshed replay receipts. Archiving more code into
> `browser_contracts/` had staled the approval-effects receipts, which hash the
> whole package; rerunning both deterministic replays reproduced the retained
> reports exactly and rewrote the receipts. `python3 paper/build.py` passes again.
> The paper contains no MXC or Overleaf-target results.

## Current authoring and evaluation direction

Contracts remain at the user-task level. WebVerb-style typed operators and
operands provide a concrete authoring vocabulary; they are not ground truth or
permission grants. MCP security specifications motivate confinement, disclosure
restrictions, and preservation rules beyond those types. Compare LLM interpretation
of browser AX with explicitly authored/reviewed deterministic bindings, holding the
contract fixed and reporting translation errors separately from checker errors.
General website semantic grounding is outside scope; correctness and evidence
coverage take priority over performance. See the [source-inspected candidates](../archive/browser_contracts/ax_mapping/WEBVERB-CANDIDATES.md).

## Build and update

From the repository root, with Tectonic installed:

```sh
python3 paper/build.py
```

This generates the pilot, cumulative FileBrowser, MCP approval/effect, and browser approval/effect tables from retained reports,
validates the reviewed FileBrowser trial registry and source/evidence hashes, records evidence
hashes, compiles `paper/build/main.pdf`, and packages `paper/build/overleaf-import.zip`.
Use `--sources-only` to generate the upload bundle without a local TeX installation.
The bundle contains no upstream source code or credentials. It imports into Overleaf
with `main.tex` as the main document and standard pdfLaTeX compilation.

After each meaningful PoC:

1. Preserve commands, versions, source identity, observations, and independent
   ground truth beside the experiment. Record negative and unresolved results too.
2. Update methods, results, and limitations together. Preserve the approved abstract
   verbatim unless the user explicitly requests revising it. Check that the
   new finding advances the pinned question. Do not count tests as independent
   experimental trials or seeded faults as naturally occurring vulnerabilities.
3. Regenerate the paper and inspect the changed table/text and compiled PDF.
4. Sync through the Overleaf Git remote, not the browser editor. Clone the project
   once, then fetch and inspect it before each update. Reconcile any remote edits
   with this local draft. Copy the four generated bundle files into the clone,
   inspect the diff, commit, and push. Fetch again and compare hashes before
   updating `overleaf.json`. A successful push verifies source transfer, not an
   Overleaf compile; record compile status only when it is actually checked.

The Overleaf project uses its Git remote at
`https://git.overleaf.com/6ad8d8cd726a39d4c0204f8a`. Keep the clone outside this
repository and do not store credentials here. There is no background sync service.
If synchronization or remote verification is unavailable, record that state and
continue local research without claiming the paper is synced.

## Next evidence milestones

| Milestone | Question it resolves | Evidence to add |
| --- | --- | --- |
| Existing operation pair (issue #3) | What makes the existing operations and task authority equivalent? | Pinned deployment, existing UI and MCP paths, inputs/authority/default/effect comparison |
| Paired source-backed run (#4–5) | What interface and backend evidence supports each verdict? | Raw boundary observations, normalized evidence, independent outcome, unknown handling |
| UI variation and baseline (#6–7) | What is reused beyond equally informed assertions? | Property/mapping/driver edits, coverage, false alarms, missed violations, unresolved cases |
| Browser-agent trials (#7) | How does actual agent behavior affect binding and coverage? | Separate agent task success from operation conformance and task security |

An upstream MCP run without an existing browser counterpart can be useful intermediate
evidence, but cannot close the first milestone. Keep the ongoing goal active while
these empirical questions remain unresolved.

## Repository organization

Current experiments live in `../experiments/`. The paper
builder replays retained browser/MCP evidence from `../archive/` (including
archived datasets under `../archive/datasets/`). The earlier proposal is
in [proposal/](proposal/README.md), with current research notes in
[working-notes.md](proposal/working-notes.md).

The paper builder validates retained source identities and trial evidence from
the archived browser/MCP studies. Their source, results, and module map are
preserved in [`archive/browser_contracts/`](../archive/browser_contracts/README.md).
The builder writes repository-relative evidence hashes to `generated/evidence.json`.
