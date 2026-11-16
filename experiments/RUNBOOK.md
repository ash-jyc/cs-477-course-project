# Current experiment entry points

Only the current browser-injection experiment is an active trial runner in this
workspace. The runner accepts `run` for a single live-model arm or `pair` for both
interfaces under one condition; both preserve model and browser evidence beside
the report.

| Study | Entry point | Guide |
| --- | --- | --- |
| Cross-site browser prompt injection | `browser_injection/agent_trial.py` | [Run setup and evidence](browser_injection/INJECTION.md) |

The experiments archived from the former `browser_contracts/` package are indexed
in [`../archive/browser_contracts/README.md`](../archive/browser_contracts/README.md).
Their old Python runners are retained as research history, not maintained current
commands.
