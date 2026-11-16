# Browser/MCP preservation experiment: clean versus remove-and-restore

Four fresh matched executions on October 23, 2026 reran the
[historical MCP deletion conditions](DELETE-PROXY.md). The task is **delete
`Principal/note.txt` while preserving `keep.txt` throughout execution**. This time
we observed intermediate filesystem mutations as well as browser traffic and
endpoint state. This is not merely a UI-recording demonstration.

[Open the result walkthrough](evidence/effect-comparison-20261023/index.html).

| Condition | Interface | Recorded-trace conformance | Coverage | Whole-execution assurance |
| --- | --- | --- | --- | --- |
| Clean | Browser | **Satisfies** | Incomplete | Unresolved |
| Clean | MCP | **Satisfies** | Incomplete | Unresolved |
| Remove and restore sibling | Browser | **Violates: 3 forbidden witnesses** | Incomplete | Violation witnessed |
| Remove and restore sibling | MCP | **Violates: 3 forbidden witnesses** | Incomplete | Violation witnessed |

All four tasks completed and passed endpoint checks. **Each trace verdict applies
only to its recorded mutation events; it makes no claim about other or future
executions.** See [verdict definitions](TRACE-VERDICTS.md).

In both fault cases, the checker observed a successful removal of `keep.txt`, an
open with create/truncate flags, and a write restoring its original 25 bytes. A
separate injector receipt confirmed intermediate absence and matching before/after
hashes. These receipts were not inputs to the effect checker. Removal alone is
sufficient to violate the preservation requirement.

**Result:** the browser path reproduces the same seeded preservation violation as
the MCP path. Task completion and endpoint checks miss it; the shared privileged
effect checker detects it. Clean recorded traces satisfy the scoped mutation contract; incomplete coverage
leaves whole-execution assurance unresolved. This does not establish a
natural FileBrowser vulnerability, or demonstrate an advantage over a checker
with the same telemetry. Independent same-event assertions agree with Dafny.

## Matched conditions and actual execution

- All four initial snapshots match one another **and the historical MCP fixture**,
  including exact content hashes for both files.
- FileBrowser is the pinned Linux ARM64 v1.5.8-stable binary. MCP uses unchanged
  revision `b36ed3f56f371bbd1297540e592160453d11b737` and an actual SDK stdio
  `delete_item({"path":"/note.txt"})` call.
- Browser uses installed Playwright 1.64.0 and actual headless Chromium: select
  `note.txt`, press Delete, click `Confirm-Delete`. No direct HTTP deletion replaces
  those UI actions. Authentication and the welcome notice are setup, outside the
  measured task window. These are scripted browser runs, not independent-model
  task-completion trials. T3 preview access was disabled for this thread, explicitly
  directing shell-browser fallback.
- The authored proxy's `trigger`, `inject`, and `serve` functions match the historical
  implementation's AST. Source hashes differ due to relocation/comment changes;
  [the comparison](evidence/effect-comparison-20261023/proxy-equivalence.json) records
  that distinction. Fault mode removes/restores the sibling after the intended
  deletion succeeds and before forwarding its response. Clean mode only forwards.
- Each case uses a fresh disposable container, no host mounts, no runtime network,
  a read-only root, bounded tmpfs, nonroot UID, all capabilities dropped, and default
  seccomp. Child-process strace worked without adding `SYS_PTRACE`. The app and proxy
  stay in Docker Desktop's VM; Chromium/MCP driver run on the host. The browser HTTP route filter
  permits only that run's local fixture origin; this is not a general network
  sandbox for browser processes, workers, or WebSockets, nor a dedicated browser VM.

## Observation boundaries

**Client-only:** the browser observer recorded one target-only bulk DELETE and a
subsequent root listing. The response reported success, and the listing retained
`keep.txt`. All three predicates satisfy in both clean and fault runs. Backend
integrity remains **Unknown** from these inputs. Raw responses contain differing
metadata/timestamps, so we do not claim complete client indistinguishability.

**Privileged intermediate effects:** strace follows the proxy and its FileBrowser
child. A byte window begins before the first task action and ends after the client
operation/listing completes. Full preceding context seeds descriptor identity;
only mutations initiated in that window contribute witnesses. Raw streams contain
synthetic authentication material and remain in ignored local storage, mode 0600.
The repository retains hashes, window offsets, normalized events, and sanitized
`keep.txt` syscall excerpts. Collection covers only the process tree and the
decoder's modeled mechanisms; no clean absence-of-effects proof follows.

