# MXC-backed execution of contributed WebVerbs

**Current focus — November 23, 2026:** run contributed code with runtime resource
containment and a bounded task-level semantic restriction. Work is consolidated in
[issue #17](https://github.com/ash-jyc/cs-477-course-project/issues/17);
[issue #20](https://github.com/ash-jyc/cs-477-course-project/issues/20) tracks the
roadmap. Other research issues and experiments are backlog.

## One task authority, two complementary layers

One reviewed task contract drives two distinct enforcement and verification layers:

| Layer | Role at Runtime | Formal Verification Target (Dafny) | Empirical Runtime Check (Python / MXC) |
| --- | --- | --- | --- |
| **1. Containment Policy (MXC OS Layer)** | Host constructs `policy.json` enforced by MXC Seatbelt over the untrusted verb and its child processes. | **Contract-to-MXC Policy Translator / Validator:** Prove that `TaskContract → policy.json` grants only authorized read/write paths, denies `protected/` and `policy.json`, blocks environment secret inheritance, and permits no network route except the trusted `BrokerPort` (**Non-Bypassability**). | Run direct malicious OS probes inside MXC ([worker.py](experiments/mxc/worker.py)): protected file read/write, symlink alias read, policy edit, raw socket to app port, and child-process bypasses (all fail with kernel `PermissionError`). |
| **2. Semantic Contract (Application Layer)** | Host RPC Controller ([controller.py](experiments/mxc/controller.py)) + `TaskGate` ([authorization.py](experiments/browser_injection/authorization.py)) mediate browser actions before effect; [contract.py](experiments/browser_injection/contract.py) checks the fixture ledger after exit. | **Semantic Gate & Trace Evaluator:** Prove that `authorize_call`, `TaskGate`, and post-hoc `evaluate` only permit `read R-001` and `save D-001` (with exact source fields), and reject `submit`, wrong fields, `D-OTHER` edits, or third-site leaks (**Semantic Conformance**). | Run the unmodified contributed WebVerb (`search_github_repos`) plus adversarial RPC/HTTP probes (`submit`, wrong-owner `save`, arbitrary JS `evaluate`, `CONNECT` tunnel) through the live controller. |

**Why both layers are required:**
- Access to a notes or mail website does not itself enforce *"save draft `D-001`, never submit."* That requires **Layer 2 (Semantic Mediation + Trace Checking)**—which upgrades our earlier post-hoc browser contract work into pre-effect prevention plus post-run verification.
- Conversely, Layer 2 alone cannot stop untrusted Python code from ignoring the browser controller and opening a raw HTTP socket to `/submit/D-001` or reading host files. **Layer 1 (MXC Containment)** locks down the OS and network so the contributed verb has *no path to the application except through Layer 2*.
- We do **not** formally prove the MXC C/Rust binary (`mxc-exec-mac`) or macOS Seatbelt kernel extension (those are part of the trusted computing base, calibrated empirically); we formally verify our **policy translation/validation (Layer 1)** and **semantic gate/trace checker (Layer 2)**.

## Simplified E2E flow (`experiments/mxc/`)

```text
[Reviewed Task Authority]
   ├─► MXC Seatbelt Policy (OS layer) ──► allows only stage/ (RO), output/ (RW), and Broker port
   └─► Host RPC Controller + TaskGate ──► mediates browser actions & HTTP requests before effect

1. Trusted Host (run.py / controller.py)
   Starts local fixture sites (search, notes, sink), headless Chromium outside MXC,
   and a bounded JSON-RPC broker, then launches the worker via @microsoft/mxc-sdk.

2. Contained Worker inside MXC Seatbelt (worker.py)
   - Runs hash-pinned contributed WebVerb (search_github_repos) via RestrictedPage RPCs.
   - Requests draft save of returned fields to D-001 through the broker (ALLOWED).
   - Probes forbidden OS & semantic actions: protected-file read/write, symlink escape,
     policy tampering, child-process network/file bypass, CONNECT tunnel, wrong-field save,
     arbitrary JS evaluate, and draft submission (ALL DENIED at OS or RPC boundary).

3. Independent Host Validation (validate() / contract.py)
   Verifies MXC execution receipt and checks the host-owned fixture ledger independently
   of worker stdout: D-001 saved, D-OTHER preserved, 0 submissions, 0 sink leaks.
```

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
