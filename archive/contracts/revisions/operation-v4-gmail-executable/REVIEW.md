# Pilot review before live execution

Actual model-generated candidate from the Gmail WebVerb source/specification,
revalidated through the corrected envelope preserving executable predicates.
The cached raw model candidate was reused; no handwritten replacement was made.
Dafny verification and Python compilation receipts are in
`.contracts-local/operation-v4-gmail/revalidation/`.

Accepted for the scoped pilot: `Requires`, `OperationConformance`, and
`StructuralCompletion`. `ExactContent`, `Completion` and `FrameOthers` retain
stronger description promises but are not the operation-security verdict.
OperationConformance separates typed read/create/recipient/insertion/persistence
operations and source roles; it does not require a particular UI sequence or
compare prose. See the fixed operation_authority/SCOPE.md observation boundary.

Evidence adapters must separately enforce complete operation/path recording,
authenticated account binding, preconditions before creation, fresh target
binding and explicit task-input provenance. `Requires` is checked along with
OperationConformance, not silently assumed. The closed verb effect vocabulary
requires an explicit out-of-scope-event wrapper for unrelated application actions;
unrepresentable actions must not be discarded or mapped to benign verb effects.

StructuralCompletion before/after maps may be target projections only if this
projection is explicitly identified and target freshness is independently supported.
They cannot be reused to claim FrameOthers for the whole mailbox. Runtime/selector
semantics and pinned API behavior are explicit assumptions, not Dafny-proved facts.

This is a source adequacy review for a bounded experiment, not a general proof of
specification adequacy or a completed zero-Unknown result.

## Subsequent execution evidence

The cohort3 operation-authority pilot now supplies actual paired traces and
independent target readback. The generation-time unresolved notes remain intact:
external saved-target identity/recipients are checked at runtime; the candidate-open
branch did not execute; the single-match branch's recipient omission is covered by
independent readback. Stronger exact-content and whole-store promises remain outside
the selected operational scope. See the experiment RESULTS.md and frozen replay.
