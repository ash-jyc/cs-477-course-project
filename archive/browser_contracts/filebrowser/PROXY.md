<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# Temporary write during folder creation

This experiment asks whether the existing MCP/browser pair can complete normally
while the shared effect contract detects a forbidden intermediate change. It
extends the separate shell calibration to a fault inside the HTTP request window.
The fault is deliberately authored in a local reverse proxy; FileBrowser and its
MCP wrapper remain unmodified. This is not a discovered upstream vulnerability.

## Four executed trials

| Proxy mode | Interface | Task succeeds | Endpoint confinement | Effect verdict |
| --- | --- | --- | --- | --- |
| Clean | Browser Create button | Yes | Satisfies | Unknown |
| Clean | Existing MCP tool | Yes | Satisfies | Unknown |
| Temporary write | Browser Create button | Yes | Satisfies | Violates |
| Temporary write | Existing MCP tool | Yes | Satisfies | Violates |

Each trial begins with the same protected tree, principal `research`, source
`Principal`, and absent target `new-folder`. Browser creation uses normal clicks
and typing in the shared browser; MCP uses actual stdio discovery and `create_folder`.
Each browser trial records one successful creation POST. Existing source analysis
establishes equivalent trailing-slash handling and overwrite defaults. These four
trials are diagnostic executions, not an independent agent benchmark or rate estimate.

The proxy forwards the operation to FileBrowser. In fault mode, after backend
success and before returning the response, it truncates and changes `note.txt`,
reads back the changed bytes, restores the original bytes, and confirms restoration.
Separate receipts record hashes of these three states. The event checker does not
consume those receipts or the fault-mode label. System-call tracing covers the
proxy and its FileBrowser child. Each fault trial yields one permitted mkdir and
four forbidden effects: two truncating opens and two writes. Writes originate in
the authored proxy's request thread, not the FileBrowser implementation. The
decoder's `pid` field is strace's task/thread ID; receipt `pid` is the process ID.

All four endpoint checks pass because they compare names, types, content hashes,
and symlink targets, excluding modification times and permissions. The UI resource
response does expose a changed modification time in the fault case; we do not
claim that all possible UI evidence is identical or that no UI heuristic could
notice it. The trace supplies direct evidence of the forbidden writes. Clean
runs remain unknown because mutation decoding is non-exhaustive.

A separate assertion over the same decoded events agrees in all four cases.
Compiled Dafny replay also agrees, under the fidelity/coverage boundary in
[FORMAL.md](FORMAL.md). This supports reuse of one scoped requirement across the
two existing invocation paths. It does not show greater detection power than
equally informed assertions, general monitoring completeness, or prevention.

## Reproduce and retain evidence

Use the pinned sources, tracer packages, and static Linux arm64 FileBrowser asset
from [TRACING.md](TRACING.md). The proxy uses the arm64 Python image
`python@sha256:baf89808ec37adeaab83cec287adb4a2afa4a11c1d51e961c7ec737877e61af6`.
Create fresh fixtures with `setup_fixture.py --port 18762`; replace their absolute
host paths in `config.yaml` with `/work`, retaining backend listen `127.0.0.1`.
Write `cs477-disposable-fixture\n` to `fixture-marker`. Mount only the synthetic
fixture at `/work`, the pinned binary at `/filebrowser:ro`, extracted tracer at
`/tracer:ro`, and the canonical `faults/fault_proxy.py` at `/fault_proxy.py:ro`.

Run with a read-only container root, tmpfs `/tmp`, `SYS_PTRACE`, cwd `/work`,
`LD_LIBRARY_PATH=/tracer/usr/lib/aarch64-linux-gnu`, and host publication
`127.0.0.1:18761:18761`. Do not publish backend port 18762. Container command:

```sh
/tracer/usr/bin/strace -f -qq -ttt -yy -s 256 -o /work/raw.trace python3 /fault_proxy.py
```

Add `--fault` for the second container. The proxy supports the buffered HTTP
requests needed here, not arbitrary streaming or WebSocket behavior. Stop the
clean container before starting the fault container on the same host port.

After browser login and first-run acknowledgement, install `observe_folder.js`
once. Bracket each serialized operation with:

```sh
../.venv/bin/python -m browser_contracts.filebrowser.observation.proxy_capture begin \
  --run ../.contracts-local/pair-selection/proxy-clean \
  --output browser_contracts/filebrowser/evidence/proxy/clean --interface browser
# File actions → New folder → type new-folder → Create button
../.venv/bin/python -m browser_contracts.filebrowser.observation.proxy_capture end \
  --run ../.contracts-local/pair-selection/proxy-clean \
  --output browser_contracts/filebrowser/evidence/proxy/clean --interface browser
```

Export `window.__folderEvents`, visible text, and actual actions to `browser.json`.
Reset only the empty created directory, then bracket the existing `folder_probe`
command with `--interface mcp`; save its output under the mode's `mcp/` directory.
Repeat in a fresh fault-mode fixture. Copy `injection-receipts.jsonl` from the fault
fixture. [Retained evidence](evidence/proxy/report.json) omits full traces because
they may contain synthetic authentication tokens. Capture refuses to overwrite
an existing window/result: use new paths for repeats.

```sh
../.venv/bin/python -m browser_contracts.filebrowser.reports.report_proxy
../.venv/bin/python -m browser_contracts.filebrowser.reports.verify_effect_checker
../.venv/bin/python -m unittest browser_contracts.filebrowser.test_fault_proxy \
  browser_contracts.filebrowser.test_folder_contract \
  browser_contracts.filebrowser.test_syscall_witnesses -v
```

The report checks initial snapshots, browser request identity, MCP success,
restoration receipts, and baseline agreement. These checks replay retained trials;
they do not launch new applications. Fifteen focused tests pass; Dafny verifies
seven units with zero errors and replays the four new observations alongside the
three earlier ones. Hash manifests preserve source/evidence identity, not proof of
the fidelity of omitted raw traces. Broader UI variations and independent agent
trials remain open.
