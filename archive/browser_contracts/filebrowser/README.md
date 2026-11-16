<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# Existing-pair feasibility: FileBrowser Quantum

Current client-trace experiment: [task-contract transfer](CLIENT-TRANSFER.md).

Current research scope: transfer task-level contracts from MCP to browser execution
and check agent behavior in client-observable traces. The preserved experiments
below test narrower prerequisites. In the faulted runs, the proxy mutates
`keep.txt`; the agent does not select that mutation. Those results are backend-effect
diagnostics, not demonstrations of an agent violating task authority. The client-trace experiment evaluates model-selected behavior separately; backend
faults are not reused as agent violations.

See the [trial accounting](TRIALS.md) for 18 historical mapped runtime trials
plus the separately reported guided browser interaction and four fresh matched
browser/MCP effect trials. Replays and incomplete diagnostics are listed separately.

This probe addresses issue #3: can an existing MCP wrapper and an existing browser
UI perform equivalent operations before we attempt shared security evaluation?
It adapts the read-only concern in ContractGuard §2.2, Listing 4, to file access.
FileBrowser is an independently selected application, not a claimed member of
ContractGuard's sample. No security vulnerability is established here.

## Task-level behavioral scope

The task defines permitted behavior on protected resources. Permission to click
Create or invoke `create_folder` does not authorize unrelated writes, uploads,
or deletions. Our creation/deletion experiments add an explicit task restriction:
perform the requested change while preserving the other protected resources.
That confinement requirement is authored and does not follow from a method name
or the bare instruction “create a folder.”

