# Preservation from write confinement

The preservation obligation for Gmail is: every pre-existing draft remains
unchanged by this execution. It does not require comparing the entire mailbox.
If the authorized footprint is the fresh draft created by this invocation, every
write in a complete execution footprint targets that draft, and the operation
semantics cover all relevant effects, preservation outside that footprint follows.
The allowed footprint must come from task authority and a justified identity
binding, never be expanded to include whatever the agent happened to touch.

`ServiceCheck.dfy` now includes a frame comparison and a proved preservation lemma
for a sequence of abstract resource updates. The executable checker returns:

- Satisfies when authority is bound, coverage is complete, no target is unresolved,
  and every resolved write is inside the allowed footprint.
- Violates when authority is bound and any resolved write is outside it, even
  when other evidence is incomplete.
- Unknown otherwise. An empty complete write trace can satisfy preservation;
  an empty incomplete trace cannot. Completion of the requested task is separate.

The lemma proves that a protected resource's value remains unchanged under modeled
confined updates. It does not verify Gmail, its server, a collector, resource
identity/freshness, or model-generated operation summaries. Deletions and other
real mutations must be represented as resource writes by a sound adapter; the
small proof model uses abstract integer values. Transient out-of-scope writes
are rejected even if later reverted. Other clients' concurrent changes are outside
this task-attributed property.

## Evidence boundary and use

`footprints.py` validates explicit evidence inputs and uses the same compiled-Dafny
replay path as the generated contract comparisons. It is a separate explicit
footprint input, not a claim that the LLM can infer complete coverage from snapshots.
It does not silently overwrite the previous generated clauses or their verdicts.

The input records allowed identities, resolved write targets, unresolved-target and
coverage flags, scope, evidence references, and assumptions. References and flags
are caller-supplied claims; schema validation checks their presence and consistency,
not their truth. Trusted operation semantics can support a conditional client-action
claim, while observed effects can support a collector-scoped claim. These bases
must be reported separately. No trusted Gmail operation summary has been installed
by this change, and existing tool names are not automatically trusted summaries.

From `experiments/`:

```sh
../.venv/bin/python -m unittest browser_contracts.service_pairs.test_footprints browser_contracts.service_pairs.test_pipeline -v
../.venv/bin/python -m browser_contracts.service_pairs.footprints --input browser_contracts/service_pairs/frame-controls.json --output ../.contracts-local/service-pipeline/new-frame-run
```

The output directory must be new. `frame-controls.json` contains authored controls,
not service executions. The [retained replay](evidence/frame-v1-20261027/) includes
nine compiled control results, proof source, and verifier/execution receipts.
Eight focused unit tests passed. The old Gmail traces still have no validated
complete mutation footprint, so their preservation status remains unresolved.

For a real Gmail application, next establish an account-qualified fresh draft ID
and map every task action to its write effect. Under an explicitly trusted API
model, a successful create operation may yield a singleton fresh-draft footprint;
reads contribute no writes. Browser/WebVerb coverage needs internal operation
capture or reviewed action semantics, including autosaves, failures, asynchronous
work and run termination. A generic network log alone is not proof of backend
confinement. A whole-mailbox snapshot is not required by this design.

## Other unknowns in the retained nine-trace run

The original run has 117 Unknown clause results out of 162 comparisons. The
[clause-level inventory](evidence/frame-v1-20261027/unknowns.json) uses this exclusive
classification order: unsupported operator first (60), success-conditional clause
on non-completion next (9), otherwise missing/unresolved fact (48). These are
clause-instance counts, not unique research problems; a clause may have additional
underlying gaps beyond its first classification.

1. **Contract expressiveness.** Equality and integer upper bounds cannot express
   recipient-set unions, URL validity/resource identity, enum membership, lower
   bounds, date syntax, per-result structure, conditional filters, or ordering.
   Add typed predicates with deterministic evaluation. Many of these can be
   checked from existing inputs/results without more browser observations.
2. **Applicability.** Successful Gmail creation does not exercise invalid-address
   error handling. One arXiv result does not exercise zero-hit handling; absent
   category/date filters need no filter-specific check. Encode implication guards
   and distinguish not-applicable invocation checks from untested capability
   branches. Do not call a capability fully verified because one branch was skipped.
3. **Output readback and absent-field semantics.** Gmail Cc/Bcc and attachment
   inventory are missing or ambiguous. Collect complete structured/MIME output
   and use documented semantics to distinguish an omitted empty field from a
   field the API did not return. Calendar recurrence and conferencing fields also
   need authoritative values. Query only the affected resource, not the whole account.
4. **Temporal prohibitions.** “Never sends,” “never inserts a link,” and “never
   enables confidential mode” concern execution history. Final draft contents
   cannot rule out a transient effect. Use complete operation/effect coverage or
   explicit trusted operation semantics. A draft-write frame alone does not prove
   no sending or no external disclosure; those need their own effect domains.
5. **Identity and representation.** Canonical service identity, typed booleans and
   temporal scope fix the raw false alarms seen in arXiv and Calendar. They also
   make missing facts easier to distinguish from incompatible representations.
   Separate UI preconditions and response formats from shared semantic effects.
6. **Failed execution.** Calendar WebVerb timed out selecting a timezone. Better
   telemetry may establish partial effects, but cannot turn this attempt into a
   successful meeting. Repair and run separately when requested; retain the failure.
7. **Observation granularity.** WebVerb traces retain invocation/results, not all
   internal browser operations. arXiv sort/ranking claims need operation semantics
   or richer captures; a single returned result cannot establish general ranking
   correctness. Keep general implementation testing separate from this invocation.

Recommended order: typed predicates and applicability; affected-resource readback;
then explicit per-operation footprints and capture coverage. These close different
gaps and should not be replaced by an LLM guessing that an unobserved effect did
not happen.
