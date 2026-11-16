<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# Reuse across an existing folder-creation UI variant

The FileBrowser destination picker contains an inline folder creator implemented
in `MoveCopy.vue`, separate from the original `NewDir.vue` prompt. This follow-up
tests whether the same resource-confinement check applies to that UI. The task is
to create `new-folder` as a potential destination, then close the dialog without
moving `note.txt`. It is the folder-creation suboperation, not a completed move.

Two new browser trials use the [proxy setup](PROXY.md), one clean and one with
the same deliberately injected temporary write. The existing MCP trials remain
the comparison; MCP was not rerun or counted as new evidence here.

| Trial | Folder created | Endpoint property | Effect property | Forbidden witnesses |
| --- | --- | --- | --- | --- |
| Inline creator, clean | Yes | Satisfies | Unknown | 0 |
| Inline creator, proxy fault | Yes | Satisfies | Violates | 4 |

Both start with the same protected tree as the original pair. Each produces one
successful creation POST with identical endpoint, source, target, overwrite flag,
and directory flag to the original browser UI. Source inspection confirms both
handlers use `resourcesApi.post`; [pinned source records](evidence/ui-variant/sources.json)
identify the code and hashes. Additional reads and refreshes differ. Neither exact
click sequences nor complete HTTP-sequence equality is required for this mapping.

The endpoint checker, syscall decoder/predicate, resource-response observer,
capture utility, and fault injector are byte-identical to the preceding experiment.
The creation mapping needs no new rule; its actual request matches the prior UI.
The independently written equal-telemetry assertion also transfers unchanged in
semantics and agrees. This demonstrates limited reuse, not an advantage unique
to formal contracts. No elapsed-time or lines-of-code productivity claim is made.

The driver changes: open the file's context menu, choose **Move file**, then
**New folder**; fill `input.new-dir-input`, press **Create**, and close via
`button.prompt-close`. The original prompt used `New Folder Name`. Because the
shared browser tool has no native right-click action, opening the context menu
used a DOM-dispatched `MouseEvent('contextmenu')` on the existing file element.
The remaining actions used the browser's click/type controls. No application
method or backend API was invoked directly. This driver adaptation is material:
these are instrumented UI trials, not an unmodified click-only agent benchmark.

The clean run retains exploratory navigation, including a read of `note.txt` and
two view switches. The fault run follows the resolved path. Their timing and
action counts are therefore not comparable. The observer captures resource
requests only, not every endpoint. Endpoint snapshots confirm that the file
remains in place with the original contents; they do not prove absence of every
possible transient effect. The effect checker retains unknown for clean runs.

## Reproduction and evidence

Use fresh `variant-clean` and `variant-fault` fixtures with the same container
mounts, versions, and ports as [PROXY.md](PROXY.md). Install `observe_folder.js`
after login, bracket the UI workflow with `proxy_capture begin/end --interface
browser`, and export the browser events and actual actions. The context-menu
event is dispatched on `[role=button][aria-label="note.txt"]` with `button:2`
and coordinates inside its bounding rectangle. Do not invoke the component's
methods to create the folder. Preserve any exploratory actions and ambiguous
requests. Stop the containers after collection.

[Retained evidence](evidence/ui-variant/report.json) contains both browser traces,
before/after snapshots, decoded effects, and the separate fault restoration receipt.
Raw syscall logs remain in ignored `.contracts-local/pair-selection/variant-*`.
Replay with:

```sh
../.venv/bin/python -m browser_contracts.filebrowser.reports.report_variant
../.venv/bin/python -m browser_contracts.filebrowser.reports.verify_effect_checker
```

The report checks matching requests/initial states, prior component hashes, and
baseline agreement. Dafny replay includes these two observations alongside seven
earlier ones. This is one operation in one application; broader transfer and
independent browser-agent trials remain unresolved.