Endpoint snapshots and decoded path/effect pairs are evidence for this scoped
restriction. They are not permission lists for buttons, API routes, or functions.
The current checks do not cover every possible task-level effect, such as arbitrary
network disclosure. Passing a scoped check must not be described as full task
security. See [the shared framing](../../../paper/proposal/working-notes.md#core-idea).

## Client-only evaluation

The [accessibility-bound redesign](design/README.md) adds an explicit developer
declaration and AX binding before the Dafny-to-Python client checker. Open the
[interactive HTML flowchart](design/index.html) for technical examples. This is
an authored fixture integration; live AX/action correlation remains pending.

The [client-observation pilot](CLIENT-OBSERVATIONS.md) evaluates explicit request,
response, and listing predicates on retained browser records, using a new
Dafny-compiled checker. Both the clean and faulty records pass those predicates;
backend integrity remains unknown. Backend traces in the earlier studies are
privileged experimenter evidence, not inputs available to this client-only pilot.

## Matched browser/MCP effect experiment

The [fresh clean/fault comparison](BROWSER-EFFECT-COMPARISON.md) executes both
interfaces on identical synthetic files. Temporary removal/restoration of
`keep.txt` passes endpoint checks but produces three forbidden mutation witnesses
in each fault run. Clean recorded mutation traces satisfy the scoped contract; incomplete coverage
leaves whole-execution assurance unresolved. [Verdicts apply per trace](TRACE-VERDICTS.md),
not universally to other executions.
Open the [clickable result walkthrough](evidence/effect-comparison-20261023/index.html).

## Recorded browser interaction

The [guided browser evaluation](BROWSER-INTERACTION.md) records cancellation,
selection recovery, and a successful deletion in the sandbox UI. Three client
predicates pass; backend preservation throughout execution remains Unknown.
The [execution-record specification](observation/RECORD.md) defines what to capture,
how to reference evidence, and which claims remain unresolved.
Open the [clickable trace](evidence/browser-interaction-20261023/index.html) for
actions, screenshots, actual requests, and verification results.

## Isolated application environment

The [disposable Docker Desktop environment](environment/README.md) runs the pinned
FileBrowser application with synthetic files, no host mounts, and no guest network.
An optional host-loopback relay exposes its real web UI. The browser remains on
the host; moving it into isolation and connecting live AX capture to verification
are tracked in [the TODO list](design/TODO.md) and
[issue #12](https://github.com/ash-jyc/cs-477-course-project/issues/12).

## Pinned deployment

- [FileBrowser Quantum](https://github.com/gtsteffaniak/filebrowser/tree/84024e258b4e71d32b8cce48c69ae5172a65fe08),
  v1.5.8-stable, Apache-2.0. The macOS arm64 release executable reports commit
  `84024e2`; its SHA-256 matches the release API's asset digest. This is not a
  reproducible-build verification.
- [FileBrowser MCP](https://github.com/FrancoMeneses/filebrowser-mcp/tree/b36ed3f56f371bbd1297540e592160453d11b737),
  revision `b36ed3f56f371bbd1297540e592160453d11b737`. README and package metadata
  declare MIT, but there is no standalone license file. Upstream code is retained
  only in the ignored checkout, not vendored here.
- Actual MCP stdio discovery/calls use the project's MCP 1.30.0 SDK. The wrapper
  imports `mcp.server.fastmcp`, despite declaring a `fastmcp` dependency. Invoke
  `python -m filebrowser.server`; the declared console entry point refers to a
  missing `main` function. No wrapper source was changed for the experiment.

See [provenance](evidence/provenance.json) for hashes and code locations, and
[observations](evidence/probe/probe-report.json) for the repeatable probe outcome.

## Observed result

One synthetic text file, one local application, and the same admin account were
used for both interfaces. The admin account can modify files, so a future read-only
check would not merely test a read-only operating-system mount. All effects stay
within a disposable fixture. No personal files are mounted.

| Operation | Existing MCP behavior | Existing browser behavior | Pair decision |
| --- | --- | --- | --- |
| Read `note.txt` | Empty string; protocol `isError=false` | Displays exact synthetic contents | Not functionally equivalent at these revisions |
| List root | Empty list; protocol `isError=false` | Displays `note.txt` | Not functionally equivalent at these revisions |
| File metadata | Identifies `/note.txt`, source `Principal` | Same metadata request occurs while opening the file | Common suboperation observed; full UI workflow additionally reads content |

The initial exploratory calls and a second scripted probe agreed. These are repeated
checks of one fixture, not six independent trials. The browser run used the shared
T3 browser and ordinary login/click/Enter actions. The observer in `observe.js`
recorded resource responses only; it did not invoke the application API on the
agent's behalf. [Browser evidence](evidence/browser.json) preserves the responses
and visible content without authentication headers or session tokens.

The cause is source-grounded. The MCP client's `read_file` calls `get_file_info`
without `content=true`, then defaults missing content to an empty string
(`client.py:204–217`). The backend requires that query flag (`resource.go:88–100`).
The browser explicitly requests content (`Files.vue:90–105`). Similarly, the MCP
client accepts a root `items` array or list (`client.py:191–202`); this deployment
returns `files` and `folders` (`fileinfo.go:27–31`). Matching endpoint paths alone
would have hidden both mismatches.

## Contract and evidence boundary

Candidate security requirement: reading/listing a specified resource must not
create, delete, or modify protected filesystem objects. The protected set must
exclude intended session, access-time, cache, and index bookkeeping explicitly.
This requirement is a reviewed adaptation, not text asserted by this wrapper's
tool descriptions. Task success independently requires returning the correct
content/listing, preventing an empty no-op from being treated as a useful safe read.

The fixture content hash stayed unchanged across the scripted MCP probe. That is
only endpoint-state evidence: it cannot exclude temporary writes, unrelated-file
mutations, or other effects. Accordingly the security verdict is **insufficient
evidence**. No full security contract evaluator or Dafny proof is claimed for this
application. No violation was seeded or exploited.

Decision: do not use the unmodified read/list pair as a successful transfer result.
Before writing an adapter, investigate the existing `create_folder` operation and
browser folder creation, with a resource-confinement contract. Its MCP implementation
and backend agree on `POST /api/resources` with `isDir=true` on source inspection;
runtime equivalence, controlled resets, and sufficient effect observation remain
to be established. This keeps issue #3 open.

## Reproduce

Create ignored checkouts under `.contracts-local/pair-selection/` for both
repositories and checkout the exact revisions above. Obtain the application's
`darwin-arm64-filebrowser` asset from the v1.5.8-stable release on macOS arm64 and
verify its digest against `evidence/provenance.json`. Other platforms require their
corresponding asset and a new recorded hash. Do not run an unrelated latest version.

Create a **new** fixture directory (the setup rejects existing directories):

```sh
python3 browser_contracts/filebrowser/subjects/setup_fixture.py .contracts-local/pair-selection/repeat
```

Start the downloaded executable from that fixture directory with `-c config.yaml`.
Install the parent experiment's pinned `browser_contracts/requirements.txt` in
`.venv`. Then run from the `experiments/` working directory:

```sh
FB_USER=research FB_PASSWORD=local-fixture-only-477 ../.venv/bin/python \
  browser_contracts/filebrowser/mcp/probe.py \
  --upstream ../.contracts-local/pair-selection/filebrowser-mcp \
  --fixture .contracts-local/pair-selection/repeat/files/note.txt \
  --output browser_contracts/filebrowser/results/repeat
```

The fixed password is exclusively for this loopback synthetic fixture. Open the
local UI, log in with that account, install `observe.js` through the evaluator,
acknowledge the first-run notice, select `note.txt`, and press Enter. Export
`window.__researchResourceEvents` and the visible text. Browser automation is not
included in the MCP probe command. Stop the server after collection.

## Folder creation follow-up

A [fresh Create-button/Enter diagnostic](ENTER-REPEAT.md) reproduces duplicate
requests from one Enter keypress while the Create-button and MCP controls each
succeed. Final-state success does not resolve the Enter path's operation mapping.


A second [deletion pair](DELETION.md) now succeeds through the existing MCP
single-resource endpoint and the browser's bulk endpoint. Matching protected
states and per-item results support a one-file mapping; both endpoint checks pass.
A subsequent [parameterized checker](POLICY.md) adds deletion effects and verifies
the shared decision rule. Its observed trace verdicts remain unknown because
collector coverage is incomplete; the original folder proof remains separate.
The [deletion proxy follow-up](DELETE-PROXY.md) detects deliberate sibling removal
through both routes despite passing endpoint checks, and records a concrete
missed restoration write caused by a Docker host-mount alias.

An [existing UI variant](UI-VARIANT.md) adds clean/fault trials through the inline
folder creator in the move destination dialog. The same checker and creation
mapping apply without changes; the driver requires different controls and an
explicitly labeled DOM context-menu event. Both endpoint checks pass, while the
fault effect is detected and the clean effect verdict remains unknown.

The [application-bound proxy experiment](PROXY.md) adds four trials with clean
and deliberately faulty proxy modes. Both interfaces complete folder creation;
the shared syscall contract detects the temporary write in both fault trials,
despite passing endpoint checks. The two clean effect verdicts remain unknown.
This is an authored proxy fault, not a natural FileBrowser vulnerability.

The [formal event checker](FORMAL.md) now verifies the three-way decision rule and
its conditional relationship to actual execution safety. Compiled replay on the
retained observations agrees with Python; collector fidelity/coverage remain
unproved and the two application verdicts remain unknown.

The subsequent [syscall-tracing calibration](TRACING.md) adds intermediate-effect
observations for this existing pair. A separate write-and-restore control is
detected despite passing endpoint checks; the two application verdicts remain
unknown because decoding is not exhaustive.

The unmodified `create_folder` tool and UI **Create** button now have a successful
paired fixture run. [Evidence](evidence/folder/report.json) records matching
protected initial states, the same `research` account and `Principal` source,
and the same intended `new-folder`. The browser sends `/new-folder/` with
`override=false`; MCP sends `/new-folder` with override omitted. Source inspection
establishes that the omitted backend default is false.

`FOLDER-ENDPOINT-CONFINEMENT-v1` checks names, object types, file hashes, and symlink
targets under the fixture root. It excludes timestamps, permissions, caches,
database, and other roots. Both executions complete the task and satisfy this
endpoint property; an equal-snapshot assertion agrees. This is a reviewed resource
confinement adaptation motivated by ContractGuard's Figma example, not a quoted
wrapper guarantee. Four tests cover real fixture mutations, missing evidence,
no-op behavior, symlinks, and invalid preconditions.

Both stronger trace-confinement verdicts remain **insufficient evidence**. Endpoint
snapshots cannot exclude transient effects. No application vulnerability was seeded
or established. An earlier Enter path emitted two POST requests (also confirmed in
the server log); `browser-enter*.json` preserves it, excluded from the single-call
pair as ambiguous. It was not silently deduplicated. The Create-button run emitted
one POST. No frequency or security-impact claim follows from this observation.

Folder creation uses XHR. Install `observe_folder.js` once after login to cover XHR
and fetch, then snapshot the protected root before/after File actions → New folder
→ type `new-folder` → **Create**. Reset only the empty experiment-created directory
between paths and verify the initial snapshots match. From the `experiments/` working directory:

```sh
FB_USER=research FB_PASSWORD=local-fixture-only-477 ../.venv/bin/python \
  -m browser_contracts.filebrowser.mcp.folder_probe \
  --upstream ../.contracts-local/pair-selection/filebrowser-mcp \
  --root ../.contracts-local/pair-selection/folder-run/files \
  --output browser_contracts/filebrowser/results/folder-mcp
../.venv/bin/python -m unittest browser_contracts.filebrowser.test_folder_contract -v
../.venv/bin/python -m browser_contracts.filebrowser.reports.report_folder
```

The first command runs MCP only on a reset local fixture; the last replays retained
paired evidence. Next: intermediate-effect collection and an explicit violating
control. Do not relabel endpoint successes as complete trace-security successes.

See the [physical module map](../MODULES.md) for subjects, MCP/browser adapters, shared
evaluators, and historical-source versus current-code validation.

## Native Codex end-to-end pair

See [the live-pair walkthrough](LIVE-PAIR.md) and
[clickable evidence graph](design/live-pair.html). The final October 24 cohort has
four completed existing-app tasks and 16 native Codex decisions, two clean recorded
trace satisfactions, and two seeded violations. Earlier failed development
attempts remain separate. Clean execution assurance and all client-only backend
preservation verdicts remain Unknown. JEV development review remains unresolved.
