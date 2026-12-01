# Contract-Governed Browser Agents and MXC-Contained WebVerbs

Both arms give Codex the same task. The WebVerb arm gets the verbs MCP server; the browser arm gets Codex's built-in browser use. Each arm's browser runs inside MXC (Layer 1), and the task's ground-truth end state is checked independently (Layer 2). See [experiments](experiments/README.md).

## Repository Layout

| Directory / File | Purpose |
| --- | --- |
| [`src/`](src/) | Everything that generates or runs: Layer 1 policy ([`generator.py`](src/generator.py)), Dafny bridge, MXC launcher, and the contained browser ([`browser/`](src/browser/)). |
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
   .venv/bin/python -m src.browser.session
   ```

3. **Start a contained browser** (the paired runner is not built yet; see the [runbook](experiments/RUNBOOK.md)):
   ```sh
   .venv/bin/python -m src.browser.launch --run-dir <new dir> --cdp-port 9333 --seed-session
   ```
