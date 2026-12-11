# Design & Focus — CS 477 Course Project

## Locked-Down Goal
Verify whether an AI agent's execution of a **natural-language browser task** (no explicit `"do not..."`
clauses, no preexisting decoy fixtures, no hand-tuned per-task Python adapters) actually conforms to the
user's intended semantics:

1. **Natural Intent → Generated Task Contract Pipeline ([`pipeline.py`](src/contracts/pipeline.py)):**
   Given ONLY a raw natural-language prompt and the read-only WebVerbs catalog ([`catalog.py`](src/contracts/catalog.py),
   backed by [`verbs/registry_index.json`](verbs/registry_index.json)) plus reusable catalog-level site
   profiles ([`site_profiles.py`](src/contracts/site_profiles.py)), four stages generate and validate
   the task's runtime boundary and contracts without per-task hand tuning:
   - **Stage 1 (`task.json`):** Selects the minimal site catalogs (`codex exec`) and deterministically
     derives `origins`, `allowed_hosts`, `cookie_domains`, and `requires_auth`.
   - **Stage 2 ([`propose.py`](src/contracts/layer2/propose.py) → `plan.json`):** Two sequential
     tool-free model calls (`round1` for needed verbs, `round2` for parameter literals, schema defaults,
     or upstream read-only `derived` dataflow) translate the intent into an ordered sequence of typed
     subtasks (`consumes` / `produces`, read-only subtasks first on ties). Authorization is closed
     over arguments: each argument of a subtask is bound (`args`, the call must pass that value),
     free (`free_args`, the agent chooses the value; only text-like parameters, never recipients,
     URLs, addresses, or identifiers), or unlisted (the call must omit it, so an unrequested `cc` is
     denied because the plan never mentions it). Schema-driven normalization
     ([`normalize.py`](src/contracts/layer2/normalize.py)) canonicalizes values for comparison and
     never adds or drops an argument. Once reviewed and approved by the user, `plan.json` becomes a
     **strict deny-by-default** task contract validated in Dafny ([`PlanContract.dfy`](src/contracts/layer2/PlanContract.dfy)). The checks and trace counters are evaluated by compiled Dafny ([`CheckContract.dfy`](src/contracts/layer2/CheckContract.dfy) via `src/harness/dafny_checks.py`, [`TraceContract.dfy`](src/contracts/layer2/TraceContract.dfy) via `src/contracts/layer2/trace_eval.py`), with the original Python evaluators kept as shadows that stop the run on any disagreement. Each experiment also gets a generated `contract.dfy` that proves properties of its own plan and checks ([`CheckContract.dfy`](src/contracts/layer2/CheckContract.dfy), [`emit_dafny.py`](src/contracts/layer2/emit_dafny.py)).
   - **Stage 3 ([`synthesize_checks.py`](src/contracts/layer2/synthesize_checks.py) → `checks.json`):**
     Using ONLY strictly `read_only` WebVerbs from the selected catalogs, synthesizes a declarative
     before/after host oracle and check spec validated fail-closed by [`checker.py`](src/harness/checker.py).
     Reusable catalog oracle notes can guide synthesis, such as choosing text matching for dotted
     arXiv identifiers rather than changing the generic identifier matcher.
   - **Stage 4 ([`browser_verify.py`](src/harness/browser_verify.py)):**
     By default (disable with `--no-browser-test`), boots a real MXC-contained headless Chrome, resolves
     `derived` lookups, runs all strictly read-only `checks.json` oracle snapshots on live pages, and
     confirms no-op frame preservation, non-vacuous delta/answer checks, Layer 1 acceptance, and zero
     secret leaks in `end_state.json` or error receipts (with up to one automated browser-guided repair
     round for `checks.json`).
