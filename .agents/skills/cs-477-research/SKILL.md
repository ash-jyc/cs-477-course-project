---
name: cs-477-research
description: Develop and evaluate MXC-backed contributed WebVerb execution with resource containment and task-level semantic restrictions in cs-477-course-project. Keep other research tracks backlogged unless explicitly reactivated; unrelated projects and routine Git operations do not need this workflow.
---

# CS 477 research

## Current focus — November 23, 2026

**Can a useful contributed WebVerb run under both reviewed resource limits and a
bounded task-level semantic restriction without unrestricted host/browser access?**

The user prioritized MXC and backlogged other experiments. Issue #17 is the sole
active implementation issue; #20 is the roadmap. Keep paired browser-agent/MCP
studies, RedTeamCUA/privacy cohorts, broad contract generation/source analysis,
paper expansion and verifier comparisons in backlog unless explicitly reactivated.
Reuse relevant fixtures and evidence without making their full studies prerequisites.

One task authority defines both layers: an MXC containment policy for resource
access and a semantic contract for operations, account/object scope, arguments,
forbidden effects and required outcomes. The host owns policy decisions. Untrusted
contributed code cannot grant itself broader authority. MXC is runtime protection,
not just a testing harness; include code loading/imports and descendants.

Start with one verb/task, one supported backend and one semantic restriction.
Pin source, SDK, schema and OS; inspect supported controls. A proposed trusted
browser controller must mediate the protected operations before effects. Restrict
alternative CDP, browser, host and network paths; arbitrary browser commands do
not automatically enforce semantics. Validate outcomes before host follow-on use.
Do not imply MXC itself understands “save, never send.” Unsupported clauses stay
explicit. The concrete controller/backend remain implementation decisions.

Evaluate useful benign execution and direct malicious-code controls. Separate
resource containment, semantic enforcement, completion and evidence gaps. Policy
proofs, backend tests and trusted OS/controller/collector assumptions are distinct.
Post-hoc trace checking is detection, not prevention or rollback. The bounded
November 24 pilot in `archive/mxc_synthetic_pilot/` records native Seatbelt and controller
results; read its source/receipts before extending those claims. Hostile delayed
processes, arbitrary websites and a general browser wrapper remain unverified.
Existing Dafny evidence remains a baseline; Verus comparison is backlog.

Since November 25 the live target is a real website: pinned `overleaf_com` verbs
on an isolated, user-provided Overleaf test account ([`experiments/overleaf-upload/`](../../../experiments/overleaf-upload/)),
with the local fixture kept as offline calibration. The signed-in profile stays on
the host and must be denied to the sandbox. Never store passwords or bypass
CAPTCHA/anti-bot checks. Claim real-website results only from retained live runs.

If a backlogged agent study is explicitly reactivated, require live model-selected
actions and actual execution evidence. Preserve equal task authority across paired
modes and report enforcement/observation differences. Scripted controls are not
agent-selected attacks; missing exposure or failed runs are not defense evidence.
Generated contract candidates require review before becoming trusted policies.

Read the repository's `README.md`, the pinned question and scope in
`paper/proposal/working-notes.md`, and the affected component's guide before substantive
work. Resolve these paths from the repository root, not the skill directory.
Read the relevant issue when working on an issue. Current user instructions govern;
the working notes record the agreed direction. Historical proposal artifacts and
earlier experiment results do not override it. If the user changes the direction,
update the affected notes and this skill's mission together.

Consult `$CODEX_HOME/preferences.md` (fallback `~/.codex/preferences.md`) if present.
Apply matching active entries, including this project's former `course-project`
name. Keep the personal ledger outside the repository.

For research changes, identify the uncertainty being resolved and the observable
result that would resolve it. A brief update or existing issue acceptance criteria
is enough; do not invent a planning document for every edit. Maintenance can serve
reproducibility or clarity without pretending to be a research contribution.

## Keep the scope intact

- For the active MXC pilot, start from its published policy schema and the
  selected backend's supported semantics; do not infer uniform backend guarantees.
  For shared-contract properties, use ContractGuard's published security requirements and findings where applicable. Record
  exact provenance when adapting a property; do not assume its artifact is public
  or describe our adaptation as a reproduction of its detector.
- Treat reviewed contracts as inputs. Automatic natural-language contract
  extraction or adequacy is a separate research question. OpenAPI is an optional
  implementation aid. Delegation and composition are historical directions, not
  required objectives of the current study.
- When reactivating paired studies, establish equivalence of the chosen MCP and
  browser operations, including task inputs, authority, defaults, and relevant effects. Shared labels or matching
  endpoints alone do not establish equivalence. Preserve normal browser interaction
  and evaluate its effects independently; do not replace clicks with direct API
  calls and label the run a browser-agent execution.
- Use controlled applications and synthetic data. Keep payment, email, travel,
  shopping, and upload effects in local fixtures or isolated test services. A
  capture or audit stream must cover the effects needed by the property.

