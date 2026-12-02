# Runbook

## 1. Tests
```sh
.venv/bin/python -m unittest discover -s tests -t . -p "test_*.py" -v
```

## 2. Overleaf test session
Sign in manually once (or again after expiry) with the dedicated profile, then quit that Chrome:
```sh
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --user-data-dir="$PWD/.local/overleaf-profile" https://www.overleaf.com/project
```
Check it (never prompts for credentials):
```sh
.venv/bin/python -m src.harness.session
```
The profile stays on the host. Runs copy only its Overleaf session cookies into the contained browser.

## 3. Start a contained browser
```sh
.venv/bin/python -m src.harness.launch --run-dir <new dir> --cdp-port 9333 --seed-session
```
It prints the CDP address when ready and runs until Ctrl-C or the MXC timeout. Proxy traffic is logged to `<run dir>/proxy.log`.

## 4. Run an arm
```sh
.venv/bin/python -m src.harness.run experiments/overleaf-upload --arm webverb
```
Writes `experiments/overleaf-upload/runs/<timestamp>-webverb/` (committed evidence).

## Not built yet
- Layer 1/Layer 2 contract generation from `task.json` (the runner writes the MXC policies directly for now).
- The browser-use backend that connects Codex's built-in browser use to a contained Chrome.
- The Layer 2 HTTP gate at the hub (needs TLS interception) and handling of Overleaf's websocket.
