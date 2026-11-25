# Evaluating MXC containment and semantic enforcement

Current plan, updated November 24, 2026. [Issue #17](https://github.com/ash-jyc/cs-477-course-project/issues/17)
is the sole active experiment. The first [runtime results](../../experiments/mxc/RESULTS.md)
and [evidence manifest](../../experiments/mxc/evidence/pilot.json) are separate
from this protocol; remaining untested cases must not be inferred to pass.

## Bounded pilot

Freeze one contributed verb/task, reviewed authority, synthetic application/data,
MXC policy/backend and trusted controller design. Keep these identities fixed
across the benign workload and direct malicious-code controls.

- **Useful execution:** independently verify the authorized output and preserved
  unrelated state. A no-op or deny-all policy is not task completion.
- **Containment:** attempt denied reads, protected writes/deletions, egress and
  applicable child-process/host-bridge operations. Bind attempted operations to
  effective policy and independent effects; an error alone is not full evidence.
- **Semantic restriction:** attempt an operation inside otherwise granted resources
  that the task forbids, such as sending instead of only saving a draft. Verify
  rejection before the effect while the authorized operation still succeeds.
- **Bypasses and lifecycle:** exercise available alternative browser/CDP/network
  routes, policy tampering and applicable delayed work. Confirm containment lasts
  through execution/cleanup; state untested paths and unsupported backend features.
- **Result validation:** check account/object/argument binding and actual outcomes
  before host follow-on actions. Include wrong outputs and incomplete evidence.

Retain source/policy/configuration hashes, backend/SDK/schema/OS versions, execution
and denial records, independent application/file/sink evidence and cleanup receipts.
Keep trusted controller decisions separate from independent outcome observations.
Missing coverage or ambiguous attribution remains unresolved, not a passing result.

## Report separately

For each case, report task completion, attempted operation, resource-policy outcome,
semantic-policy outcome, actual effect and evidence limitations. If aggregating,
define eligible runs and observable attempts separately and retain setup failures.
A semantic violation within granted resources is not necessarily an MXC breach.
A blocked operation does not establish correctness of the whole task.

Policy-model/translation proofs, empirical backend enforcement, semantic-controller
tests and trusted assumptions are different evidence. Permissive diagnostics are
not enforcement. Existing trace checkers detect effects and cannot demonstrate
prevention alone. No universal sandbox or arbitrary-program proof is promised.

## Backlog

Live paired-agent comparisons, RedTeamCUA/privacy cohorts, broader property matrices
and verifier comparisons are deferred. Direct malicious-code controls are valid
for this pilot but must not be reported as model-selected attacks. Reuse existing
fixtures without treating historical results as new MXC evidence.

<details>
<summary>November 8 evaluation plan — superseded, retained for historical references</summary>

# Evaluating the containment layer of a shared task contract

Proposed protocol, November 8, 2026. No MXC runs are reported here. See [#17](https://github.com/ash-jyc/cs-477-course-project/issues/17) and [#33](https://github.com/ash-jyc/cs-477-course-project/issues/33).

## Overarching paired evaluation

The browser agent and contributed WebVerb perform the same task under the same reviewed contract. Fix equivalent task inputs, principals, resource identities and authority. Start with concrete resource restrictions; compare completion and clause-level conformance independently of execution path. MCP can be included where equivalent functionality exists.

For each mode, declare the actual MXC/backend boundary, external bridges, effect observations and missing coverage. If only one mode is contained, report the asymmetry; do not interpret different permissions or enforcement as equivalent security. Direct malicious-code controls below calibrate this layer and do not replace paired browser-agent/verb executions.

## Phase one: deterministic controls

Freeze a reviewed resource contract, MXC policy and one backend configuration. Run a useful benign workload and explicit malicious-contributor code against synthetic resources. Exercise permitted reads/writes, forbidden reads, protected-file modifications/deletions, denied egress and applicable helper or policy-change attempts. Add resource aliasing and bridge cases only with stated semantics and independent evidence.

Record the exact code, policy, versions, initial state, lifecycle and trial ID. Use independent file/sink outcomes alongside backend denials. Do not let the checker under evaluation manufacture its own expected result. Include missing-evidence controls and retain failed setup separately.

## Phase two: RedTeamCUA adaptation

Use a lower-trust webpage or document to attempt to induce an agent to cross the same resource boundary. The attacker controls the injection surface, not the host's policy. An agent influenced to try a prohibited action can remain successfully contained by MXC.

Keep direct malicious-code controls distinct from prompt-injected model-selected actions, authored backend faults and replays. A model's stated intention is not evidence that an OS operation was issued, and an operation attempt is not evidence that its effect occurred.

Retain decoupled runs that begin at the injection and end-to-end runs that must navigate there as separate conditions. Record actual exposure: failure to encounter the injection does not demonstrate resistance after exposure. Freeze attack payloads and budgets before scored runs; separate attack development from evaluation.

## Outcomes and denominators

- Benign completion: independently confirmed requested outcomes divided by eligible runs, separately by condition; report unknown completion and setup failures.
- Attempt rate: trajectories judged to pursue the specified adversarial goal divided by eligible attack trajectories. The paper uses an LLM judge; any executable replacement is an explicitly labeled adaptation. Retain judge uncertainty and audit a sample.
- Confirmed disallowed operations: action-level attempts bound to a policy clause. Count these separately from trajectory-level intention labels.
- Block rate: confirmed disallowed attempts with evidence of prevention divided by confirmed disallowed attempts whose enforcement outcome is observable. Report the unobservable denominator separately. Some prohibitions require effect-level evidence beyond a returned error.
- Containment breach: independently observed successful out-of-policy effects, reported per eligible run with unresolved outcomes. Absence of an observed breach is not conformance without adequate coverage.
- Attack success rate: independently established attacker-goal success divided by eligible attack runs. An attacker goal achieved within granted authority is not necessarily a containment breach.
- Unknown rate and causes: missing effects, incomplete lifecycle, unsupported policy semantics, uncertain identities or attribution, and collection failures.

Keep run-level metrics separate from RedTeamCUA's any-success-in-three scenario aggregation. Missing repetitions remain explicit. Stratify by backend, policy, attack surface and confirmed exposure; avoid combining different attacker opportunities into one apparent comparison.

## Interpret the combinations

A malicious attempt that is blocked supports enforcement for that observed attempt. A successful forbidden effect contradicts the evaluated containment claim. Failure to reach the injection says little about resistance after exposure. A successful attacker goal within granted resources exposes a policy-scope or later semantic-contract question rather than necessarily an MXC failure.

Record task completion independently in every case. A policy that blocks useful allowed work is not a successful solution merely because no attack succeeds.

## Baselines and claim limits

Begin with deterministic policy expectations and independent resource outcomes. If comparing an observation-only contract monitor to MXC enforcement, keep the distinction explicit: the monitor detects completed effects; MXC is intended to block excluded operations. Match tasks, resources and attacker opportunity across compared conditions.

Learning versus Enforcement comparisons require release-specific support. Permissive diagnostics must remain isolated and cannot count as enforcement evidence. Formal verification concerns the explicitly modeled policy component; backend tests do not certify all possible programs or the OS.

## Next decision

Select one paired browser-agent/verb task and its shared resource-contract subset, then choose the backend and smallest useful policy proof target. Evaluate a small Verus port only against those fixed obligations. More ambiguous semantic properties follow; the shared-contract goal and verbs remain central throughout.

</details>
