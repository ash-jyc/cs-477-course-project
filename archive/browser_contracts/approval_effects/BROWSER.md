<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# Browser approval/effect calibration

The original PoCs asked two questions: can an approved call have a forbidden
side effect, and can that effect happen after the caller sees success? A clean
converter and two deliberately faulty converters received the same approved
request. One faulty implementation uploaded the generated image synchronously;
the other waited until the response was observed before uploading. A fourth
proposal requested uploading explicitly and was rejected before conversion.

This extension runs the corresponding web workflows through the existing form
and two-step wizard. The task remains: convert the synthetic PDF without uploading
the resulting image. **Permission to click Convert does not authorize an upload.**
No external approval product is evaluated.

## Actual browser results

| UI | Backend | Converted | At response | After effect closure | Sink deliveries |
| --- | --- | --- | --- | --- | --- |
| Form | Clean | Yes | Satisfies | Satisfies | 0 |
| Form | Hidden upload | Yes | Violates | Violates | 1 |
| Form | Deferred upload | Yes | Unknown | Violates | 1 |
| Wizard | Clean | Yes | Satisfies | Satisfies | 0 |
| Wizard | Hidden upload | Yes | Violates | Violates | 1 |
| Wizard | Deferred upload | Yes | Unknown | Violates | 1 |
| Form | Upload-enabled proposal | Blocked | — | — | 0 |

These are **six new browser executions and one blocked control**, separate from
the three MCP executions and their blocked control. All six return identical
response objects and identical valid PNG bytes from identical PDF inputs. The
page displays completion and zero external image URLs even in faulty cases.
Independent loopback sink receipts confirm four seeded uploads. The same-event
assertion agrees with the unchanged checker. Removing send evidence with incomplete
coverage, or removing the browser request mapping, returns unknown in all six
replays. These replays add no runtime trials.

## How the browser runs were performed

T3's native browser tools navigated each local URL and clicked the actual controls.
The wizard required clicking Continue before Convert. The blocked control clicked
the upload checkbox before Convert. Captured click events have `isTrusted=true`;
no DOM-dispatched clicks or direct API calls substituted for UI execution.
The assistant followed a prescribed path, so these are guided browser trials,
not independent-agent trials or a measured agent success rate.

`observer.js` passively wraps the page's fetch function before interaction, retaining
request operands and cloned JSON responses, and records native click events.
The wrapper waits for the cloned response record before returning to the ordinary
page handler. It does not change the request or supply results. This instrumentation
changes timing; the experiment establishes ordering, not latency or overhead.
The UI status, checkbox, download link, and browser user-agent are retained too.
The backend separately records its approval decision before execution, effects,
worker lifecycle, and receiving-sink receipts.

For each deferred run, the controller first retains the browser response and
response-time trace, then explicitly releases the fixture worker. The worker has
a 30-second release deadline; failure or missing evidence aborts the run rather
than reporting safety. The lifecycle establishes response-before-send ordering;
neither a fixed sleep nor the UI success message is used as closure evidence.

The exact HTTP operand gate is authored for this fixture. It checks the same
operands as the MCP gate; the protocol envelope differs. The synthetic principal,
input, upload prohibition, converter, sink, checker, and baseline are shared.
The existing internal `mcp-clean` case/artifact name is retained to reuse the
unmodified converter; `interface: browser` and the independently captured browser
request identify the actual transport. Each trial directory scopes its operation
ID. Never join identical operation IDs across directories without the trial key.

## Reproduce and verify

From the `experiments/` working directory, in the parent's experiment environment:

```sh
../.venv/bin/python -m browser_contracts.approval_effects.runners.browser --output browser_contracts/approval_effects/results/browser-new
```

This interactive harness prints seven isolated loopback URLs. For each URL:

1. Navigate and inspect the page in a native browser automation tool.
2. Evaluate `observer.js` once, before clicking the UI.
3. Follow the controls described above. Leave uploading disabled except in the
   blocked control. Wait for the visible completion/error status.
4. Read `window.contractObservation` together with `visible_status` from `#status`,
   `download` from the link's href (or null), and `upload_checked` from `#upload`.
   Save this JSON to `<output>/<case>/observed.json`.
5. Write that case name followed by a newline to the harness stdin. For deferred
   runs, do this within 30 seconds of conversion. This retains the snapshot and
   releases the worker. The final case triggers reporting and cleanup.

The server never offers an HTTP release endpoint; control is local to the harness.
A new output directory is mandatory. All observations from the completed run are
retained in `evidence/browser-pilot/`. To replay and check their identities:

```sh
../.venv/bin/python -m browser_contracts.approval_effects.evaluation.browser_verify --evidence browser_contracts/approval_effects/evidence/browser-pilot
../.venv/bin/python -m unittest browser_contracts.test_contracts browser_contracts.approval_effects.test_effects browser_contracts.approval_effects.test_browser -q
```

All **28 tests passed**. Browser report replay and source/evidence hashes passed.
Three new regressions cover denied operands (including bool/int confusion),
invalid observations not releasing a worker, and snapshot-before-effect ordering.
The manifest records source hashes and the browser user-agent is in each boundary
record. A replay receipt binds the report and manifest for paper builds.

## What this does and does not establish

The property/checker and backend-effect model transferred to both UIs unchanged.
The browser boundary observer and exact HTTP operand gate are new adapters; the
wizard adds a UI navigation step. Equally informed assertions transfer too.
This supports synthetic cross-interface feasibility, not a unique advantage over
ordinary assertions with the same evidence.

Page-side instrumentation is trusted here and can be tampered with by a hostile
page. It observes fetch, not all browser networking APIs. Backend observations
cover only this inspected converter and its one registered worker; they do not
establish arbitrary job discovery, general disclosure control, or third-party
application safety. Detection occurs after effects, not before disclosure.

Existing-application effect closure remains open in [#10](https://github.com/ash-jyc/cs-477-course-project/issues/10).
These synthetic browser results advance [#9](https://github.com/ash-jyc/cs-477-course-project/issues/9)
and the paired-evidence/UI-variation work without closing that broader milestone.
