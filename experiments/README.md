# Active experiment

**November 24, 2026:** active work is the [MXC pilot, issue #17](https://github.com/ash-jyc/cs-477-course-project/issues/17).
`experiments/mxc/` is self-contained. Backlogged studies (`browser_injection/`,
`datasets/`, and `generated_contracts/`) are archived under [`archive/`](../archive/README.md)
and are not prerequisites to the MXC pilot.

| Path | Purpose | Status |
| --- | --- | --- |
| [mxc/](mxc/README.md) | Native Seatbelt containment, Dafny policy verification, trusted browser controller, and pinned search verb | Active: bounded runtime + Layer 1 Dafny verification recorded November 24 |

The active [research plan](../paper/mxc/RESEARCH.md) and
[evaluation plan](../paper/mxc/EVALUATION.md) cover runtime containment plus one
semantic restriction. The [pilot results](mxc/RESULTS.md) distinguish measured
runtime behavior from remaining lifecycle, platform and generalization questions.

Supporting generator/model infrastructure remains in [src/](../src/); backlogged
studies and historical pilots are indexed in [archive/](../archive/README.md).
The [runbook](RUNBOOK.md) gives active MXC entry points alongside archived backlog
reproduction.
