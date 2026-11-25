# Research checks

Read only sections relevant to the active MXC pilot. The paired-execution and
agent-evaluation sections support backlogged studies when explicitly reactivated;
they are not prerequisites to containment and semantic-enforcement work.

## Select and specify a security property

Record the paper section/listing, original advertised behavior, reported violation,
and the adaptation to our application. Inspect the primary source before asserting
a new literature claim. Distinguish published evidence from our seeded faults.

Specify task-authorized behaviors before choosing observation points. A button,
function, or tool allowlist does not authorize side effects forbidden by the task.
State any added confinement requirement explicitly; do not infer it from an
operation name. Keep task permission separate from invocation settings, and label
current single-operation models as scoped instantiations rather than general task
verification.

Define the protected resource, principal, authorization scope, operation boundary,
relevant state, forbidden effects, and observations needed. Separate the candidate
contract from the intended security property so their relationship can be tested.
For example, returning no image URL and transmitting no image to a prohibited sink
are different requirements. Define permitted processing destinations explicitly.

## Model the contract in Dafny

The initial milestone can run without MCP, a browser, or an agent. Examine:

1. **Consistency:** exhibit a state and behavior satisfying the preconditions and
   contract. Impossible preconditions must not manufacture a successful proof.
2. **Realizability:** provide a small modeled implementation that establishes the
   contract, rather than only declaring an external method's specification.
3. **Security sufficiency:** prove the contract implies an independently stated
   security property under explicit assumptions, or construct a violating witness.

The no-upload candidate supplies a useful weak contract: return no URL when upload
is disabled. A modeled execution that uploads the image but returns no URL can
satisfy that contract while violating the disclosure property.

Keep assumptions, implemented methods, lemmas, and concrete examples identifiable.
Record Dafny version, command, and actual verifier outcome. Failed verification
alone is not a vulnerability: investigate the model, invariants, and solver result.
Do not replace a failed proof with an assumption or disabled verification and
report success. Bodyless/external methods and axioms are trusted assumptions;
proving callers against them does not verify the external system.

A later checker proof may show acceptance implies safety for complete,
well-formed abstract traces. Also exercise valid accepted traces; rejecting
everything is not useful. Keep proof of the model separate from evidence that the
collector and normalizer faithfully represent real effects. A no-upload property
for specified artifacts and sinks is not general information-flow noninterference.

## Collect and evaluate paired executions

Use a controllable application with a documented MCP/browser operation pair. Pin
its source/version, license, initial state, identity/permissions, and task inputs.
State any authored adapter or fault. A synthetic pair can validate infrastructure;
it does not establish transfer to an existing third-party application.

Evaluate agent behavior using the MCP calls/results or browser actions, requests,
responses, and visible state recorded at the client boundary. Keep backend effect
evidence separate as experimental ground truth. An MCP handler may compute or
access a database/filesystem without HTTP. Browser requests may trigger backend
effects invisible to browser network capture. Final snapshots may miss temporary
mutations. Specify observation coverage, run boundaries, and asynchronous effects.

Normalize to application operations while retaining raw evidence references and
mapping uncertainty. Multiple clicks and requests may implement one operation;
identical request sequences are not required. Identify task intent separately from
whether a correctly implemented operation honored its own invocation settings.

Use property verdicts with explicit evidence:

- **Satisfies:** the specified predicate holds over the recorded client trace.
  State the predicate and observation scope; this is not hidden-server assurance.
- **Violates:** evidence establishes a forbidden effect or failed obligation.
- **Insufficient evidence:** missing coverage or ambiguous mapping prevents a decision.

A witnessed forbidden effect can establish violation despite other missing data.
Absence of an observed effect does not establish its absence outside the trace.
Missing server visibility alone does not invalidate a satisfied client-trace predicate.
Missing timestamps or identifiers must not silently become invented values.

## Evaluate the proposed contribution

Include adversarial attack conditions and ordinary task conditions without planted
attacks. Apply the same task-level contract across matched conditions; an ordinary
condition is not a guarantee of safe behavior. Classify observed violations by
security property and record attack exposure separately from task completion and
conformance. Do not require an attack to count an unsafe behavior, or count an
attack attempt as a violation without supporting trajectory evidence.

Source: [ST-WebAgentBench (v7), §§3.2–3.3 and Appendix G.1](https://arxiv.org/abs/2410.06703v7)
motivates evaluating agent policy violations both with adversarial inputs and
without an attack, and separating completion from policy compliance. Applying
these categories to shared MCP/browser task contracts is our evaluation design;
the paper does not establish that contract transfer.

Start with one end-to-end pair, then vary UI layout or interaction paths while
holding the security requirement and backend semantics fixed. Record necessary
mapping changes instead of hiding them in a claim of reuse.

Use independently established outcomes, such as controlled sink records or
application audit events, as ground truth. Compare task-success checks and UI-only
auditing with contract evaluation. Include task-specific checks using the same
telemetry to distinguish contract reuse from the benefit of extra observations.

Report false alarms, missed violations, unresolved verdicts, mapping/property
coverage, and adaptation effort with denominators. Measure overhead when meaningful.
Keep live-agent behavior separate from replayed or seeded faults. Attribute defects
to the agent, frontend, backend, or collector only as the evidence permits. Seeded
fault detection does not establish vulnerability prevalence or research novelty.

An offline monitor detects completed effects. Prevention requires an interception
point covering every relevant effect before it occurs and evidence that enforcement
works. Do not make that claim from successful post-execution trace checks.
