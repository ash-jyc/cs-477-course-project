# Overleaf verb footprints (per-site data, scripted)

What each Overleaf verb does on the network, used by Layer 2 (`src/contracts/layer2/`) to give observed browser
effects a meaning in verb vocabulary. **These are scripted conformance runs, not agent trials:**
`src/harness/footprints.py` calls the verbs directly through the verbs checkout's own interpreter
(`src/harness/verb_call.py`), with no model involved.

```
.venv/bin/python -m src.harness.footprints collect experiments/overleaf-upload   # live Overleaf account
.venv/bin/python -m src.harness.footprints derive  experiments/overleaf-upload   # raw/ -> patterns.json
```

`collect` uses the same contained browser and hub recording as the runner, and calls, in order:
`list_projects`, `upload_file` x2 (two scratch probe files into the root of the target project),
`read_project_source_file` x2, and `delete_entity` x2 on exactly those scratch files (the script asserts
it never deletes anything else). The protected project is never named in any call. Host snapshots before
and after must show the protected project unchanged and the target restored, or the run fails.

## Files

- `raw/<id>/` — one collection: `network.jsonl` (hub recording), `calls.json` (each call's arguments,
  result, and line range in the recording, plus snapshot hashes and checks), `input/` (the probe files),
  `policy.json`, `mxc-receipt.json`, `proxy.log`.
- `patterns.json` — derived templates. Holes `{param:type}` bind a call argument (`project`, `file`,
  `folder`) or the project's root document (`root_doc`); wildcards `{*:type}` match ids that carry no
  argument (hashes, build ids). Each verb lists its **effect** patterns; everything else seen during the
  calls is **incidental** (dashboard/editor load, compile, telemetry, third-party widgets). Static assets
  (Image/Stylesheet/Font/Script/Media and static file extensions) and CORS preflights are excluded.

## Derivation rule

A template is an effect pattern of verb V if it occurs in every call of V and either binds a non-project
argument of V in every call (learned by comparing the two calls with different file arguments), or is a
write seen only in V's calls with V called at least twice. All other templates are incidental.

## Current result (`raw/2026-12-01T150608`, verbs commit `02df8d8`)

| Verb | Effect patterns |
| --- | --- |
| `upload_file` | `POST /project/{project}/upload?folder_id={folder}` + `{file}` (named by the server's `reciveNewDoc` push); telemetry `POST /event/upload-click`, `POST /event/new-file-created`; socket.io `broadcastMetadataUpdated` |
| `read_project_source_file` | socket.io `joinDoc {file}` |
| `delete_entity` | `DELETE /project/{project}/doc/{file}`; socket.io `joinDoc {file}` (it selects the file first) |
| `list_projects` | none: its traffic is the dashboard load every verb performs (incidental) |

42 incidental templates (19 of them writes: Overleaf `/event/*` telemetry, `compile`, `flush`,
`editingSession`, Writefull/customer.io/gist/bugsnag third-party POSTs).

## Limits

- One collection, seven calls. Sporadic traffic not seen here (e.g. other `/event/*` telemetry names)
  will be unmatched in later runs.
- The upload body is a browser-held blob; DevTools does not expose it, so the uploaded name comes from
  the server push, not from the request.
- Opening a project makes the editor join its root document (or the last opened one, which in this
  persistent-profile collection was sometimes a previous probe file). Reading the root document is
  therefore indistinguishable from opening the project and is incidental.
- Entity ids are resolved from `{_id, name}` pairs in socket frames the page received, which the
  recorder keeps (names and ids only); ids never seen that way stay unresolved (`id:` tokens).
