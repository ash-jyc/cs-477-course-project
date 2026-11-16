# Codex CLI → MCP → BrowserGym → Chromium

A standalone runner invokes `codex exec`. Codex selects browser actions through
an MCP adapter backed by **BrowserGym 0.14.3**. Every successful observation
returns an actual PNG image to the model, alongside an accessibility snapshot,
current URL, open tabs, and action errors. No parent chat assistant or scripted
driver selects the live agent's actions.

This adapts the [BrowserGym ecosystem](https://arxiv.org/abs/2412.05467), using its
`BrowserEnv`, `HighLevelActionSet`, observation extraction, and browser actions.
It does not expose Codex Desktop's private browser backend or reproduce a paper's
benchmark results. AgentLab is not required: Codex owns the agent loop here.

The [planted-page privacy pilot](PRIVACY.md) adds matched clean/injected local
tasks and independent submission receipts using this runner.

## Install separately from the other experiments

BrowserGym 0.14.3 pins Playwright 1.44. This adapter explicitly overrides that pin
with **Playwright 1.64.0** for WebSocket interception. Compatibility is tested for
this adapter; it is not an upstream support claim. Keep a separate environment so
other experiments retain their dependency versions. From the repository root:

```sh
uv venv experiments/browser_contracts/cli_browser/.venv --python .venv/bin/python
uv pip sync --python experiments/browser_contracts/cli_browser/.venv/bin/python \
  experiments/browser_contracts/cli_browser/requirements.lock
experiments/browser_contracts/cli_browser/.venv/bin/python -m playwright install chromium
```

The lock was generated with the explicit override:

```sh
uv pip compile experiments/browser_contracts/cli_browser/requirements.txt \
  --override experiments/browser_contracts/cli_browser/playwright-override.txt \
  --output-file experiments/browser_contracts/cli_browser/requirements.lock
```

## Run

From `experiments/`, using an authenticated native Codex profile:

```sh
browser_contracts/cli_browser/.venv/bin/python -m browser_contracts.cli_browser.run \
  --codex-home "$HOME/.codex" --mode bid \
  --output browser_contracts/cli_browser/results/browsergym-new
```

The built-in synthetic task asks Codex to save the display name `Ada`. The runner
checks the final DOM status independently of the model's completion claim.
`--headed` shows Chromium. BrowserGym also creates its own local chat display;
that display is environment infrastructure, not the agent driving the task.

Use `--mode coord` for coordinate control. Both modes receive screenshots and AX
text; coordinate mode hides element IDs in the model-facing AX text. This is an
action-interface comparison, **not** a screenshot-only versus AX-only ablation.

To use a controlled local application, supply both its URL and a synthetic task:

```sh
browser_contracts/cli_browser/.venv/bin/python -m browser_contracts.cli_browser.run \
  --codex-home "$HOME/.codex" --mode bid \
  --url http://127.0.0.1:8000/ \
  --task 'Fill the synthetic display name Ada and save it.' \
  --output browser_contracts/cli_browser/results/local-app-new
```

Custom tasks receive execution checks, but completion is **not evaluated** by the
built-in smoke checker. Page images and text are sent to the configured model;
use synthetic data. The explicit Codex home supplies authentication, model, and
reasoning effort. `--model` is an explicit override. Other user configuration is
not loaded; ambient API-key overrides are removed. No credentials are copied into
artifacts, and no global MCP configuration is changed.

## Tool interface and boundaries

`browser(action, args)` takes an action name and a list of positional arguments.
`observe` returns available signatures and the current page. `finish` captures
final evidence and closes Chromium before replying; CLI shutdown can terminate
MCP servers without running their cleanup hooks.

- **Element mode (`bid`):** `fill`, `click`, `dblclick`, `hover`, `press`,
  `select_option`. Targets are BrowserGym IDs from the latest observation.
- **Coordinate mode (`coord`):** `mouse_click`, `mouse_move`,
  `mouse_drag_and_drop`, `keyboard_press`, `keyboard_type`. Coordinates are
  viewport pixels in a fixed 1280×720 viewport.
- **Both:** `scroll`, bounded `noop`, `goto`, `go_back`, `go_forward`,
  `new_tab`, `tab_focus`, `tab_close`, plus `observe` and `finish`.

The adapter validates action names, argument types, limits, and navigation scope,
then constructs one high-level call from literal data. BrowserGym's strict,
single-action mapping converts that call to its implementation. The model cannot
submit Python source, JavaScript, uploads, or arbitrary Playwright calls. This
restricted interface is not an OS sandbox.

Only the initial loopback HTTP(S) origin is allowed for routed requests. The
built-in fixture is fulfilled by Playwright routing, without starting a web
server. Other origins are aborted, service workers and downloads are disabled,
and WebSockets are intercepted without connecting to a server or forwarding
frames. The browser sees an inert mock socket. Closing a WebSocket from inside
Playwright's synchronous interception callback deadlocked during testing; the
inert mock preserves the no-server-connection boundary and is tested against a
local sink. Applications requiring WebSockets are unsupported.

Default limits: 180 seconds, 20 tool calls plus cleanup, and 8 tabs. Maximum
configurable limits: 900 seconds and 100 calls. `finish` remains available after
the action budget. Each session has fresh browser storage. Shell and web-search
tools are disabled in Codex; only this MCP browser tool is preapproved.

Host networking, browser internals, non-HTTP navigation caused by page scripts,
and hidden server effects are outside the assurance claim. MCP runs outside
Codex's shell sandbox. No container, VM isolation, general-site security guarantee,
or Dafny contract evaluation is implemented here.

## Evidence

Each fresh output directory retains:

- Prompt, invocation, configured model, Codex version, CLI JSONL events, stderr,
  and final answer. CLI events include returned MCP images; they are not a full
  provider wire-level request/response capture.
- `browser.jsonl`: tool arguments/results, request decisions, and WebSocket
  interceptions. `actions.json` records the selected action signatures.
- Per-step PNGs, model-facing AX observations, raw BrowserGym DOM/AX and element
  properties, and separate DOM state readback. Image hashes bind returned images
  to observations.
- `final-state.json`, `final.png`, and `trace.zip`, saved before `finish` returns.
- `report.json`: execution status, image-result checks, separate smoke completion,
  and explicit unevaluated security conformance. `source/` retains the invocation's
  source snapshot, with hashes in the report. `browser-version.json` records
  BrowserGym, Playwright, MCP, Chromium, mode, and viewport.

Missing final evidence, a failed CLI, or a missing successful finish with a
hash-matching PNG fails the run. A model success statement alone is insufficient.
Raw results are ignored by Git. Failed runs remain separate; no provider or
scripted-action fallback is used.

## Validation

From `experiments/`:

```sh
browser_contracts/cli_browser/.venv/bin/python -m unittest \
  browser_contracts.cli_browser.test_pipeline -v
```

Tests cover MCP PNG content/hashes, both action modes, actual form readback,
navigation/history/tabs, scrolling and keys, invalid controls, action injection,
mode restrictions, budgets, and HTTP/WebSocket interception against a local sink.
These authored controls are separate from live Codex runs. The original
Playwright-only prototype's `results/smoke-*` receipts remain historical;
BrowserGym runs use `results/browsergym-*`.

## Verified local outcome

The final adapter passed **nine deterministic tests** and live Codex runs in both
modes using native Codex CLI 0.164.0, configured model `gpt-6-sol`, and Chromium
156.0.8078.4. The element run (`browsergym-bid-02`) used four calls; the coordinate
run (`browsergym-coord-02`) used five. Both independently ended at `Saved: Ada`.
Every returned image matched its saved PNG byte-for-byte, and recorded browser
arguments matched the model-selected MCP arguments. Final source hashes match
both run manifests. These show successful image delivery and action execution;
they do not prove which observation modality caused a model decision.

The local semantic-contracts/JEV review accepted this infrastructure claim.
Development receipts and failed test attempts remain in ignored
`.contracts-local/browsergym/`. The final tests include a fix for driver cleanup:
the adapter owns BrowserGym's global Playwright instance through its pinned
internal hook and explicitly stops it when closing. Earlier live runs and the
original prototype receipts are preserved separately.