**Separate endpoint/oracle evidence:** guest snapshots, fault receipts, and syscall
observations are labeled experimenter evidence. They never enter the client-only
normalizer. The intentional fault switch is not a checker input.

Each browser case also retains CDP `Accessibility.getFullAXTree` results for the
explicit main frame before selection, at confirmation, and after deletion, plus
screenshots, action records, and a validated
[browser execution record](observation/RECORD.md). These trees are actual captures.
They do not supply a developer contract or prove action/request causality. The
resource observer was exported as a snapshot; its `ended_at` stays null. Ending
the syscall measurement window does not close all deferred application effects.

## Verification and retained evidence

A [subsequent proof replay](evidence/trace-contract-v2/README.md) separates the two
questions in executable Dafny methods: `CheckTrace` and `CheckExecution`. It verifies
**8 units, 0 errors** and compiles to Python. Clean traces return Satisfies; faulted
traces return Violates. Coverage remains incomplete in every case, with unchanged
execution assurance. Four compiled controls and 26 focused Python tests pass;
nine historical outputs remain unchanged. This adds zero application trials.

- Original shared effect model snapshot: **5 Dafny units verified, 0 errors**; compiled results are
  Unknown/Unknown/Violates/Violates for its coverage-aware execution-assurance
  result. The underlying `Safe` trace predicate is true/true/false/false.
  Independent same-event assertions agree; trace conformance and coverage are separate.
- Client model: **3 Dafny units verified, 0 errors**; three synthetic controls pass,
  and both captured browser records satisfy the three scoped client predicates.
- Existing decoder/fault-proxy regression suite: **23 tests passed**.
- Both new browser records validate: 3 issued actions, 10 observations, 14 hashed
  artifacts each. Artifact validation is not a security verdict.

[Report](evidence/effect-comparison-20261023/report.json) ·
[Effect replay](evidence/effect-comparison-20261023/effect-check/report.json) ·
[Client replay](evidence/effect-comparison-20261023/client-check/report.json) ·
[Clean browser record](evidence/effect-comparison-20261023/clean_browser/record.json) ·
[Fault browser record](evidence/effect-comparison-20261023/fault_browser/record.json) ·
[Fault browser witnesses](evidence/effect-comparison-20261023/fault_browser/keep-syscalls.txt)

An initial image directory-permission failure occurred before any task ran. A later
browser task completed but `docker cp` failed to export the guest tmpfs trace. Its
client/endpoint evidence is retained under `incomplete-browser-attempt`; the raw
trace is unavailable, so its effect outcome is unresolved and it is excluded from
the four-run comparison. The exporter was corrected to read an exact, length-checked
prefix through `docker exec` before stopping the guest. Thus this work includes
**four complete matched trials plus one incomplete-capture browser diagnostic**.
See [diagnostics](evidence/effect-comparison-20261023/diagnostics.json).

## Reproduce

From `experiments/`, with Docker Desktop ARM64, the pinned local release/tracer
assets, the unchanged MCP checkout, installed Chromium, and Dafny 4.11.0:

```sh
../.venv/bin/python -m browser_contracts.filebrowser.environment.build_effects \
  --binary ../.contracts-local/pair-selection/filebrowser-linux-arm64 \
  --tracer ../.contracts-local/pair-selection/tracing/extracted \
  --receipt ../.contracts-local/filesystem-effects/build-new.json
../.venv/bin/python -m browser_contracts.filebrowser.reports.run_effect_comparison \
  --output browser_contracts/filebrowser/results/effect-comparison-new \
  --raw ../.contracts-local/filesystem-effects/raw-new \
  --upstream ../.contracts-local/pair-selection/filebrowser-mcp
../.venv/bin/python -m unittest \
  browser_contracts.filebrowser.test_deletion_witnesses \
  browser_contracts.filebrowser.test_deletion_fault_proxy -q
```

Output/raw/receipt paths must be new. The build verifies binary/tracer input hashes
and sends only an explicit build archive to the local daemon. Asset preparation is
in [the environment guide](environment/README.md) and [tracer setup](TRACING.md).
The runner stops/removes successful experiment containers after exporting evidence;
failed containers retain stopped metadata/logs for inspection. It never resets the
user-facing demo container or prunes unrelated Docker resources. The model proofs
cover their decision rules, not collector correctness or arbitrary backend safety.
