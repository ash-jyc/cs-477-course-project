<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# Verified event decision rule

This page describes the original folder-only model. The later
[parameterized model](POLICY.md) supports distinct folder and deletion policies;
its five replays and proof boundary are recorded separately.

This PoC asks what can actually be proved about the checker used for the existing
MCP/browser pair, separately from whether its telemetry is faithful and complete.

`EffectChecker.dfy` implements an imperative scan over typed mutation events.
The sole permitted effect is `Mkdir` on the intended target. For every finite
event sequence it proves:

- **Violates** iff an observed event is forbidden.
- **Satisfies** iff all observed events are permitted and coverage is complete.
- **Unknown** iff all observed events are permitted and coverage is incomplete.

The `RelateToExecution` lemma links those decisions to an independently supplied
actual event sequence. Violation soundness requires every observed event to belong
to the actual execution (fidelity). Safety soundness additionally requires every
actual relevant event to be observed (coverage). These are explicit hypotheses,
not verified properties of strace, the Python decoder, or FileBrowser. Membership
suffices for this universal confinement property; it does not establish ordering,
event counts, or arbitrary stateful contracts.

Verified examples include all three verdicts, and an empty complete trace that is
safe but does not establish functional completion. `MissingCoverageWitness` shows
that hiding a write and falsely setting complete produces satisfaction despite an
unsafe actual trace. `UnfaithfulWitness` shows that a fabricated write produces a
violation verdict despite a safe actual trace. These witnesses explain why neither
collector assumption can be replaced by a successful proof of the scan.

## Executed evidence

```sh
../.venv/bin/python -m browser_contracts.filebrowser.reports.verify_effect_checker
```

Dafny 4.11.0 verifies **7 units, 0 errors**, including the checker, lemma, examples,
and generated replay. The command uses `--verify-included-files`; verification of
only the replay harness would be insufficient. There are no axioms, bodyless
external methods, disabled proofs, or assumed collector implementations.

The runner compiles the verified program to Python and executes it on the retained
normalized browser, MCP, and control events. Runtime verdicts are respectively
**Unknown, Unknown, Violates**, matching the existing Python witness checker.
The runner also replays four [proxy trials](PROXY.md): clean browser/MCP return
**Unknown**, and fault browser/MCP return **Violates**. All seven replay results
agree with Python. Two subsequent [UI variant](UI-VARIANT.md) observations add
**Unknown** and **Violates**, for nine agreeing replays. These replays are not new runtime trials.
`coverage_complete` must be false for these observed traces; the bridge rejects
attempts to supply a completeness assertion. Unknown effects/unsupported paths
fail conversion rather than being silently dropped.

[Replay source](evidence/formal/Replay.dfy),
[verifier/runtime output](evidence/formal/verification.txt), and
[version/hash report](evidence/formal/report.json) are retained. Temporary compiler
outputs are not vendored. The input adapter maps truncating opens to `Truncate`
and copy-file-range to `CopyWrite`. That adapter, the syscall parser, compiler,
solver, and runtime are outside the source-level theorem's proof boundary.

This advances formal assurance of the decision rule and demonstrates executable
use on real normalized observations. It does **not** prove the Python collector
faithful, prove all FileBrowser executions safe, or convert the shell calibration
into an application vulnerability. Next: validate mutation coverage and identity
handling and extend reuse beyond the completed application-bound proxy control.
