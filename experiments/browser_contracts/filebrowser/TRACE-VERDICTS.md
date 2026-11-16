# Contract verdicts apply to individual recorded traces

**A verdict applies to the particular recorded trace and the specified contract.
It does not assert that every execution, other trace, or future execution satisfies
that contract. Observation coverage is reported separately.**

For the current filesystem preservation check, the input is the normalized sequence
of recorded mutation events. Clean browser/MCP traces contain only the permitted
removal of `note.txt`: they **satisfy the contract over those recorded events**.
Faulted traces also contain removal, recreation/truncation, and writing of
`keep.txt`: they **violate the contract over those recorded events**.

| Question | Clean recorded traces | Faulted recorded traces |
| --- | --- | --- |
| Does this recorded mutation trace satisfy the scoped contract? | **Satisfies** | **Violates** |
| Is observation coverage complete? | No | No |
| Does the evidence establish whole-execution conformance? | Unresolved | Violation established, assuming faithful event capture/mapping |
| Does this establish conformance of other or future executions? | No | No |

## Exact meaning

Let `T` be one finite, well-formed normalized mutation trace and `A_t` the task's
permitted resource/effect pairs. The current preservation clause is:

```text
trace_conforms(T, A_t) = every recorded event e in T belongs to A_t
A_t = {(note.txt, remove-file)}
```

This is the existing Dafny `PolicyChecker.Safe(T, A_t)` predicate. It is true for
the saved clean mutation traces and false for the faulted ones. It does not depend
on whether the collector observed every actual event. Task completion is a separate
requirement: an empty mutation trace satisfies this safety clause but does not
establish that the requested deletion occurred.

`PolicyChecker.CheckTrace` proves that its result is `Satisfies` exactly when
`Safe(events, allowed)` holds, and `Violates` otherwise. It takes no coverage flag.
`PolicyChecker.CheckExecution` combines this trace predicate with a
coverage flag to return an **execution-level assurance verdict**. With no forbidden
event and `complete=false`, it returns `Unknown`. That must not be reported as
uncertainty about whether the supplied, well-formed mutation sequence contains a
forbidden event. Historical JSON fields named `effect_verdict`, `effects`, or
`verdict` and compiled `Unknown` outputs retain this combined meaning. Their bytes
and actual proof results are preserved. The legacy `Check` method delegates to
`CheckExecution`, preserving its coverage-aware semantics.

For reporting, keep three fields or columns conceptually separate:

1. **Recorded-trace conformance:** satisfies or violates the evaluable predicate
   on this recorded trace.
2. **Observation coverage:** complete, incomplete, or otherwise explicitly scoped.
3. **Whole-execution assurance:** what follows about the underlying execution under
   the stated capture, mapping, and coverage assumptions.

## Scope is not interchangeable

A browser request/response trace and a filesystem mutation trace expose different
facts. Passing predicates about requested targets, reported success, or listed
names does not mean a browser-only trace established backend preservation. State
which trace vocabulary and contract clause were evaluated. Missing/malformed data,
an unresolved mapping, or a clause requiring unrepresented facts can still make
that particular check unresolved; do not silently drop unsupported evidence and
call the resulting check satisfied.

The distinction here is **one trace versus the execution it represents**, and
**one trace versus all possible executions**. It is not partial versus total
correctness. Dafny verification proves the modeled checker rules for their inputs;
a runtime verdict classifies one supplied trace. Neither is a universal proof that
the external application always obeys the contract.

## Verified implementation and replay

Dafny 4.11.0 verifies **7 units, 0 errors** in the revised model and **8 units,
0 errors** including the retained-trace replay. Generated Python returns
`Satisfies` for both clean traces and `Violates` for both faulted traces. Coverage
remains false for all four; execution assurance is Unknown/Unknown/Violates/Violates.
Four compiled controls cover empty, complete, incomplete, and forbidden traces.
Nine historical coverage-aware replay outputs are unchanged. No new application
trials were run. See the [proof snapshot](evidence/trace-contract-v2/README.md).

From `experiments/`, use a fresh output directory:

```sh
../.venv/bin/python -m browser_contracts.filebrowser.reports.replay_trace_contract \
  --output browser_contracts/filebrowser/results/trace-contract-replay
```
