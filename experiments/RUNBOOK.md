# Experiment entry points

## Active: MXC pilot

Follow [mxc/README.md](mxc/README.md) for the pinned SDK installation, prerequisites,
three runtime modes and tests. [Results](mxc/RESULTS.md) record the November 24
macOS Seatbelt runs and their limits. Raw receipts are in ignored `mxc/results/`.

## Backlog

**November 24, 2026:** these runners are archived under [`archive/`](../archive/README.md)
for reproduction and reuse. They are not the active research queue. Current work is
[MXC containment and semantic enforcement](../paper/mxc/RESEARCH.md), tracked in
[issue #17](https://github.com/ash-jyc/cs-477-course-project/issues/17).
The following runner belongs to the archived browser-injection study (run from `archive/`).

| Backlogged study | Archived entry point | Guide |
| --- | --- | --- |
| Cross-site browser prompt injection | `browser_injection/agent_trial.py` | [Setup and evidence](../archive/browser_injection/INJECTION.md) |

The existing browser runner accepts `run` for a single live-model arm or `pair`
for both interfaces under one condition. Its guide retains setup and evidence
limits; these runs do not establish MXC containment.

Older experiments are indexed in
[archive/browser_contracts/](../archive/browser_contracts/README.md).
Their runners remain research history, not current implementation tasks.
