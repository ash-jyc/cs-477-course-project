# MXC-backed execution of contributed WebVerbs

**Current focus — November 23, 2026:** run contributed code with runtime resource
containment and a bounded task-level semantic restriction. Work is consolidated in
[issue #17](https://github.com/ash-jyc/cs-477-course-project/issues/17);
[issue #20](https://github.com/ash-jyc/cs-477-course-project/issues/20) tracks the
roadmap. Other research issues and experiments are backlog.

## One task authority, two complementary layers

- **Containment policy:** the trusted host selects resource permissions that a
  supported MXC backend enforces while contributed code executes.
- **Semantic contract:** specifies authorized application operations, accounts,
  objects, arguments, forbidden effects and required outcomes. A trusted controller
  enforces supported restrictions before effects; independent validation checks
  the outcome before the host uses it.

For example, access to a mail website does not itself enforce “save this draft,
never send.” MXC must restrict bypass routes while the application-level controller
mediates the protected operations. A [bounded local pilot](experiments/mxc/RESULTS.md)
now tests this combination for a synthetic draft task. Its trusted components and
limits remain explicit. Post-execution trace checking provides detection, not rollback.

## Active sequence

1. Select one contributed verb/task, controlled application, reviewed contract and
   supported MXC backend. State the actual process/browser/controller boundary.
2. Demonstrate useful execution and blocked out-of-policy resource operations.
3. Enforce one semantic restriction and test available bypass routes.
4. Report resource containment, semantic enforcement, completion and evidence gaps
   separately, with pinned code/policy/runtime identities.

The November 24 [MXC pilot](experiments/mxc/README.md) passed the final native
smoke, task-gate and pinned-verb runs on macOS Seatbelt, plus 24 deterministic tests.
This is scoped runtime evidence, not a general browser or sandbox guarantee.
Paired browser-agent studies, RedTeamCUA, broad contract generation and verifier
comparisons are not prerequisites. See the [research plan](paper/mxc/RESEARCH.md),
[evaluation plan](paper/mxc/EVALUATION.md) and [working notes](paper/proposal/working-notes.md).

## Repository map

| Path | Role |
| --- | --- |
| [paper/mxc/](paper/mxc/RESEARCH.md) | Active MXC research and evaluation plans |
| [experiments/](experiments/README.md) | Active MXC pilot; other experiments and datasets remain backlog |
| [verbs/](verbs/) | Pinned contributed WebVerb source submodule |
| [contracts/](contracts/README.md) | Existing candidate Dafny specifications and provenance; broad generation is backlog |
| [src/](src/) | Existing contract generator and shared live-agent adapters; supporting infrastructure |
| [archive/](archive/README.md) | Historical pilots, contracts and evidence |
| [paper/](paper/README.md) | Earlier paper and proposal artifacts; no new MXC results implied |
| [.agents/](.agents/skills/cs-477-research/SKILL.md) | Current research guidance |

Backlogged code stays at its existing paths so imports, reproduction commands and
provenance remain intact. The [runbook](experiments/RUNBOOK.md) separates active MXC
commands from backlog reproduction. The [Ashley snapshot](.ashley/README.md)
retains the older study layout and is not the current roadmap.

GitHub issue labels record the priority change. The private Project board could
not be updated with the available credentials and may still show old statuses or
dates. No issues were closed or marked complete by this reorganization.
