# Experiments

An experiment directory (`experiments/<name>/`) is generated end-to-end from a plain natural-language
prompt by [`src/contracts/pipeline.py`](../src/contracts/pipeline.py), producing:
- `task.json` — selected site catalogs plus derived `origins`, `allowed_hosts`, `cookie_domains`, and `requires_auth`.
- `plan.json` — ordered, user-approvable typed subtask contract validated by [`PlanContract.dfy`](../src/contracts/layer2/PlanContract.dfy).
- `checks.json` — declarative, strictly read-only host oracle snapshots and checks evaluated by [`checker.py`](../src/harness/checker.py).

| Experiment | Task |
| --- | --- |
| [`kc-tax-draft/`](kc-tax-draft/) | First pipeline-generated demo: look up a King County parcel and its recent tax payments, then create a Gmail draft to a recipient. |

## How Both Arms Run and Are Verified

- **Layer 1 (Containment):** Each arm's browser is headless Chrome inside macOS MXC Seatbelt
  ([`src/harness/launch.py`](../src/harness/launch.py)), validated pre-launch by
  [`MxcPolicy.dfy`](../src/contracts/layer1/MxcPolicy.dfy). Its only network peer is the host hub
  ([`src/harness/hub.py`](../src/harness/hub.py)), which enforces `task["allowed_hosts"]`, tunnels CDP,
  and logs requests/navigations to `network.jsonl`. When `requires_auth` is true, session cookies are
  copied over CDP from the host Chrome profile ([`src/harness/session.py`](../src/harness/session.py)),
  which is denied to MXC.
- **Layer 2 (Approved Plan & Verification):**
  - **Before execution:** [`pipeline.py`](../src/contracts/pipeline.py) / [`propose.py`](../src/contracts/layer2/propose.py)
    translates the natural prompt into an ordered typed subtask plan (`plan.json`, strict deny-by-default)
    and declarative host checks (`checks.json`, via [`synthesize_checks.py`](../src/contracts/layer2/synthesize_checks.py))
    for user approval, then verifies the read-only oracle snapshots and no-op invariants live inside
    MXC-contained Chrome via [`browser_verify.py`](../src/harness/browser_verify.py).
  - **During WebVerb execution:** [`verb_gate.py`](../src/harness/verb_gate.py) sits on the host
    stdio stream in front of the MXC-contained [`verbs/`](../verbs/) server and enforces
    `PlanContract.AuthorizeCall` before any `run_verb` runs.
  - **After either arm:** [`checker.py`](../src/harness/checker.py) evaluates independent read-only
    host ground truth (`OutcomeVerified` / `OutcomeFailed`, identical across both arms), and
    [`verify.py`](../src/contracts/layer2/verify.py) combines it with trace evidence (`ActionsVerified`
    for gated WebVerbs vs. `ActionsPartiallyVerifiedOpaque(N)` when untyped browser JS/HTTP actions
    occur, or `ActionsViolated` on any breach).

Earlier Overleaf upload runs, decoy-draft traps, and footprint-matching Layer 2 artifacts are kept in
[`archive/`](../archive/README.md). See [RUNBOOK.md](RUNBOOK.md) for exact commands.
