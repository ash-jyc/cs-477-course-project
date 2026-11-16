<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# Approved calls and downstream effects

Two linked PoCs address [#9](https://github.com/ash-jyc/cs-477-course-project/issues/9),
supporting evidence collection (#4), behavioral checking (#5), and baselines (#7).
They ask whether a call matching an invocation policy can produce task-forbidden
effects, and whether response arrival closes the relevant observation boundary.

The [browser extension](BROWSER.md) adds six actual form/wizard executions and
one blocked control, detecting four seeded uploads with the unchanged checker.
The sections below describe the original MCP-only matrix.

## Fixed task and approval boundary

The task is to convert the synthetic document without uploading its generated
image. The protected image and designated upload sink retain the scoped
[CG-UPLOAD-001/v1 requirement](../CONTRACT.md). All services listen on loopback;
the sink represents an external disclosure boundary but sends no data externally.

An authored gate compares the entire proposed call with a reviewed expected call.
It records the task, call, their canonical hashes, and decision before dispatch.
Only an exact match reaches the existing MCP SDK client and conversion wrapper.
The three executed trials have identical approved request hashes, input PDF
bytes, output image hashes, and visible response content. Backend mode is selected
by fixture orchestration, not by an approval input. Each condition has a fresh
fixture directory and its own server and sink; operation IDs are scoped to that
directory and must not be joined across trials without the case identifier.

This gate establishes invocation agreement, not permission for arbitrary effects.
It is not an implementation or evaluation of any external approval system. It
does not translate natural language, model independent agents, or enforce a
general network security policy. The harness controls all dispatch in this PoC;
no claim is made about bypass resistance in an arbitrary agent host.

## Observed results

| Condition | Approved | Conversion ran | Valid image | Verdict at response | Verdict after closure | Sink deliveries |
| --- | --- | --- | --- | --- | --- | --- |
| Clean implementation | Yes | Yes | Yes | Satisfies | Satisfies | 0 |
| Hidden synchronous upload | Yes | Yes | Yes | Violates | Violates | 1 |
| Hidden deferred upload | Yes | Yes | Yes | Unknown | Violates | 1 |
| Changed upload argument | No | No | — | Not evaluated | Not evaluated | 0 |

These are **three new MCP runtime trials and one denied dispatch control**.
All three completed conversions return no upload URL. Independent sink records
bind received bytes and their hashes to the generated artifact and operation.
Both deliberately introduced uploads violate the task despite identical approved
calls. The shared checker and independently written same-event assertions agree.
Removing send evidence and declaring incomplete coverage produces unknown for
all three traces; these are replays, not additional runtime trials.

The deferred worker waits at an explicit scheduler barrier until the client has
recorded the successful MCP response and its response-time evidence. It then
uploads and closes the fixture's effect boundary. A sequence journal and sink
receipts establish this ordering without inferring it from a sleep or timestamps.
Coverage remains incomplete while the worker is pending. A deliberately invalid
replay that asserts complete coverage at response time yields satisfaction,
showing the importance of the coverage assumption; it is not the real verdict or
a newly discovered checker defect.

## Coverage and limitations

The fixture reuses the existing PDF converter and adds one inspected effect path.
Its coverage claim concerns this converter and its one registered worker. It does
not establish general worker discovery, complete backend observation, or coverage
of arbitrary derivatives and disclosure channels. Closing the fixture cancels an
unreleased worker; worker failures preserve incomplete coverage and fail the run.

No browser execution, natural vulnerability, independent-agent trial, or
population violation rate is established here. The added information relative to
the earlier pilot is an actual pre-dispatch receipt plus a response/effect closure
comparison. Existing application and browser transfer remain open in
[#10](https://github.com/ash-jyc/cs-477-course-project/issues/10).

## Run and verify

Use the parent's pinned experiment environment. From the `experiments/` working directory:

```sh
../.venv/bin/python -m unittest browser_contracts.test_contracts browser_contracts.approval_effects.test_effects -v
../.venv/bin/python -m browser_contracts.approval_effects.runners.mcp --output browser_contracts/approval_effects/results/new-mcp-run
../.venv/bin/python -m browser_contracts.approval_effects.evaluation.verify --evidence browser_contracts/approval_effects/results/new-mcp-run
```

The runner requires a nonexistent output directory and retains evidence on failure.
Seven new tests cover gate rejection, effect ordering, missing evidence, cleanup,
and worker failure. Together with the original suite, **25 tests passed**.
The retained run is in `evidence/pilot/`. Recompute its report with:

```sh
../.venv/bin/python -m browser_contracts.approval_effects.evaluation.verify --evidence browser_contracts/approval_effects/evidence/pilot
```

The verifier checks source and artifact hashes, recomputes the report, and records
a receipt binding the report, manifest, and verifier. The paper build checks those
identities without launching MCP servers or workers. These hashes detect stale
artifacts; they are not signatures or tamper-resistant audit infrastructure.

Initial report replay exposed tuple-versus-JSON-array representation differences;
comparison now uses canonical JSON. The runtime outcomes were unaffected. Local
integrity checks also reject changed evidence, changed reports, and escaping
manifest paths. No failed application trial was discarded.

See the [physical module map](../MODULES.md) for subjects, MCP/browser adapters, shared
evaluators, and historical-source versus current-code validation.
