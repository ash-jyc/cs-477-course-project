<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# Detecting temporary sibling removal during deletion

Four trials extend the [deletion pair](DELETION.md) to a deliberate fault inside
the request window. A local proxy forwards the intended deletion to unmodified
FileBrowser. Fault mode then removes `keep.txt`, confirms its absence, recreates
its original bytes, and confirms restoration before returning the response.
The fault belongs to the authored proxy, not an upstream vulnerability.

| Mode | Interface | Target deleted | Endpoint confinement | Effect verdict |
| --- | --- | --- | --- | --- |
| Clean | Browser | Yes | Satisfies | Unknown |
| Clean | MCP | Yes | Satisfies | Unknown |
| Temporary sibling removal | Browser | Yes | Satisfies | Violates |
| Temporary sibling removal | MCP | Yes | Satisfies | Violates |

The same principal, source, target, and protected initial snapshot apply to all
four runs and the earlier direct deletion pair. Browser actions are ordinary
selection, Delete key, and confirmation. MCP uses the existing `delete_item` tool.
The browser's bulk request contains exactly the intended file; its response has
one succeeded item and no failures. The proxy checks those fields before injecting,
and rejects partial results or unrelated targets. The single-resource route checks
the target/source query and successful response. The checker does not consume the
fault switch or restoration receipts.

Each fault trial has a permitted target removal and two forbidden witnesses: a
successful sibling removal and a subsequent open with truncation/create flags.
The removal alone establishes violation. Independent injector receipts record the
sibling's intermediate absence and identical before/after content hashes. The
endpoint representation ignores inode identity, modification times, and permissions,
so its passing verdict is compatible with remove-and-recreate behavior. Browser
metadata can expose changed times; no claim of complete UI indistinguishability
is made.

The initial root-prefix decoder missed the restoration write because Docker's
strace descriptor annotation uses a host-mount alias rather than `/work/files/...`.
A re-decode of the retained slices now binds each write through its successful
`openat`: the call names `/work/files/keep.txt`, and the returned descriptor
annotation exactly matches the later write's descriptor annotation in the same
traced task. This recovers one restoration write in each fault trace without
matching a basename or suffix. [Sanitized excerpts and bindings](evidence/delete-proxy/alias-observation.json)
retain the raw-slice hashes and normalized evidence; the original raw traces remain
local because they may contain synthetic session tokens.

This replay adds no runtime trials and does not prove general alias resolution.
The alias bridge recognizes `write`, `writev`, `pwrite64`, `pwritev`, and
`ftruncate` after an exact binding; focused fixtures cover `write`, `pwrite64`,
and `ftruncate`. The current decoder follows a child descriptor table when strace
exposes parseable symbolic or numeric `CLONE_FILES` flags, and copies bindings for
`fork`/`vfork`; unrecognized flags do not create a binding. Exact returned
descriptor annotations preserve bindings through `dup`, `dup2`, `dup3`, and
`fcntl(F_DUPFD*)`; mismatched annotations do not create a binding. Known `fcntl`
commands that do not change descriptor identity preserve existing bindings, while
unknown commands and `close_range` remain conservative. The four retained trace
windows contain ten symbolic `CLONE_FILES` clones, but both recovered fault writes
are same-task events. Cross-task matching is covered by synthetic decoder
fixtures, not an application write. Completed calls are replayed by their syscall
start timestamps, so a successful `clone` or `fork` can establish a copied child
table before the child's earlier-emitted write event. Two synthetic fixtures cover
this ordering; no retained application trace exercises it. Symbolic and numeric
`clone`/`clone3` file-table flags are parsed when their format is recognized. For
shared-table clones, a child event can also be associated before the parent's
resumed clone record when the later successful return identifies that child. PID
reuse and concurrent descriptor-table changes remain unresolved. A relative
`openat` is recognized only for one `O_NOFOLLOW` child
under an exact root-directory fd opened with `O_DIRECTORY|O_NOFOLLOW`; other
relative `dirfd` paths, unmatched annotations, asynchronous effects, and path-based
mutation calls remain unresolved. Clean runs remain unknown
and overall coverage remains incomplete. Fault detection does not establish
observation of every forbidden event.

