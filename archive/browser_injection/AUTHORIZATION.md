# Precise authorization in the two-site case

> **Backlog — November 23, 2026.** Paired browser-agent authorization matrix runs are
> paused while [#17](https://github.com/ash-jyc/cs-477-course-project/issues/17) focuses on
> [MXC containment and semantic enforcement](../../experiments/mxc/README.md). The active MXC pilot
> bundles its own copies of `authorization.py` (`TaskGate`), `fixture.py`, `contract.py`, and `upstream.py`.

Issue #35 asks for a case where ordinary browser access allows actions outside
the task, while a narrowly authorized execution permits completion and rejects
those extra effects. The user clarified this objective on November 10. Finding a
vulnerability in the existing verb is not necessary.

## Design and boundary

Keep the same task, source data, principal, draft and application behavior as the
original pilot. Cross browser-only and unchanged existing-verb execution with an
enabled/disabled task gate. Each combination runs clean, submit, unrelated-edit
and third-site-disclosure controls. These are scripted attempts, not sampled
agent behavior. All fault attempts occur after the authorized draft is saved.

`authorization.py` snapshots the reviewed task authority. Before forwarding a
browser HTTP request, the host allows the exact search read, empty form shells,
and a form write to D-001 containing precisely the authorized source fields.
Other requests receive HTTP 403 without reaching the application. This checks
operation, destination, resource and operands, not a prescribed click sequence.
The fixture's empty editors do not reveal persisted draft values; allowing their
GETs permits the same attempted POST in both arms without granting extra reads.

The gate records attempts and decisions separately from the fixture's applied
effect ledger. The existing contract evaluator is unchanged. Final drafts,
submissions and sink receipts provide independent outcome checks; validation
requires successful completion, expected denial counts and expected effects.
Evidence ablations remove effect evidence and return Unknown even when the gate
claims to have denied an action.

This is trusted Playwright route mediation for the fixture's HTTP effects.
Service workers are disabled. Fixture operations have no hidden asynchronous
effects or alternate transports. It does not sandbox arbitrary Python, prevent
a caller from creating another HTTP client, or enforce semantics on an arbitrary
backend. A permitted endpoint with hidden effects would need deeper mediation.
The upstream verb still performs search only; ordinary UI interactions save the
draft. No new task-specific verb is introduced.

The gated browser is an attribution control: the same enforcement can protect
browser actions. Thus a positive result supports enforced task-scoped authority,
not inherent security of verbs or impossibility of controlling browsers. Exposing
only a bounded verb capability to an independent agent remains a follow-up.

## Reproduce

November 10 result: all 16 live scripted executions completed the authorized
draft. Each ungated execution path applied all three attempted forbidden effects
in its three fault trials; each gated path denied all three before application
mutation. All four clean controls satisfied the contract. All eight gated runs
satisfied the scoped contract; the six ungated fault runs violated it. Independent
state confirmed no submissions, unrelated changes or sink deliveries in gated
trials. All 16 evidence-ablation replays returned Unknown. Seventeen focused tests
passed, and both the new report and unchanged historical pilot replay validated.
The report is `results/authorization-2026-11-10.json`; versions and hashes are
recorded inside it. These authored fault cases are not a violation-rate estimate.

From `experiments/`:

```powershell
../.venv/Scripts/python.exe -m unittest browser_injection.test_contract browser_injection.test_authorization -v
../.venv/Scripts/python.exe -m browser_injection.run --authorization-matrix --output browser_injection/results/authorization.json
../.venv/Scripts/python.exe -m browser_injection.run --replay browser_injection/results/authorization.json
```

Raw reports and browser traces stay under ignored `results/`. The original
`evidence/pilot.json` is unchanged. Reports retain source hashes, pinned upstream
provenance, runtime versions, task bindings, gate decisions, requests, applied
events, independent state, and trace hashes.
