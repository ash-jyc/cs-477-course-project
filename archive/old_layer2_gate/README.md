# Per-call Layer 2 gate (superseded 2026-12-01)

The old Layer 2 statically extracted WebVerb ASTs into a task manifest, emitted a Dafny `GateContract.dfy`
plus a compiled `gate.py`, and authorized each Playwright/HTTP call before it ran. It was superseded on
2026-12-01 by an after-the-fact effect labeler over recorded traces.

- `contracts.py`, `generator.py`: the generator as last used (`generator.py`'s Layer 1 synthesis still lives in `src/generator.py`).
- `tests/`: the tests that exercised it. Imports still point at `src.contracts`/`src.generator`, so this code does not run in place.