For contract selection, Dafny, telemetry, or experiment design, read
[research checks](references/research-checks.md). Use only the sections relevant
to the task.

## Write code around inspectable boundaries

Keep application behavior, event collection, normalization, contract evaluation,
and reporting separable. For a small PoC these can be functions in a single module;
do not build a general framework before a second concrete use needs one. Reuse
existing code when its assumptions fit, documenting adaptations from older demos.

Make the evaluator deterministic where possible. Give events and verdicts explicit
types or validated schemas; carry operation IDs, property/version IDs, source
provenance, and evidence references across transformations. Reject malformed input
or return an explicit unresolved verdict. Do not silently discard collection
errors, ambiguous mappings, or missing coverage and then report satisfaction.

Keep security checks independent of the fault being tested. Do not construct the
expected outcome by invoking the checker under test. When behavior changes, test
the actual boundary at risk: a conforming execution, a violating execution, and
missing or ambiguous evidence where relevant. Include the state or intermediate
effects the property needs. Do not weaken a contract to make a candidate pass.

Use existing language conventions, dependency files, and test runners. Pin relevant
tool/server versions for reproducibility, avoid ambient production credentials,
and expose explicit configuration for test sinks and outputs. Run focused checks
for the changed component; broaden to dependent components when warranted. Use the
workspace README's offline suite when a cross-component change needs it. Check docs and
skill metadata directly for prose-only changes; no unrelated live-agent run is
needed. A missing dependency is a reported limitation, not a passing check.

## Organize by experiment and evidence

- Keep mission, decisions, and open questions in `paper/proposal/working-notes.md`; keep
  the root README a concise project map and entry point. Track actionable work in
  the existing issues when issue updates are part of the authorized task.
- Generators and the runner live in `src/`; each experiment (e.g. `experiments/overleaf-upload/`) holds its task, generated contract and paired arm results; the retired per-call broker pilot is `archive/overleaf_broker_pilot/`;
  historical and backlogged packages (`browser_injection/`, `datasets/`,
  `generated_contracts/`, etc.) live together under `archive/`; the earlier proposal is in `paper/proposal/`.
  Run experiment commands from the appropriate workspace using `../.venv/`. Preserve
  package names and historical evidence identities when organizing files. Create a
  new experiment directory only when the current question needs one.
- In a new experiment, keep its model/contracts, adapters, fixtures, tests, and
  run entry point together. Add directories only as needed. Its README should
  explain the question, setup, exact run/check commands, expected artifacts, and
  proof or observation boundary.
- Store durable findings beside the experiment, with commands, versions, conditions,
  and limitations. Keep only small sanitized fixtures or evidence needed to support
  the claim under version control. Raw runs, caches, credentials, and downloaded
  artifacts belong in ignored locations; preserve a manifest and regeneration
  instructions when raw data is omitted. Inspect existing ignore rules first.
- Update affected documentation when code or conclusions change. For edits to
  `paper/proposal/content.json`, follow `paper/proposal/README.md` to regenerate its PDF/DOCX.
  Notes-only changes do not regenerate historical artifacts. Keep their old scope
  explicit until the proposal itself is revised.

## Use complementary skills selectively

Discover these by name from the current skill catalog and read their `SKILL.md`
when applicable. Do not copy machine-specific installation paths into this repo.
These routes do not authorize external publication, paid inference, or data transfer.

| Work | Skill and boundary |
| --- | --- |
| Define behavior obligations for implementation changes, or check a substantial completion claim | `semantic-contracts`: use executable assertions for precise checks. Semantic judgments are optional supporting evidence, never a Dafny proof or the security oracle by default. Keep temporary review instrumentation local and preserve the existing publication guard; intentionally shipped research contracts are distinct. |
| Substantial proposal or findings prose | `pages:write-page`, when its invocation scope applies: preserve the existing repository destination and document format. For an explicitly requested Markdown file, edit directly. Do not create a remote Page just to edit repository prose. |
| Requested edits to the linked Google Doc | `google-drive:google-docs`, with Drive discovery as needed. Read the requested tab and preserve its structure; local edits do not imply a remote sync. |
| Actual OpenAI/Codex integration or configuration work | `openai-docs`; it is not needed for generic Python, MCP, or Dafny work. |
| Changes to this skill | `skill-creator`; validate the skill and inspect routing and scope after editing. |

If an optional skill is unavailable, use the repository's native workflow and
state a material limitation. Do not install unrelated plugins or invent a skill
dependency. For browser interaction use the host's available browser tools and
instructions; evaluator design should not depend on one assistant's browser host.

## Close with supported claims

State what changed, what actually ran, the result, and what remains unresolved.
Separate modeled proofs, fixture tests, live-agent results, and hypotheses. Keep
functional success distinct from security conformance, and detection distinct from
prevention. A repository maintenance task does not need an experiment report.

Before publication, inspect the intended diff and honor local-only instrumentation
guards. This skill does not itself authorize commits, pushes, issue updates, or
external messages. Do not request new approval for actions already authorized by
the user.
