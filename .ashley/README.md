# Ashley Development workspace

> **Historical workspace:** the figures and standalone HTML snapshot reflect the
> November 8 study. They have not been regenerated for the November 23 MXC focus.
> Use the current [research plan](../paper/mxc/RESEARCH.md),
> [evaluation plan](../paper/mxc/EVALUATION.md) and [roadmap](https://github.com/ash-jyc/cs-477-course-project/issues/20)
> for active work. Linked older sections are retained as collapsed history.

The November 23 source-link check preserved the 18 previously valid anchors.
Three existing anchors remain stale: `Observed evidence and verification` in
the FileBrowser policy guide, and `Check` / `RelateToExecution` in its Dafny source.
The November 8 validation record below does not describe the current checkout.

This repository's `workspace.json` uses `ashley-development/v1` from the
Research Hub / Atlas MVP repository. It is for Ashley's **Development** view,
not the Reading upload format or connected Atlas viewer.

For immediate browsing, open [the standalone Ashley UI](../paper/mxc/ashley.html).
It bundles the actual Ashley Development viewer with a read-only source snapshot:
figures, document navigation, code references and search work without a server.
Editing and chat require the live app and are disabled in this snapshot.
Regenerate from the MVP repository with:

```powershell
uv run python C:/Users/ajchen8/repos/cs-477-course-project/.ashley/export.py C:/Users/ajchen8/repos/mvp
```

Configure the Ashley service with this checkout as `--development-root`, then
open `/apps/ashley/development.html` on that service. Keep its existing Paperviz
environment configuration. See the MVP repository's `docs/ashley-local.md`.

From the MVP repository, validate the files and exact source anchors with:

```powershell
uv run python -m research_pane.development_workspace C:/Users/ajchen8/repos/cs-477-course-project
```

The three figures cover the shared-contract goal and containment subgoal, evaluation sequence,
and existing proof baseline. Select **Existing Dafny checker** in the third
figure to follow the design passage into `Check` and `RelateToExecution`.
The two new design documents are editable in Ashley; code is read-only.

The manifest exposes only five declared source files. It includes no credentials,
private browser data or generated claim annotations. Proposed MXC components have
document references only; no MXC results or implementation links are invented.

Validation on November 8, 2026: 3 figures, 14 nodes, 0 stale/unavailable links.
The existing Ashley service is configured for another repository. The standalone
UI is checked separately and does not reconfigure that service.
