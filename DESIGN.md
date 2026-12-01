# Design & Focus — CS 477 Course Project

## Current Goal
Give Codex the **same task** in two arms and hold containment and success criteria constant:
- **WebVerb arm:** Codex with the unmodified verbs MCP server ([`verbs/`](verbs/), raw browser tools off).
- **Browser arm:** Codex with its built-in browser use.

1. **Layer 1 — containment:** each arm's browser is a headless Chrome inside MXC Seatbelt
   ([`src/browser/launch.py`](src/browser/launch.py)). Its only network peer is the host hub's proxy port, and the
   agent reaches it only over CDP tunnelled through that port ([`relay.py`](src/browser/relay.py), [`hub.py`](src/browser/hub.py)).
   The signed-in profile stays on the host (`.local/overleaf-profile`); only its session cookies are seeded over CDP.
   In the WebVerb arm the unmodified verbs MCP server runs in its own MXC container ([`src/verbs_container.py`](src/verbs_container.py)),
   whose only network peer is the hub's CDP port, so contributed verb code reaches the browser and nothing else.
   The Dafny-checked policy synthesis ([`src/MxcPolicy.dfy`](src/MxcPolicy.dfy)) still targets the retired Python
   worker and has not been adapted to the browser policy yet.
2. **Layer 2 — task semantics:** the ground-truth end state in the experiment's `task.json`, checked independently after
   the run, plus a pre-effect HTTP gate at the hub (not wired yet). The Dafny contract generator
   ([`archive/old_layer2_gate/contracts.py`](archive/old_layer2_gate/contracts.py)) still emits the per-call Playwright gate from the retired design.

## Repository Separation
- `src/`: everything that generates or runs (generators, Dafny bridge, MXC launcher, contained browser). No experiment code.
- `experiments/<name>/`: task definition, then the generated contract and paired arm results per run.
- `tests/`: offline checks of `src/`.
- `.local/`: gitignored host-only state.
- **`archive/` (Historical Pilots):** Holds older experiments including `archive/mxc_synthetic_pilot/`.
