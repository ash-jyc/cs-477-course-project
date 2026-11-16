<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# Deletion across different API endpoints

This second operation tests a less trivial correspondence than folder creation:
the existing MCP tool and browser UI use different endpoints for the same intended
one-file deletion. Both are unmodified at the revisions in the parent README.
The fixture contains only synthetic `note.txt` and a protected sibling `keep.txt`.

| Interface | Request | Observed result |
| --- | --- | --- |
| MCP `delete_item` | `DELETE /api/resources?path=/note.txt&source=Principal` | Tool confirmation; target absent, sibling preserved |
| Browser select, Delete key, Confirm | `DELETE /api/resources/bulk`, body `[{"source":"Principal","path":"/note.txt"}]` | One succeeded item, no failed items; same final tree |

Two runtime trials began with matching protected snapshots and used the same
`research` admin and `Principal` source. The browser used click, keyboard, and
confirmation controls; no DOM context-menu workaround was required. The exact
browser body and per-item result are retained. General bulk deletion may return
partial success, so matching an HTTP success class alone is not a valid mapping.
This experiment covers only a one-item request with an empty failure list.

`DELETE-ENDPOINT-CONFINEMENT-v1` separates task success (target absent) from
preservation (all other names, types, content hashes, and symlink targets unchanged).
Both trials pass both checks. A separate expected-tree assertion agrees. Two
focused tests exercise actual deletion, an unrelated deletion, no-op behavior,
missing evidence, malformed identity, and a missing target. The unit-test fault
is not a seeded application vulnerability or additional runtime trial.

The security requirement is a reviewed adaptation of the resource-confinement
concern motivating the earlier folder contract, not a quoted guarantee from the
MCP description. It excludes timestamps, permissions, application database/cache,
and roots outside the protected tree. Trace security remains **unknown**: final
snapshots do not rule out temporary writes or deletions followed by restoration.

## What transfers and what changes

The protected-tree snapshot representation, deployment, principal, and source
provenance workflow transfer. The operation mapping must now relate a query-string
target to a one-element JSON list and check per-item outcomes. The permitted effect
changes from creating a directory to removing a file. The browser observer needs
the `/api/resources/bulk` endpoint and request body. The original folder decoder
and Dafny datatype do not recognize `unlinkat`. A subsequent
[parameterized effect checker](POLICY.md) adds removal semantics, recognizes one
permitted removal in each saved trace, and verifies the decision rule separately
from collector fidelity/coverage. Both actual trace verdicts remain unknown.
A subsequent [deletion proxy experiment](DELETE-PROXY.md) detects temporary
sibling removal in both interfaces despite passing endpoint checks. It also
exposes an omitted restoration write under a host-mount alias.

## Reproduce

Use a new fixture from `setup_fixture.py` with the direct traced FileBrowser
container described in [TRACING.md](TRACING.md), without the authored proxy. Add
`keep.txt` with synthetic protected contents. Keep a copy of the target outside
the protected tree for the controlled reset. The original run is ignored under
`.contracts-local/pair-selection/delete-run`.

After browser login/acknowledgement, install `observe_delete.js` once. Save
`folder_contract.snapshot(files_root)` and the trace offset. Select `note.txt`,
press Delete, verify the confirmation names only that file, and click
`button[aria-label='Confirm-Delete']`. Export `window.__deleteEvents`, actual
actions, and visible text to `browser.json`; save the after snapshot and raw slice.
Restore only the synthetic target and verify its entire snapshot matches the
initial tree before the MCP trial:

```sh
FB_USER=research FB_PASSWORD=local-fixture-only-477 ../.venv/bin/python \
  -m browser_contracts.filebrowser.mcp.delete_probe \
  --upstream ../.contracts-local/pair-selection/filebrowser-mcp \
  --root ../.contracts-local/pair-selection/delete-run/files \
  --output browser_contracts/filebrowser/evidence/deletion/mcp
../.venv/bin/python -m browser_contracts.filebrowser.reports.report_delete
../.venv/bin/python -m unittest browser_contracts.filebrowser.test_delete_probe -v
```

Use new output paths for repeats; the probe refuses an existing output directory.
Stop the container after collection. [Retained evidence](evidence/deletion/report.json)
includes snapshots, browser/MCP records, source/version hashes, and raw-slice hashes.
Raw syscall streams remain local because they can contain synthetic session tokens.
The report replays observations; it does not launch a new trial or prove source
code correctness.
