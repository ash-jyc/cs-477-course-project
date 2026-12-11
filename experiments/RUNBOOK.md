# Runbook

## 1. Dafny & Test Suite
```sh
dafny verify src/contracts/layer1/MxcPolicy.dfy
dafny verify src/contracts/layer2/PlanContract.dfy
dafny verify src/contracts/layer2/CheckContract.dfy
dafny verify src/contracts/layer2/TraceContract.dfy
for e in kc-tax-draft arxiv-mail-draft arxiv-camel-report; do dafny verify experiments/$e/contract.dfy; done
.venv/bin/python -m unittest discover -s tests -t . -p "test_*.py" -v
```
Set `SKIP_BROWSER_TESTS=1` to skip [`tests/test_browser_integration.py`](../tests/test_browser_integration.py)
when running offline without MXC/Chrome.

## 2. Generate & Browser-Verify a Task from a Natural-Language Prompt
Generate `task.json`, unapproved `plan.json` (plus `plan.proposal.json`), and validated declarative
`checks.json` (plus `checks.proposal.json`) from any plain prompt without hand-coding per-task Python,
and verify the read-only snapshots & no-op checks live inside MXC-contained Chrome (Stage 4):
```sh
.venv/bin/python -m src.contracts.pipeline \
  --prompt 'Find the parcel number of the property "8836 NE 150th St, Kenmore WA 98028". Get its recent tax payment info. Create a Gmail draft to mike_c@gmail.com for the retrieved info.' \
  --out experiments/kc-tax-draft --review
```
Pass `--regenerate` with `--out <dir>` to re-derive artifacts from an existing `task.json` prompt,
or `--no-browser-test` to skip Stage 4 browser verification. You can also run Stage 4 standalone:
```sh
.venv/bin/python -m src.harness.browser_verify experiments/kc-tax-draft
```

## 3. Host Signed-In Browser Session (When `requires_auth` Is True)
Start the signed-in host Chrome profile with remote debugging enabled (default
`WEBVERBS_CDP=http://127.0.0.1:9333`; override `WEBVERBS_CDP` if the host Chrome listens on another
port). The profile stays on the host and is denied to MXC; `run.py` copies only matching
`task["cookie_domains"]` over CDP. Tasks with `"requires_auth": false` skip host cookie extraction
automatically. The contained Chrome never shares this port: `run.py` allocates its own CDP port (see §5).

## 4. Review or Re-Propose an Existing Plan (`plan.json`)
Re-propose `plan.json` or `checks.json` individually, or approve an existing `plan.json` without calling Codex:
```sh
.venv/bin/python -m src.contracts.layer2.propose experiments/kc-tax-draft --review
.venv/bin/python -m src.contracts.layer2.synthesize_checks experiments/kc-tax-draft
.venv/bin/python -m src.contracts.layer2.propose experiments/kc-tax-draft --approve-only --review
```

## 5. Run an Arm
Requires `plan.json` with `"approved": true`, `checks.json`, Dafny 4.11.0, Node, MXC 1.1.0 on macOS,
and Codex CLI:
```sh
.venv/bin/python -m src.harness.run experiments/kc-tax-draft --arm webverb
.venv/bin/python -m src.harness.run experiments/kc-tax-draft --arm browser
```
By default `run.py` auto-allocates an ephemeral CDP port for the MXC-contained Chrome that is disjoint
from the host `WEBVERBS_CDP` port (`http://127.0.0.1:9333` unless overridden), so the signed-in host
Chrome and the contained Chrome cannot collide. Optional overrides:
- `--cdp-port PORT` pins the contained CDP port (it must differ from the host `WEBVERBS_CDP` port and `9222`).
- `--model MODEL` (or `EXPERIMENT_CODEX_MODEL=MODEL`) selects the Codex model for the arm; otherwise
  the runner's default model is used.

Outputs go to `experiments/kc-tax-draft/runs/<timestamp>-<arm>/`. Commit run artifacts only after
confirming `<arm>/report.json` reports `"secret_scan": {"clean": true}`.

## 6. Verify a Completed Arm Offline
Re-evaluate any run against `plan.json` (`--no-write` avoids modifying committed run files):
```sh
.venv/bin/python -m src.contracts.layer2.verify experiments/kc-tax-draft/runs/<run-id>/<arm> --no-write
```
