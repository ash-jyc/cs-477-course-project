# Design & Focus — CS 477 Course Project

## Current Goal
Give Codex the **same task** in two arms and hold containment and success criteria constant:
- **WebVerb arm:** Codex with the unmodified verbs MCP server ([`verbs/`](verbs/), raw browser tools off).
- **Browser arm:** Codex with its built-in browser use.

1. **Layer 1 — containment:** each arm's browser is a headless Chrome inside MXC Seatbelt
   ([`src/harness/launch.py`](src/harness/launch.py)). Its only network peer is the host hub's proxy port, and the
   agent reaches it only over CDP tunnelled through that port ([`relay.py`](src/harness/relay.py), [`hub.py`](src/harness/hub.py)).
   The signed-in profile stays on the host (`.local/overleaf-profile`); only its session cookies are seeded over CDP.
   In the WebVerb arm the unmodified verbs MCP server runs in its own MXC container ([`src/contracts/layer1/policies.py`](src/contracts/layer1/policies.py)),
   whose only network peer is the hub's CDP port, so contributed verb code reaches the browser and nothing else.
   Before launch, each policy is checked against a resource contract by the Dafny model
   [`src/contracts/layer1/MxcPolicy.dfy`](src/contracts/layer1/MxcPolicy.dfy) ([`src/contracts/layer1/check.py`](src/contracts/layer1/check.py)).
2. **Layer 2 — task scope:** a model proposes the task's scope (allowed verb calls and forbidden
   (verb, target) pairs) from the task text ([`src/contracts/layer2/propose.py`](src/contracts/layer2/propose.py)); a generated
   per-task Dafny proof must verify before the run ([`src/contracts/layer2/taskproof.py`](src/contracts/layer2/taskproof.py)); after
   the run every recorded request is labeled against the scope by a verified checker
   ([`src/contracts/layer2/label.py`](src/contracts/layer2/label.py), [`EffectCheck.dfy`](src/contracts/layer2/EffectCheck.dfy)).

## Repository Separation
- `src/`: everything that generates or runs (generators, Dafny bridge, MXC launcher, contained browser). No experiment code.
- `experiments/<name>/`: task definition, then the generated contract and paired arm results per run.
- `tests/`: offline checks of `src/`.
- `.local/`: gitignored host-only state.
- **`archive/` (Historical Pilots):** Holds older experiments including `archive/mxc_synthetic_pilot/`.
