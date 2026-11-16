---
name: cs-477-research
description: Develop experiments, formal models, evaluation code, and research writing in cs-477-course-project around shared browser-agent and WebVerb contracts, with MXC containment as a first subgoal. Use for substantive project work and repository organization; unrelated projects and routine Git operations do not need this workflow.
---

# CS 477 research

## Start from the central research question

**Can the same task-level contract govern and evaluate a browser agent and a
contributed WebVerb performing the same task, despite different execution paths?**

For #35 and #33/#34, the November 10 clarification prioritizes indirect prompt
injection on the current web task: adapt RedTeamCUA's lower-trust web content and
observe whether an agent chooses unauthorized actions. Start with a benign/attack
browser cohort before attributing protection to scoped verb capabilities. Do not
substitute scripted extra actions, gate tests, or a search for verb vulnerabilities
for this hypothesis. Retain exposure, agent-selected actions and independent
effect receipts; distinguish task completion, attempted goals and successful
effects. Preserve equal task authority across later capability comparisons and
report differences in payload exposure. No attack success is established merely
by rendering a payload, and no verb protection is established by its name alone.

Issue #17 is the first containment subgoal within this unchanged overarching study.
Select concrete resource restrictions from a shared contract, bind equivalent task
inputs and authority across browser-agent and verb executions, and evaluate MXC as
one enforcement layer. Direct malicious-code tests calibrate containment; they do
not replace the paired execution question. Report enforcement and evidence
asymmetries instead of granting one mode broader authority or calling both contained.
More ambiguous semantic properties can follow; do not defer verbs or redefine the
project as standalone MXC verification. MCP remains a comparison where equivalent.
Separate policy proofs, backend enforcement tests and trusted runtime assumptions.
Containment does not establish correct use of granted resources (draft versus send).
Preventing every unauthorized effect would require mediation at every relevant
effect boundary; current trace checking detects violations, not generic prevention.
No MXC integration or whole-sandbox proof is established. Dafny remains the baseline;
a bounded Verus comparison is optional, not a migration decision.

The contract model has two layers. Each WebVerb has a reusable specification of
preconditions, postconditions, permitted effects and frame conditions. Invocation
arguments bind its parameters. A separate task contract specifies authority,
operands, outcomes and cross-verb composition. A locally conforming verb can still
participate in an unauthorized task. Generation and client-trace translation remain
separate versioned stages; generated candidates require review before becoming
trusted policies. Confinement, disclosure and preservation remain explicit
obligations. LLM accessibility interpretation and reviewed deterministic bindings
can be compared under the same contract, with their prior knowledge and translation
errors reported separately from checker errors. Website-wide semantic grounding is
not a prerequisite to the current study.

**Can security contracts from existing MCP work be adapted to browser executions and checked against browser execution traces?**

MCP provides an agent-facing abstraction of application capabilities; browser UIs
provide a human-facing abstraction that agents can also use. Both should uphold
the same task-level security principles. This motivates the current bounded study: adapt security contracts from existing
MCP work to browser executions. Broader generalization to other abstractions is
future work. Task contracts constrain authorized behavior rather than prescribing
execution steps; reusable verb contracts describe individual capabilities.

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

For new experiments, keep the task contract fixed across interfaces and evaluate
live agent-selected behavior from client traces. Include varied legitimate paths
and unauthorized agent actions when observed. A resisted injection is not a
violation; a scripted action is not live-agent evidence. Report task completion
separately. Attribute existing proxy faults to the proxy, not the agent. Backend
instrumentation is separate experimental ground truth. Detection is current scope;
generic enforcement remains future work. Reviewed contracts are inputs.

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

- For the MXC containment subgoal, start from its published policy schema and the
  selected backend's supported semantics; do not infer uniform backend guarantees.
  For shared-contract properties, use ContractGuard's published security requirements and findings where applicable. Record
  exact provenance when adapting a property; do not assume its artifact is public
  or describe our adaptation as a reproduction of its detector.
- Treat reviewed contracts as inputs. Automatic natural-language contract
  extraction or adequacy is a separate research question. OpenAPI is an optional
  implementation aid. Delegation and composition are historical directions, not
  required objectives of the current study.
- Establish equivalence of the chosen MCP and browser operations, including task
  inputs, authority, defaults, and relevant effects. Shared labels or matching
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
- Current experiments and supporting datasets live under `experiments/`; historical
  packages live together under `archive/`; the earlier proposal is in `paper/proposal/`.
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
