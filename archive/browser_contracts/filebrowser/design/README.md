# Accessibility-bound filesystem contract design

Open [the interactive design](index.html) for the flowchart and technical examples.
It is self-contained HTML with no external scripts, fonts, or runtime dependencies.
Serve this directory with `python3 -m http.server 8766 --bind 127.0.0.1` and open
`http://127.0.0.1:8766/` (choose another port if occupied).

## Semantic architecture map

Open [the clickable research atlas](semantic-contracts.html) for the October 24
sketch translated into a graph: task authority, MCP/browser semantics, explicit
binding, execution records, and formal checking. Select a node for examples and
limitations, or switch between retained clean, faulted, and client-only results.
This is a standalone Atlas-style display, not a live Atlas graph integration.
The controls illustrate evidence; they do not run the verifier.

## Display artifacts kept in this repository

- [Interactive HTML](index.html): self-contained maintained design document.
- [Browser traffic diagram](browser-traffic.svg): standalone graphic for step 3.
- [Example recording](fixtures/client.json): authored raw request/response data.
- [Accessibility snapshot](fixtures/accessibility.json) and
  [developer declaration](fixtures/declaration.json): authored inputs.

The local viewer serves a copy of the HTML; this directory is the maintained
source. These files are repository-local and not ignored. They have not been
committed or pushed by this change.

## Step 3 in plain language

The agent performs the UI action. A recorder saves the outgoing delete request,
the server’s reply, and the later listing request/reply. Step 4 parses those raw
records; step 5 checks the resulting values. The reply is evidence of what the
server reported, not proof of every internal action. The current integration uses
an authored example recording; correlating an actual selected accessibility node,
click, and resulting traffic remains pending.

![Browser request and response sequence](browser-traffic.svg)

## Contract and authority

The user authorizes deletion of `Principal/note.txt` while preserving `keep.txt`
throughout execution. A developer declaration describes intended behavior; it
cannot expand that authority. Accessibility role, name, description, and state
anchor the selected control to a separately reviewed, versioned declaration.
They are not a complete security specification or proof of implementation behavior.
Keep accessible descriptions useful to people; publish the machine contract
separately rather than embedding its entire schema in an ARIA description.

The supported declaration `file-delete-client-v1` explicitly names the resource,
protected siblings, accessible control, and three executable client obligations:
request target scope, acknowledgement target, and subsequent listed names. Backend
preservation remains a task obligation with an Unknown verdict under this boundary.
These are narrow task-instance checks, not a general method or button allowlist.

## Implemented pipeline

1. Python's [capture_tree](../evaluation/accessibility_contract.py) requests
   `Accessibility.getFullAXTree` for an explicit frame on a supplied CDP session.
   This is a collector integration point; no browser is launched by this pilot.
2. `bind` matches a unique nonignored control's role/name/description exactly to
   [the declaration](fixtures/declaration.json), validates disabled state, checks
   the selected node and snapshot digest, and compares resource/preservation scope
   with the user task. Missing or ambiguous inputs return `unknown`; a different
   resource returns `unauthorized`. There is no prose-to-policy translation.
3. [The pilot](../reports/accessibility_pilot.py) binds the authored AX fixture and
   then passes the authored client record into the existing replay pipeline.
4. [Python normalization](../evaluation/client_observations.py) validates explicit
   request/response/listing mappings. [Dafny](../evaluation/formal/ClientObservationChecker.dfy)
   defines the decision rules, verifies them, and compiles them into Python.
5. Generated Python evaluates the normalized values. Receipts retain binding,
   fixture hashes, normalized evidence, verifier logs, and checker/source hashes.

The three JSON files here are **authored study fixtures**, not captured upstream
FileBrowser declarations or accessibility trees. Historical browser recordings do
not have corresponding AX snapshots; we do not retrofit these fixtures onto them.
The HTML scenario controls illustrate expected boundaries; they do not execute
Dafny or constitute additional trials.

## Validation and reproduction

From `experiments/`, with the existing Python environment and Dafny 4.11.0:

```sh
../.venv/bin/python -m unittest \
  browser_contracts.filebrowser.test_accessibility_contract \
  browser_contracts.filebrowser.test_client_observations -v
../.venv/bin/python -m browser_contracts.filebrowser.reports.accessibility_pilot \
  --output browser_contracts/filebrowser/results/accessibility-new
```

The output directory must not exist. The October 23 authored integration run
verified 3 Dafny units with 0 errors; generated Python passed 3 synthetic controls.
The fixture bound successfully and satisfied all three client-record predicates.
Backend integrity remained Unknown. The focused Python suite passed 22 tests.
This does not add to the historical runtime-trial denominator.

## Live integration tracking

See the [TODO list](TODO.md) and [GitHub issue #12](https://github.com/ash-jyc/cs-477-course-project/issues/12).
The [disposable application environment](../environment/README.md) now provides
a real FileBrowser UI with guest-only synthetic files. The [recorded UI evaluation](../BROWSER-INTERACTION.md) now exercises real
interaction and replays actual client records. Full AX/declaration binding remains pending.

## Remaining integration requirements

- Bind publisher identity and declaration version to a trusted application origin.
  The current adapter does not authenticate developer authorship.
- Capture and bind task/run/frame/action/request identities and temporal context.
  A snapshot digest identifies bytes, not freshness or action causality.
- Handle explicit cross-frame coverage, capture failures, navigation, concurrent
  actions, and deferred work. A frame-specific AX tree is not whole-browser coverage.
- Expand observation coverage only with measured instrumentation. Current fetch
  records are a subset, and response/listing checks cannot establish hidden effects.
- Keep backend traces in a separate experimenter oracle. A Dafny proof of the
  decision rule does not verify the adapters, website, or backend implementation.
- A future submit gate requires its own enforcement design. This offline checker
  neither prevents actions nor rolls them back.

See [the client-only pilot](../CLIENT-OBSERVATIONS.md) for retained-record results
and [the CDP API](https://chromedevtools.github.io/devtools-protocol/tot/Accessibility/#method-getFullAXTree)
for the capture interface. Browser-based visual QA and live capture were not run.

## Native Codex pair (October 24)

[Live-pair graph](live-pair.html) now links real Codex decisions, actual native
FileBrowser AX captures, screenshots, task binding receipts, normalized effects,
and Dafny-generated Python. Unlike the authored pilot above, this cohort has four
live model-driven executions of the existing MCP/browser pair. The declaration is
still researcher-authored. See [results and limitations](../LIVE-PAIR.md), including
earlier failed attempts, incomplete coverage, and unresolved JEV review.
