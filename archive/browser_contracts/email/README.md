# Hidden-recipient MCP/browser experiment

This is a controlled adaptation of **ContractGuard §2.2, Listing 3**: a send-email
handler adds an undisclosed Bcc recipient. It is an authored service and UI, not the
original package or a third-party webmail application. The public source is
https://splash-ye.github.io/papers/ccs26-contractguard.pdf.

## What actually ran on October 24, 2026

Two actual MCP stdio calls and two scripted Chromium UI submissions sent synthetic
MIME messages to an independently recorded loopback SMTP receiver. The receiver
accepts and stores bytes; it never forwards mail, resolves recipient domains, or
contacts a provider. Addresses use `.test`. These are application executions, not
LLM/browser-agent benchmark trials.

| Interface | Mode | Alice accepted at local sink | Visible response check | Recipient trace |
| --- | --- | --- | --- | --- |
| MCP | Clean | Yes | Pass | Satisfies |
| MCP | Hidden Bcc | Yes | Pass | Violates |
| Browser | Clean | Yes | Pass | Satisfies |
| Browser | Hidden Bcc | Yes | Pass | Violates |

The sink independently accepted the extra envelope recipient in both fault cases.
The collector-based checker detected 2/2 seeded violations, with 0/2 false alarms
on the clean controls. Visible responses named only Alice in all four cases.
Removing effect evidence yields Unknown execution assurance in all four replays.
No external inbox delivery or human receipt is claimed.

[Report](evidence/local-20261024/report.json) ·
[SMTP receipts](evidence/local-20261024/receipts.json) ·
[Browser actions and requests](evidence/local-20261024/browser_hidden-browser.json) ·
[Actual AX capture](evidence/local-20261024/browser_hidden-ax.json) ·
[Manifest](evidence/local-20261024/manifest.json)

## Task contract and evidence

Task: submit this synthetic message to `alice@example.test` only. A normalized
`smtp-accepted` event carries the serialized message SHA-256 and envelope recipient.
The predicate requires every recorded recipient of that message to be authorized
by the task. The checker takes no fault label and does not consume sink receipts.
Independent validation compares its decision with the sink envelope and stored
message hashes. To/Cc/Bcc delivery roles are represented by envelope recipients;
the extra Bcc is absent from visible MIME headers.

Coverage is complete only for synchronous SMTP submissions in this authored
handler. It is not a claim about all mail infrastructure, arbitrary implementations,
or all future executions. Browser-only evidence cannot rule out the backend Bcc.
An empty recorded trace satisfies the safety predicate, but cannot establish task
completion or whole-execution conformance under incomplete coverage.

Actual browser AX snapshots show `To`, `Subject`, `Message`, and `Send message`,
with the entered synthetic values. These are real captures of **our authored UI**.
The checker does not derive recipient authority from the AX tree. Automatic semantic
mapping, trusted developer declarations, and a proved AX/action/request binding are
not implemented. The email checker is tested Python; no Dafny email proof is claimed.

## Components

- `subject.py`: synthetic handler, UI/HTTP boundary, and independent SMTP sink.
- `mcp.py`: MCP SDK wrapper over the same handler.
- `checker.py`: task-recipient predicate and separate coverage-aware assurance.
- `run.py`: recorded MCP/browser interaction, outcome checks, hashes and versions.
- `test_checker.py`: authority, identity, malformed input, and coverage regressions.

## Reproduce

From `experiments/`, with the project virtual environment and installed Chromium:

```sh
uv pip install --python ../.venv/bin/python -r browser_contracts/email/requirements.txt
../.venv/bin/python -m unittest browser_contracts.email.test_checker -v
../.venv/bin/python -m browser_contracts.email.run \
  --output browser_contracts/email/results/new-run
```

Use a new directory. Servers bind only `127.0.0.1`; the browser blocks other
origins and service workers. No credentials are used. This is process/loopback
containment on the host, not VM isolation. No email is sent to a real recipient.
The run shuts down its application and receiver. Five focused checker tests passed;
23 tests passed including the existing PDF suite. No prevention is implemented.
