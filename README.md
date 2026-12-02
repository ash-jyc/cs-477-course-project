# Contract-Governed Browser Agents and MXC-Contained WebVerbs

Both arms give Codex the same task. The WebVerb arm gets the verbs MCP server; the browser arm gets Codex's built-in browser use. Each arm's browser runs inside MXC under a Dafny-checked policy (Layer 1). Every request the browser makes is recorded and labeled against a scope generated from the task text and checked by a per-task Dafny proof (Layer 2). See [experiments](experiments/README.md).

## Repository Layout

| Directory / File | Purpose |
| --- | --- |
| [`src/`](src/) | [`contracts/`](src/contracts/): the contract pipeline. `layer1/` builds the MXC policies and checks them with Dafny; `layer2/` proposes the task scope, proves it, and labels recorded effects; `dafny.py` compiles Dafny to Python. Never starts a process or touches the network. [`harness/`](src/harness/): runs experiments: `run.py`, container launch, the hub (proxy, CDP, request recording), relay, session cookies, browser-use backend, footprint recording. |
| [`experiments/`](experiments/) | One directory per experiment: task definition, generated contract and paired WebVerb/browser results. |
| [`tests/`](tests/) | Offline policy, contract and session checks. |
| `.local/` | Gitignored host-only state, e.g. the signed-in Overleaf profile. |
| **[`paper/`](paper/)** | Active research notes ([`paper/mxc/RESEARCH.md`](paper/mxc/RESEARCH.md), [`paper/proposal/working-notes.md`](paper/proposal/working-notes.md)) |
| **[`archive/`](archive/)** | Historical pilots (including the retired [Overleaf per-call broker pilot](archive/overleaf_broker_pilot/) and [`archive/mxc_synthetic_pilot/`](archive/mxc_synthetic_pilot/)) |

## Quickstart

1. **Run the full verification and unit test suite:**
   ```sh
   .venv/bin/python -m unittest discover -s tests -t . -p "test_*.py" -v
   ```

2. **Check the saved Overleaf test session (trusted host only).** For first-time sign-in or an expired session, follow the [manual profile setup](experiments/RUNBOOK.md#2-check-the-overleaf-test-session).
   ```sh
   .venv/bin/python -m src.harness.session
   ```

3. **Start a contained browser** (the paired runner is not built yet; see the [runbook](experiments/RUNBOOK.md)):
   ```sh
   .venv/bin/python -m src.harness.launch --run-dir <new dir> --cdp-port 9333 --seed-session
   ```
