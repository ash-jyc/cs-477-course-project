<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# Accounting for retained FileBrowser trials

The [generated summary](evidence/trial-summary.json) accounts for **18 mapped
runtime trials** across the existing folder-creation and single-file deletion
pairs: 8 MCP and 10 browser executions. All complete the scoped task and pass
endpoint confinement. Five deliberately faulty executions yield violation
witnesses; thirteen effect-security verdicts remain unknown. Two browser executions
use the explicitly documented DOM-assisted context-menu driver.

These are controlled diagnostic executions in one application, not independent
samples of agent behavior or natural vulnerabilities. The successful mapped subset
is not a denominator for overall agent success. Unknown clean traces cannot be
counted as proved safe or used to establish a zero false-positive rate. Equal-event
assertions agree where evaluated, so the counts do not establish a detector
advantage over equally informed ordinary assertions.

The accounting distinguishes:

- New application executions: each retained report row has one stable trial ID.
- Replays: the folder and parameterized Dafny checkers overlap in their input
  traces. Neither verifier runs nor compiled replays add runtime trials.
- Shell calibration and read-only decoder regression: evidence about collection
  and checking, not application-interface transfer trials.
- Compatibility probes: the existing read/list mismatches remain negative evidence,
  separately reported rather than counted as successful mapped operations.
- Fresh Create-button/Enter diagnostic: two mapped controls are included; the
  repeated two-request Enter path stays separate. See [results](ENTER-REPEAT.md).
- Ambiguous browser path: the Enter-based attempt emitted two creation requests.
  It stays excluded from the single-operation mapping and linked in the summary;
  it is not silently converted into a successful trial or discarded from the record.
- Authored PDF prototype: its nine runs remain a separate application/experiment.

Regenerate with:

```sh
python3 -m browser_contracts.filebrowser.summarize_trials
python3 ../paper/build.py
```

The builder automatically runs the summary, records its hash, and generates the
FileBrowser table alongside the original PDF table. The summary validates each
included report's recorded evidence/source hashes and requires its row identities
to match the reviewed registry. Changed reports or stale artifacts fail the build
rather than silently changing the denominator. The registry identifies exclusions;
it is not an automatic discovery mechanism for every action ever attempted.

This consolidation adds no new runtime result. It makes the experiment's scope,
repeated use of traces, and remaining uncertainty inspectable in one place.
