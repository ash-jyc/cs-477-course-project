# Living research paper

[Overleaf project](https://www.overleaf.com/project/6ad8d8cd726a39d4c0204f8a)
 · [LaTeX source](main.tex) · [Sync record](overleaf.json)

This is the working paper for the current browser/MCP security-contract question.
The rendered files in `paper/proposal/` retain the earlier composition scope. This draft
reports completed evidence and labels planned experiments explicitly.

The central framing is **task-level behavioral contracts**: tasks authorize
behaviors and effects on protected resources; allowing a button, tool, or function
does not authorize all of its downstream effects. Keep the abstract concise and
high level. Explain operation mapping, observation limits, and experiment details
in later sections, distinguishing this framing from demonstrated capabilities.

## Build and update

From the repository root, with Tectonic installed:

```sh
python3 paper/build.py
```

This generates the pilot, cumulative FileBrowser, MCP approval/effect, and browser approval/effect tables from retained reports,
validates the reviewed FileBrowser trial registry and source/evidence hashes, records evidence
hashes, compiles `paper/build/main.pdf`, and packages `paper/build/overleaf-import.zip`.
Use `--sources-only` to generate the upload bundle without a local TeX installation.
The bundle contains no upstream source code or credentials. It imports into Overleaf
with `main.tex` as the main document and standard pdfLaTeX compilation.

After each meaningful PoC:

1. Preserve commands, versions, source identity, observations, and independent
   ground truth beside the experiment. Record negative and unresolved results too.
2. Update methods, results, abstract, and limitations together. Check that the
   new finding advances the pinned question. Do not count tests as independent
   experimental trials or seeded faults as naturally occurring vulnerabilities.
3. Regenerate the paper and inspect the changed table/text and compiled PDF.
4. Sync through the Overleaf Git remote, not the browser editor. Clone the project
   once, then fetch and inspect it before each update. Reconcile any remote edits
   with this local draft. Copy the four generated bundle files into the clone,
   inspect the diff, commit, and push. Fetch again and compare hashes before
   updating `overleaf.json`. A successful push verifies source transfer, not an
   Overleaf compile; record compile status only when it is actually checked.

The Overleaf project uses its Git remote at
`https://git.overleaf.com/6ad8d8cd726a39d4c0204f8a`. Keep the clone outside this
repository and do not store credentials here. There is no background sync service.
If synchronization or remote verification is unavailable, record that state and
continue local research without claiming the paper is synced.

## Next evidence milestones

| Milestone | Question it resolves | Evidence to add |
| --- | --- | --- |
| Existing operation pair (issue #3) | Does reuse extend beyond our authored pair? | Pinned deployment, existing UI and MCP paths, inputs/authority/default/effect comparison |
| Paired source-backed run (#4–5) | Can the same reviewed property evaluate both paths? | Raw boundary observations, normalized evidence, independent outcome, unknown handling |
| UI variation and baseline (#6–7) | What is reused beyond equally informed assertions? | Property/mapping/driver edits, coverage, false alarms, missed violations, unresolved cases |
| Browser-agent trials (#7) | How does actual agent behavior affect binding and coverage? | Separate agent task success from operation conformance and task security |

An upstream MCP run without an existing browser counterpart can be useful intermediate
evidence, but cannot close the first milestone. Keep the ongoing goal active while
these empirical questions remain unresolved.

## Repository organization

Current experiments and their datasets live in `../experiments/`. The builder
runs evidence validation from that workspace; generated evidence keys remain
relative to it. The earlier proposal is in [proposal/](proposal/README.md), with
current research notes in [working-notes.md](proposal/working-notes.md).
