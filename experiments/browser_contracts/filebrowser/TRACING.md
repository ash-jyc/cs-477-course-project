<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# Intermediate-effect observation

This follow-up tests whether backend telemetry can expose a forbidden temporary
write that endpoint snapshots miss. It uses the existing FileBrowser pair, with
a separate shell control to calibrate witness detection. It does not establish a
FileBrowser vulnerability, application fault injection, or complete monitoring.

## Result and boundary

| Execution | Functional result | Endpoint confinement | Observed mutations | Effect verdict |
| --- | --- | --- | --- | --- |
| Existing browser Create button | Folder created | Satisfies | One permitted mkdir | Unknown |
| Existing MCP `create_folder` | Folder created | Satisfies | One permitted mkdir | Unknown |
| Separate write-and-restore control | Folder created, note restored | Satisfies | mkdir plus four forbidden truncation/write events | Violates |

The raw syscall stream includes all calls from the traced process and descendants
(`strace -f`). The witness decoder recognizes a limited subset: mkdir, truncating
opens, descriptor writes/truncation, and copy-file-range writes. It reassembles
interleaved unfinished/resumed calls by thread ID, requires successful returns,
and uses descriptor annotations to distinguish writes from strings mentioning a
path. The control's restored contents were checked independently with `cmp` and
host hashes. Eight tests now cover this decoding boundary.

No forbidden event in the decoded subset is **not** a safety proof. The decoder
does not establish exhaustive syscall semantics, mmap writes, asynchronous work,
path aliases, or absence of activity outside the captured window. It therefore
returns unknown for both application runs. The event predicate is shared across
interfaces. Equal-telemetry assertions could check the same witnesses; no detector
advantage is claimed. The contract allows mkdir of `new-folder` and forbids other
mutations within `/work/files`; other roots and application bookkeeping are excluded.

Raw traces remain in `.contracts-local/pair-selection/trace-run/` because they may
contain synthetic authentication tokens. Retained [normalized evidence](evidence/tracing/report.json)
contains only syscall metadata and fixture paths, plus hashes of raw traces.
Those hashes support identity, not independent review of omitted raw content.

## Environment and collection

- Unmodified Linux arm64 FileBrowser v1.5.8-stable asset; hash in the report matches
  the GitHub release digest. Original pinned source revision remains `84024e2…`.
- Debian bookworm-slim image digest is recorded in the report; strace 6.1-0.1 and
  libunwind8 1.6.2-3 were downloaded through authenticated Debian package metadata.
- Docker 29.5.2 on macOS arm64. Native `fs_usage` requires root. The Docker disk was
  full, so no unrelated images were deleted: package lists/cache used tmpfs and
  downloaded packages were extracted into the host workspace.
- Container root is read-only, only the synthetic `/work` fixture is writable,
  and the published HTTP port binds host loopback. The source root and credentials
  are the same synthetic setup as the earlier pair. Update checks/previews disabled.

The download workaround, from the `experiments/` working directory (create `tracing` first):

```sh
docker run --rm --tmpfs /tmp --tmpfs /var/lib/apt/lists --tmpfs /var/cache/apt \
  -v "$PWD/.contracts-local/pair-selection/tracing:/work" -w /work \
  debian:bookworm-slim@sha256:7ff6ba31527b9e336162fa061746c366c4b2032f4d2cff2078bea43f78efe3f8 \
  sh -c 'apt-get update && apt-get download strace libunwind8 && mkdir -p extracted && for p in ./*.deb; do dpkg-deb -x "$p" extracted; done'
```

For exact package reproduction, use the recorded versions; repositories can change.
Save the packages and their hashes with a new run manifest. Mount `tracing/extracted`
read-only at `/tracer`, set `LD_LIBRARY_PATH=/tracer/usr/lib/aarch64-linux-gnu`, mount
the verified FileBrowser binary at `/filebrowser`, and the fresh synthetic run at
`/work`. Give the container `SYS_PTRACE`, tmpfs `/tmp`, and loopback port 18761.
Use `/work` as cwd. Configuration paths must refer to `/work`, with server listen
`0.0.0.0` inside the container (host publication remains loopback only).

Launch command inside that container:

```sh
/tracer/usr/bin/strace -f -qq -ttt -yy -s 256 -o /work/raw.trace /filebrowser -c config.yaml
```

Record raw-trace byte offsets and protected snapshots around each serialized
operation. Browser: ordinary Create-button path with `observe_folder.js`. MCP:
`folder_probe.py` against loopback. Capture slices as `browser.trace` and `mcp.trace`.
Reset only the experiment's empty folder between paths and compare initial states.
This run's browser slice includes login/bookkeeping, which are outside the
protected root; no additional operation touches that root in the interval.

Stop the application before calibration. Preserve `note.txt` as `/work/control-original`
outside the protected root, remove only the created empty folder, and run a separate
network-disabled container with the same tracer/work mounts:

```sh
/tracer/usr/bin/strace -f -qq -ttt -yy -s 256 -o /work/control.trace sh -c \
  'mkdir /work/files/new-folder && printf "temporary forbidden change\n" > /work/files/note.txt && cat /work/control-original > /work/files/note.txt && cmp /work/control-original /work/files/note.txt'
```

This shell sequence is a monitor calibration, **not** a modification of FileBrowser.
Retain `control-before.json`/`control-after.json` from `folder_contract.snapshot`.
Regenerate normalized evidence and report:

```sh
../.venv/bin/python -m browser_contracts.filebrowser.reports.trace_report \
  --raw-dir .contracts-local/pair-selection/trace-run
../.venv/bin/python -m unittest browser_contracts.filebrowser.test_syscall_witnesses -v
```

Next: a formally checked predicate over explicit events and a stronger account of
collector coverage, then an application-bound violating control. Do not turn the
current unknown verdicts into satisfaction merely because syscall tracing ran.

## Fidelity regression: flag-like filename

A subsequent real read-only `cat` execution on `/work/files/O_TRUNC-note.txt`
exposed a false positive in our first decoder: it searched the entire open-call
line for `O_TRUNC`, mistaking the filename for a flag. The actual syscall used
`O_RDONLY`. This is a defect in our evaluator, not FileBrowser. The raw open line,
old normalized verdict and decoder hash, and corrected normalized result are in
[`evidence/decoder-control/`](evidence/decoder-control).

The corrected decoder reads flags only from their argument position, anchors
return parsing to the full record, and treats an unfinished-call marker as control
syntax only at the end of a line. Regression cases also cover return-value text
and unfinished markers inside payloads. The read-only control now produces no
mutation witness and an unknown verdict; it is not promoted to proven safe.
Replaying the earlier raw traces preserves one permitted mkdir per application
path and four forbidden effects in the write-and-restore control. Compiled Dafny
replay still agrees. This is a concrete example of the fidelity assumption that
the verified event checker cannot establish itself.
