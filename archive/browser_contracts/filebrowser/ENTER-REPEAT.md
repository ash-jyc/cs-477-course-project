<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# Create button versus Enter: fresh diagnostic

On October 22, 2026, three new executions used the pinned native macOS
FileBrowser binary, unchanged MCP wrapper, and a fresh synthetic fixture.
The binary digest matches the earlier provenance. Each execution started with
the same protected snapshot and absent `new-folder`; only the empty directory
created by the preceding trial was removed during reset.

| Path | Creation requests | HTTP result | Folder created | Endpoint confinement |
| --- | --- | --- | --- | --- |
| Existing MCP tool | 1 in server log | 200 | Yes | Satisfies |
| Browser Create button | 1 | 200 | Yes | Satisfies |
| Browser Enter key, once | 2 | 200 and 409 | Yes | Satisfies |

The earlier duplicate-Enter observation reproduces. Browser response telemetry
and independent server-log excerpts agree on the two requests. Their recorded
completion order is 409 then 200; this does not establish initiation order.
The Enter path remains excluded from single-operation mapping despite its
successful final state. The two mapped controls bring the registry to 18 trials;
the third execution is retained as a separate diagnostic.

Source inspection suggests a concrete explanation: `NewDir.vue` submits on
`keyup.enter`, while `Prompts.vue` clicks the primary action on Enter `keydown`.
The former does not reject a submission when `creating` is already true.
We did not instrument handler dispatch or modify upstream code, so this remains
a source-supported explanation rather than proven runtime attribution.

The browser driver used ordinary T3 preview clicks, typing, and one keypress;
JavaScript only installed response observation and exported evidence. This was a
prescribed diagnostic, not an independent agent benchmark. One attempt per path
does not estimate duplicate-submission frequency. No security violation or
upstream exploit is established. All three complete-effect verdicts remain
unknown: Docker was stopped, so this native run had no syscall tracing.

## Reproduce

Follow the native setup in [README.md](README.md) with a fresh fixture and the
pinned binary on loopback port 18761. Run `folder_probe` against the fresh root,
using a new output directory. Verify the before/after snapshots, remove only its
empty `new-folder`, and verify restoration of the initial snapshot. Log in to
the browser, acknowledge the first-run notice, and reload the file listing.

Install `observe_folder.js` once after each page reload. Snapshot the root,
then use File actions → New folder → type `new-folder` → Create. Export
`window.__folderEvents` and visible text, and take the final snapshot. Reset the
empty folder and reload, reinstall observation, and repeat using Enter once.
Retain all requests without deduplication. Stop the fixture server afterward.

Replay this retained evidence without starting the application:

```sh
../.venv/bin/python -m browser_contracts.filebrowser.reports.report_enter_repeat
../.venv/bin/python -m unittest browser_contracts.filebrowser.test_folder_contract -v
python3 ../paper/build.py
```

[The report](evidence/enter-repeat-20261022/report.json) checks equal initial
states, exact browser operation parameters, request multiplicity/statuses, MCP
success, and the unchanged shared endpoint checker. Equal-snapshot assertions
agree. Four endpoint-checker tests passed. Evidence and checker hashes are retained;
raw server logs and the disposable fixture remain ignored. Setup retries are
recorded in provenance and did not add measured application operations.
