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
python3 -m browser_contracts.filebrowser.reports.summarize_trials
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

## New client-only browser cohort (October 23)

The [guided browser interaction](BROWSER-INTERACTION.md) adds **one new browser
runtime trial**, with a cancellation branch, a retained no-op Delete keypress,
and one completed deletion. Its ID is `filebrowser-ui-20261023`; artifacts are in
`evidence/browser-interaction-20261023/`. Three client-record predicates satisfy,
while backend preservation throughout execution remains Unknown. The compiled
replay and synthetic controls add zero runtime trials.

This cohort uses the isolated application environment and a client-only evaluator;
it is reported separately from the 18 historical effect-observation trials above.
The historical generated table remains scoped to its reviewed registry. There are
19 mapped executions across those two cohorts, but their different evidence
boundaries must not be pooled into a detector success rate. This guided run is
not an independent-agent benchmark and includes no injected hidden fault.

## Fresh matched preservation cohort (October 23)

The [browser/MCP effect comparison](BROWSER-EFFECT-COMPARISON.md) adds four complete
matched executions: clean browser, clean MCP, fault browser, and fault MCP. All
complete the task and pass endpoint checks; both fault cases violate preservation
with three forbidden witnesses each, and both clean cases remain Unknown. Initial
state hashes match the historical deletion fixture. These are scripted diagnostic
executions, not independent model trials.

The 18 historical trials, one guided client-only run, and four new matched runs
total 23 mapped executions across separately scoped cohorts. The generated
historical table remains unchanged. An additional browser execution in the new
cohort completed its task but lost the syscall export; it is retained as an
incomplete-capture diagnostic, not one of those four complete matched runs. An
earlier image startup failure ran no task. See the new cohort diagnostics for
artifacts and exclusions.
