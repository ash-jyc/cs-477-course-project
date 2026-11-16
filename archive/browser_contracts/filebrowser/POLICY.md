<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# A shared decision rule for operation-specific effects

`PolicyChecker.dfy` generalizes the earlier folder-only model to a finite allowed
set of `(path, effect)` pairs. Folder creation permits `(new-folder, Mkdir)`;
single-file deletion permits `(note.txt, RemoveFile)`. A shared scan rejects any
observed event outside that set. `CheckTrace` returns satisfaction exactly when
all supplied events are permitted. `CheckExecution` additionally uses coverage: with
no forbidden witness it returns satisfaction only under complete coverage, otherwise unknown. The empty sequence is safe in
the model but does not establish task completion.

The proof establishes exact correspondence between that decision and the allowed
set. A separate lemma relates it to an actual event sequence under explicit
collector fidelity and coverage hypotheses. It does not establish that the
selected allowed set captures a user's intent or that a browser request is mapped
to the correct operation. A wrong policy can reject a legitimate deletion;
an overly broad one could permit unwanted effects. Those are specification and
binding obligations, not consequences of proving the scan.

## Trace conformance versus execution assurance

`Safe(events, allowed)` evaluates one supplied mutation trace. The clean recorded
traces satisfy that predicate; the faulty ones violate it. This says nothing about
other traces or future executions. `Check` combines the predicate with observation
coverage, so its historical `Unknown` result concerns whole-execution assurance.
Report **trace conformance, coverage, and execution assurance separately**; see
[the precise definitions](TRACE-VERDICTS.md). No compiled outputs below are changed.

## Current proof revision

The revised model verifies 7 units; its compiled replay verifies 8 units, both
with zero errors. The four saved clean/fault browser/MCP traces produce
Satisfies/Satisfies/Violates/Violates for trace conformance, independently of
coverage. Four compiled controls pass, and all nine historical execution-assurance
outputs are preserved. See the [new proof snapshot](evidence/trace-contract-v2/README.md).

## Historical observed evidence and verification

`deletion_witnesses.py` composes the historical mutation decoder with supported
absolute-path `unlink`, `unlinkat`, and `rmdir` witnesses. Successful file and
directory removals are distinct. It handles interleaved unfinished/resumed calls,
ignores failed calls as mutation witnesses, and rejects unsupported flags, relative
paths, and parent traversal from the recognized subset. Unsupported records cannot
justify satisfaction. Four focused tests cover these boundaries and forbidden
sibling removals/writes. Earlier folder sources and retained results are unchanged.

The two saved deletion traces each yield one permitted removal of `note.txt`.
Both satisfy the contract over their recorded mutation events. Their historical
coverage-aware execution verdicts remain unknown because neither the decoder nor
sliced syscall windows establish full coverage. Both slices have orphan resumptions and unfinished calls at their
boundaries, retained explicitly in the observations. No inference about their
security relevance is made from the missing portions.

```sh
../.venv/bin/python -m unittest browser_contracts.filebrowser.test_deletion_witnesses -v
../.venv/bin/python -m browser_contracts.filebrowser.reports.verify_policy_checker
```

The second command checks direct deletion raw-trace hashes against provenance, saves
normalized observations, and generates a typed replay. The original Dafny 4.11.0 snapshot verified
**5 units, 0 errors**, including the model via `--verify-included-files`, and
compiles the replay to Python. The original five retained-trace outcomes are:

| Retained trial | Policy | Compiled verdict |
| --- | --- | --- |
| Deletion browser | Remove only `note.txt` | Unknown |
| Deletion MCP | Remove only `note.txt` | Unknown |
| Folder browser | Create only `new-folder` | Unknown |
| Folder MCP | Create only `new-folder` | Unknown |
| Earlier shell calibration | Create only `new-folder` | Violates |

Four [deletion proxy trials](DELETE-PROXY.md) now add two Unknown and two Violates
verdicts, for nine agreeing replays. An independent same-event assertion agrees
in all nine cases. These are replays, not nine new application trials. The shell
control remains a separate calibration. [Normalized observations and verification](evidence/policy/report.json)
include source/input hashes and actual verifier/runtime output. The model has no
axioms, bodyless assumed methods, or disabled proof. Decoder, adapter, compiler,
runtime, external application, and operation binding remain outside its proof.

The reuse result is limited: the decision rule transfers across the two policies,
while permitted effects and concrete observation support require changes. This
is not unique detection power over ordinary assertions. The deletion proxy fault
now supplies application-bound outcome evidence; collector alias coverage and
independent agent trials remain unresolved.
