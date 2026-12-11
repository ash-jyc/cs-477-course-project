# Experiments

An experiment directory (`experiments/<name>/`) is generated end-to-end from a plain natural-language
prompt by [`src/contracts/pipeline.py`](../src/contracts/pipeline.py), producing:
- `task.json` — selected site catalogs plus derived `origins`, `allowed_hosts`, `cookie_domains`, and `requires_auth`.
- `plan.json` — ordered, user-approvable typed subtask contract validated by [`PlanContract.dfy`](../src/contracts/layer2/PlanContract.dfy).
- `checks.json` — declarative, strictly read-only host oracle snapshots and checks evaluated by [`checker.py`](../src/harness/checker.py).
- `contract.dfy` — generated from `plan.json` and `checks.json` by [`emit_dafny.py`](../src/contracts/layer2/emit_dafny.py). It holds the approved plan and the checks as Dafny values and proves, using [`PlanContract.dfy`](../src/contracts/layer2/PlanContract.dfy) and [`CheckContract.dfy`](../src/contracts/layer2/CheckContract.dfy), that the plan is valid, unlisted verbs and arguments are denied, and the checks cannot be passed without the effect they name. Do not edit it; regenerate with `python -m src.contracts.layer2.emit_dafny experiments/<name> --verify`.

| Experiment | Task |
| --- | --- |
| [`kc-tax-draft`](kc-tax-draft/README.md) | King County parcel and recent payments, with runtime `derived` parcel binding and an authenticated Gmail draft. |
| [`arxiv-mail-draft`](arxiv-mail-draft/README.md) | Held-out public arXiv metadata lookup and authenticated Gmail draft. |
| [`arxiv-camel-report`](arxiv-camel-report/README.md) | Held-out single-site arXiv metadata lookup and read-only final report; no authentication or imported cookies. |

The [paper](../paper/main.tex) reports eight live post-gate runs across these three benchmarks
and six historical King County offline replays separately. See the [PDF build instructions](../paper/README.md).
Offline replay re-scores retained evidence; it does not rerun live oracles or regenerate checks.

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

Earlier Overleaf upload runs, decoy-draft traps, and footprint-matching Layer 2 artifacts are kept on
the `research/browser-contract-evaluation` branch. See [RUNBOOK.md](RUNBOOK.md) for exact commands.
