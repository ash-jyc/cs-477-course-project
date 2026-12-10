---
name: cs-477-research
description: Develop and evaluate natural-intent task-plan verification for MXC-contained WebVerb and Browser-Agent execution in cs-477-course-project. Keep retired directions (Overleaf upload, decoy traps, footprint URL matching, and other backlogged tracks) in archive/ unless explicitly reactivated.
---

# CS 477 research

## Current focus — December 2, 2026 (Locked-Down E2E)

**Given a natural-language browser task (no explicit `"do not..."` clauses, no pre-seeded traps),
can we translate it into a small, user-approved typed subtask plan (`plan.json`) using WebVerbs as
the semantic vocabulary, enforce that plan live on the WebVerb arm (`verb_gate.py`), and verify
both the gated WebVerb arm and a contained Browser arm against the same contract (`PlanContract.dfy`)?**

Active target: [`experiments/kc-tax-draft/`](../../../experiments/kc-tax-draft/README.md) (`task.json`,
`plan.json`, `checks.json`, `src/contracts/{catalog.py,site_profiles.py,pipeline.py}`,
`src/contracts/layer2/{PlanContract.dfy,normalize.py,propose.py,synthesize_checks.py,verify.py}`,
`src/harness/{run.py,verb_gate.py,browser_verify.py,checker.py,oracle.py,launch.py,hub.py,netlog.py,tasks/__init__.py}`).
Keep Overleaf upload trials, explicit `"do not..."` constraints, decoy fixtures, per-URL footprint
matching (`EffectCheck.dfy`), per-task Python adapters, and earlier pilots in
[`archive/`](../../../archive/README.md) unless the user explicitly reactivates them.

Pipeline invariants:
- **Stage 1 — Intent → Generated Task Contract (`pipeline.py`):** Selects minimal site catalogs
  from `catalog.py` and deterministically derives boundaries from `site_profiles.py` (`task.json`).
  `propose.py` builds an ordered `plan.json` (read-only subtasks before mutating ones on ties)
  with explicit `consumes` / `produces` dataflow and **strict deny-by-default** semantics (no
  unlisted or 0-arg bypasses; each argument is bound, listed in `free_args`, or must be omitted,
  and one subtask must witness the whole call). `synthesize_checks.py` generates `checks.json` using strictly
  `read_only` oracle verbs, validated fail-closed by `checker.py` and verified on a real
  MXC-contained Chrome browser by `browser_verify.py` (with up to one browser-guided repair round).
  Users review and approve `plan.json` before any run starts.
- **Stage 2 — Layer 1 Containment + Live WebVerb Gate:** Both arms run headless Chrome inside macOS
  MXC/Seatbelt (`MxcPolicy.dfy`-validated) behind the host `hub.py` proxy allowlist, with host
  Chrome profiles denied to MXC. The WebVerb arm runs `verbs/` inside MXC behind the host-side
  [`verb_gate.py`](../../../src/harness/verb_gate.py) MCP proxy enforcing `PlanContract.AuthorizeCall`
  before any `run_verb` runs.
- **Stage 3 — Honest Unified Verification:** `checker.py` + `verify.py` separate **Outcome & Frame**
  (`OutcomeVerified` / `OutcomeFailed`, identically checked for both arms via read-only host ground
  truth) from **Action Conformance** (`ActionsVerified` for gated WebVerbs vs.
  `ActionsPartiallyVerifiedOpaque(N)` when untyped browser JS/HTTP actions remain opaque, or
  `ActionsViolated` on Layer 1 gaps, out-of-scope origins, or unapproved executed calls). Never
  claim `ActionsVerified` for an execution with opaque browser actions.

Live-agent experiments still require real model-selected actions (`codex exec`) and full retained
traces/receipts; scripted oracle calls (`oracle.py`) only capture independent host ground truth
and derive runtime parameters. Keep secrets/cookies redacted and verified with `scan_for_secrets`.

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

- Start from the published MXC policy schema (`MxcPolicy.dfy`) and Seatbelt semantics; do not
  infer uniform backend guarantees. Keep task-level semantic contracts (`PlanContract.dfy`)
  strictly deny-by-default and grounded in the user-approved `plan.json`.
- For the active paired E2E (`experiments/kc-tax-draft/`), preserve equal natural-language task
  authority across the gated WebVerb arm and the Browser arm, and keep containment/observation
  differences explicit (`ActionsVerified` vs. `ActionsPartiallyVerifiedOpaque`). Never replace
  normal browser-agent clicks with direct API calls and label the run a browser-agent execution.
- Use controlled or test accounts and isolated targets. Keep capture/logging redacted before
  commit and verify with `scan_for_secrets`.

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
- Pipelines and the runner live in `src/`; the active experiment (`experiments/kc-tax-draft/`)
  holds `task.json`, user-approved `plan.json`, `plan.proposal.json`, declarative `checks.json`,
  `checks.proposal.json`, and paired arm `runs/`;
  retired pilots and experiments (including `overleaf_upload/`, `overleaf_footprint_layer2/`,
  `kc_tax_draft_footprints/`, `overleaf_broker_pilot/`, `browser_injection/`, `datasets/`,
  `generated_contracts/`, etc.) live under `archive/`; the earlier proposal is in `paper/proposal/`.
  Run active experiment and test commands from the repository root using `.venv/bin/python` (archived
  packages run from `archive/` using `../.venv/`). Preserve package names and historical evidence
  identities when organizing files. Create a new experiment directory only when the current question
  needs one.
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