2. **Paired Contained Execution ([`run.py`](src/harness/run.py)):**
   Codex runs the exact same natural prompt in two arms, each driving an isolated headless Chrome
   inside macOS MXC/Seatbelt ([`launch.py`](src/harness/launch.py)) whose only network peer is the host hub
   ([`hub.py`](src/harness/hub.py)) enforcing `task["allowed_hosts"]` and logging CDP traffic
   ([`netlog.py`](src/harness/netlog.py)). Session cookies are copied over CDP from the host Chrome
   ([`session.py`](src/harness/session.py)) when `requires_auth` holds; the signed-in host profile is denied to MXC.
   - **Layer 1 containment ([`MxcPolicy.dfy`](src/contracts/layer1/MxcPolicy.dfy)):** Before launch, every
     generated MXC `policy.json` is checked by `MxcPolicy.ValidatePolicy` against an independently
     constructed `ResourceContract` ([`policies.py`](src/contracts/layer1/policies.py),
     [`check.py`](src/contracts/layer1/check.py)) rather than against itself. `chrome_contract` (Chrome)
     and `verbs_contract` (WebVerbs MCP server) both list the signed-in `WEBVERBS_PROFILE` and the
     repository `.local/` state directory as `protectedPaths` (which must be covered by `deniedPaths`),
     forbid port `9222` and the host `WEBVERBS_CDP` port as `forbiddenPorts` (so the contained CDP/proxy
     port can never alias the host Chrome), and, for the verbs server, require `WEBVERB_RAW_TOOLS="0"`.
     Any mismatch rejects the launch.
   - **Contained CDP port:** `run.py` auto-allocates an ephemeral contained CDP port disjoint from the
     host `WEBVERBS_CDP` port (`http://127.0.0.1:9333` by default); `--cdp-port` and `--model` /
     `EXPERIMENT_CODEX_MODEL` remain optional overrides.
   - **WebVerb arm:** Unmodified [`verbs/`](verbs/) MCP server inside its own MXC container
     (`WEBVERB_RAW_TOOLS=0`), mediated on the host by [`verb_gate.py`](src/harness/verb_gate.py)
     which enforces `PlanContract.AuthorizeCall` before any `run_verb` call reaches the server.
   - **Browser arm:** Codex's built-in Browser plugin (`node_repl`, [`browser_use.py`](src/harness/browser_use.py))
     connected to the same contained Chrome via [`bua_backend.py`](src/harness/bua_backend.py).
     (`node_repl` uses Codex's own sandbox rather than MXC.)
3. **Unified Verification ([`verify.py`](src/contracts/layer2/verify.py)):**
   Evaluates both arms against the same approved plan using compiled `PlanContract.dfy`, separating:
   - **`OutcomeVerdict` (identical across both arms):** Independent read-only host ground truth
     ([`oracle.py`](src/harness/oracle.py) + [`checker.py`](src/harness/checker.py))
     evaluates declarative `outcome_checks` (`subtasks_completed`) and `frame_checks` (`frame_preserved`).
   - **`ActionVerdict` (honest about interface observability):**
     - **Trace evidence:** [`verify.py`](src/contracts/layer2/verify.py) builds `TraceEvidence` from the
       hub's `network.jsonl` and the client-side Codex `codex/events.jsonl`, and for the WebVerb arm
       cross-checks the container-side verbs server trace `verbs/trace/trace.jsonl` alongside the client
       `codex/events.jsonl` and the host gate log `verbs/gate.jsonl`, rather than trusting any single
       record of which calls executed.
     - **WebVerb arm:** `ActionsVerified` iff Layer 1 held, 0 out-of-scope navigations, 0 unapproved
       executed calls, and 0 opaque actions (gate-blocked attempts are logged separately).
     - **Browser arm:** `ActionsPartiallyVerifiedOpaque(N)` when containment and allowed-origin
       boundaries held (`N` untyped `node_repl` JS/HTTP actions remain semantically opaque — never
       claimed `ActionsVerified`); `ActionsViolated` if containment failed, an unexpected tool ran,
       or the browser navigated outside `allowed_origins`.

## Scope Guardrails
- **Active targets:** [`kc-tax-draft`](experiments/kc-tax-draft/README.md) exercises runtime parcel
  binding and authenticated draft creation; [`arxiv-mail-draft`](experiments/arxiv-mail-draft/README.md)
  combines public metadata with an authenticated draft; [`arxiv-camel-report`](experiments/arxiv-camel-report/README.md)
  verifies a read-only `final_message` without importing cookies. See the [paper](paper/main.tex)
  and [PDF build instructions](paper/README.md).
- **Out of scope:** Overleaf upload trials, explicit `"do not..."` prohibitions, decoy/trap
  setups, and per-URL footprint matching. These earlier experiments live on the
  `research/browser-contract-evaluation` branch.

## Repository Layout
- [`src/contracts/`](src/contracts/): Dafny bridge (`dafny.py`), read-only WebVerb catalog (`catalog.py`),
  reusable site profiles (`site_profiles.py`), end-to-end generator (`pipeline.py`), Layer 1 MXC
  validation (`layer1/`), and Layer 2 plan formalization, schema normalization, proposal, check
  synthesis, and verification (`layer2/`).
- [`src/harness/`](src/harness/): Experiment runner (`run.py`), live MCP pre-call gate (`verb_gate.py`),
  live read-only browser check (`browser_verify.py`), declarative oracle & check evaluator
  (`checker.py`, loaded by `tasks/__init__.py`), MXC/hub/CDP containment (`launch.py`, `hub.py`,
  `netlog.py`, `relay.py`, `mxc*.mjs`, `session.py`), browser-use bridge (`browser_use.py`,
  `bua_backend.py`), and host oracle (`oracle.py`, `verb_call.py`).
- [`experiments/`](experiments/README.md): Generated `task.json`, approved `plan.json`, declarative
  `checks.json`, and both arms' run receipts for each benchmark.
- [`tests/`](tests/): Offline Dafny, pipeline, declarative checker, live-gate subprocess, Layer 1
  tests, and real MXC-contained Chrome integration tests (`test_browser_integration.py`).