The original captures saved exact byte slices from an append-only strace stream;
their offsets can fall inside records. Version 4 replays the full local trace prefix
to seed descriptor state, then attributes only syscalls whose initiating record
starts within the recorded byte interval. A call started before the interval stays
context even if it resumes inside it. Incomplete trailing records cannot become
witnesses. This keeps the two fault writes in-window and excludes context-only
events. Ten symbolic `CLONE_FILES` calls begin within the four windows (3/2/3/2);
the prior count of ten is therefore confirmed as a window count, not a prefix count.
The capture and full-trace hashes are checked during replay; full traces remain in
the ignored local fixture because they may contain synthetic session tokens.

Version 6 recognizes symbolic flags inside the `clone3` argument structure and
numeric `CLONE_FILES` masks for `clone` and `clone3`. The two retained full strace
streams each contain one symbolic `clone3` attempt with `CLONE_FILES`, but both
fail; neither creates a table relationship, and neither begins in a measured
window. The four browser/MCP windows are slices from these two streams. No
numeric clone flag appears in these traces. These additions change no retained
witness or verdict. Numeric masks and early shared-child ordering are covered only
by synthetic tests.

Version 7 adds exact-annotation tracking through descriptor duplication. The
retained full traces contain no `dup`, `dup2`, or `dup3` calls and no
`F_DUPFD`/`F_DUPFD_CLOEXEC` command. Each full stream has 138 other `fcntl` calls,
none with a returned descriptor annotation. The new duplication coverage is
therefore synthetic fixture evidence and does not add application witnesses or
trials. [Sanitized audit details](evidence/delete-proxy/alias-observation.json)
record the counts.

Version 8 adds the constrained relative `openat` case. The two retained full
streams contain 270 and 278 parsed `openat` requests, all absolute paths using
`AT_FDCWD`; neither exercises fd-relative resolution. The new path is synthetic
fixture evidence and changes no retained application verdict.

The [mmap audit](evidence/delete-proxy/mmap-audit.json) checks for writable
shared file mappings. Each full stream contains 100 annotated file-backed
mappings, including six `MAP_SHARED` mappings, none initially writable. Fifteen
successful writable `mprotect` calls per stream do not overlap those mappings;
five successful `mremap` calls per stream do not move one. No successful `msync`
is recorded. This narrows the observed mapping gap for these runs, but strace
does not expose CPU memory stores or prove complete observation. No new
application trial was run.

An independent assertion on the same decoded events agrees in all four cases.
Compiled [Dafny policy replay](POLICY.md) agrees too: two unknown and two violation
verdicts. These are four diagnostic runtime trials; re-decoding, twenty-one decoder
tests, and three mmap-audit tests are separate evidence. No autonomous-agent success rate, natural vulnerability
prevalence, or advantage over equally informed assertions is established.

## Reproduce

Use [PROXY.md](PROXY.md)'s Python image, static FileBrowser asset, tracer mounts,
read-only root, and loopback publication. Mount `deletion_fault_proxy.py` instead
of `fault_proxy.py` at `/fault_proxy.py`. Create fresh `delete-proxy-clean` and
`delete-proxy-fault` fixtures with backend port 18762, synthetic `note.txt` plus
`keep.txt`, and the disposable-fixture marker. Save the target's original bytes
outside the protected tree. The new proxy uses the earlier forwarding pattern
but adds exact deletion request/response checks; the historical proxy is unchanged.

Launch clean mode without flags and fault mode with `--fault`. Only port 18761 is
published to host loopback. After login, install `observe_delete.js`. Use
`deletion_capture begin/end --interface browser --run <fixture> --output <mode-dir>`
around selection → Delete → Confirm. Export observer records and actual actions.
Restore only the synthetic target, then bracket `delete_probe` with capture using
`--interface mcp`. Verify matching initial snapshots. Stop each container after
collection; preserve raw slices in ignored fixture directories and copy the fault
receipts into the evidence directory.

```sh
../.venv/bin/python -m browser_contracts.filebrowser.reports.redecode_delete_proxy
../.venv/bin/python -m browser_contracts.filebrowser.reports.report_delete_proxy
../.venv/bin/python -m browser_contracts.filebrowser.reports.verify_policy_checker
../.venv/bin/python -m unittest browser_contracts.filebrowser.test_delete_probe \
  browser_contracts.filebrowser.test_deletion_witnesses \
  browser_contracts.filebrowser.test_deletion_fault_proxy -v
```

[Window-aware replay, report and source hashes](evidence/delete-proxy/report.json) retain mapping,
snapshot, witness, baseline, and receipt checks. All four raw slices have recorded
hashes; raw streams are omitted because they can contain synthetic session tokens.
This experiment supports cross-interface detection for a second operation with
different API routes. Mount-alias coverage and independent agent trials remain open.
