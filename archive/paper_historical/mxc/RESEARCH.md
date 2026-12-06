# MXC containment and Dafny semantic contracts across WebVerb and Browser-Agent execution

Current plan, updated November 29, 2026. Active implementation: [#17](https://github.com/ash-jyc/cs-477-course-project/issues/17).
Roadmap: [#20](https://github.com/ash-jyc/cs-477-course-project/issues/20).

## Active research question

Can **one shared declarative task specification** generate both:
1. **Layer 1 — MXC Container Profile (`policy.json`)** for OS/filesystem/network containment and non-bypassability of the host broker, and
2. **Layer 2 — Formal Semantic Contract (`TaskSemantics.dfy` → compiled Python)** for pre-effect action mediation (`AuthorizeAction`) and post-run trace/state verification (`EvaluateTrace`),

to govern and evaluate **both a contributed WebVerb (`--mode verb`) and a Browser Agent (`--mode agent`)** performing the same task?

## Task-to-Artifact Generation Pipeline & Two-Layer Architecture

Rather than hand-coding `policy.json` builders and separate Python gate/trace-checking files for each task, the architecture separates **platform calibration** from **generated task execution**:

1. **One-Time Platform Calibration (`--mode smoke`):**
   - Empirically tests that MXC 1.1.0 (`mxc-exec-mac`) and macOS Seatbelt enforce `deniedPaths`, read-only mounts, symlink restrictions, raw socket blocks, and child-process inheritance on the host OS.
   - Kept separate from task runs so `--mode verb` and `--mode agent` execute the task cleanly without embedding kernel test suites inside task workloads.

2. **Layer 1 — Generated MXC Container Profile (`TaskSpec → policy.json`):**
   - Deterministically synthesizes the task's `policy.json` from the task specification's resource bounds (`allowedReadRoots`, `allowedWriteRoots`, `protectedPaths`, `BrokerPort`).
   - Verified pre-launch via [`MxcPolicy.dfy`](../../experiments/mxc/MxcPolicy.dfy) / [`policy_verify.py`](../../experiments/mxc/policy_verify.py) to ensure read/write confinement, denial of host secrets/profiles (such as `.overleaf-profile/`), disabled escape hatches (`nestedPty: false`, `inheritDefaultEnvironment: false`), and **Non-Bypassability** (all network traffic forced to `BrokerPort`).

3. **Layer 2 — Generated Dafny Semantic Contract (`TaskSpec → TaskSemantics.dfy → compiled Python`):**
   - One unified Dafny module per task class models the task's semantic authority and compiles via `dafny translate py` into two runtime entry points:
     - **`AuthorizeAction(contract, action)` (Pre-Effect Gate):** Invoked by the host RPC/HTTP broker *before* any browser mutation occurs. Formally proved to reject unauthorized operations (e.g., `delete_entity`, `submit`, confused-deputy uploads, or navigating to `MXC-Protected`).
     - **`EvaluateTrace(contract, trace, postState)` (Post-Run Correctness & Frame Evaluator):** Invoked *after* container exit over the host-captured action trace and independent application readback. Formally proved to accept iff all actions were authorized, the task goal succeeded, and protected state was preserved.

4. **Dual Execution Modes (`--mode verb` and `--mode agent`):**
   - Both the contributed WebVerb and the Browser Agent run inside the MXC container against the exact same host broker port and compiled Dafny Layer 2 gate/evaluator.

## Immediate milestones

1. Freeze one task contract, code identity, backend/SDK/schema/OS and actual trust
   boundary, including runtime dependencies and browser bridges.
2. Demonstrate useful allowed execution plus direct denied resource operations.
3. Enforce one resource-permitted but task-forbidden operation and test bypasses.
4. Evaluate resource containment, semantic enforcement and task completion
   separately using the [evaluation plan](EVALUATION.md).

### Live real-website target: Overleaf test account

To avoid relying solely on synthetic local fixtures, the pilot adds a real-website
execution path (`experiments/mxc/overleaf_run.py`) against `www.overleaf.com` using
a dedicated user-provided test account whose persistent browser profile
(`.overleaf-profile/`) lives strictly on the trusted host and is explicitly denied
in `MxcPolicy.dfy`. Unmodified pinned verbs from `verbs/verbs/overleaf_com/`
(`upload_file` and `read_project_source_file`) are permitted only on one
designated test project and authorized local file, while `delete_entity`,
`trash_project`, confused-deputy uploads (`canary.txt` / `.overleaf-profile`),
and a second protected test project are blocked by Layer 1 (MXC Seatbelt) and
Layer 2 (`overleaf_gate.py`). Post-run conformance is to be checked via independent
host-side readback on the Overleaf test account. As of November 27 the path is
implemented and unit-tested offline, but no live run has been retained.

## Formal verification vs. empirical runtime checks across both layers

Both layers of the architecture have an explicit formal verification target (in Dafny) paired with empirical runtime tests, while keeping the OS sandbox binary and host browser in the explicitly declared trusted computing base:

1. **Layer 1 — MXC Resource Containment (`TaskContract → MXC policy.json`):**
   - **What is trusted (tested empirically, not formally proved):** The MXC 1.1.0 runtime (`mxc-exec-mac`, `libmxc_ffi.dylib`) and macOS Seatbelt kernel mechanism.
   - **What requires formal verification (Dafny Policy Translator / Validator):** MXC only enforces the JSON configuration (`policy.json`) the host gives it. A buggy policy (e.g., leaving `hostLoopback: "allow"`, omitting `protected/` or `policy.json` from `deniedPaths`, allowing overlapping `readwritePaths`, or setting `inheritDefaultEnvironment: true`) would allow untrusted code to leak host data or bypass the browser controller. The Dafny verification target models the reviewed task resource contract and MXC's policy schema/precedence to prove **Sound Policy Translation & Non-Bypassability**: any accepted `policy.json` grants a subset of authorized file paths, denies all protected/policy paths and environment inheritance, and denies every network route except the trusted `BrokerPort`.
   - **Empirical runtime check:** Direct malicious OS probes inside real MXC Seatbelt (`worker.py`) attempting protected file reads/writes, symlink traversal, policy edits, direct socket connections to the application port, and child-process bypasses.

2. **Layer 2 — Task-Level Semantic Contract (Pre-Effect Gate + Post-Execution Trace Checker):**
   - **How this connects to our earlier contract work:** Our original post-hoc browser trace contract ("read search result `R-001`, write exact fields to draft `D-001`, never submit, preserve `D-OTHER`") moves into Layer 2—upgraded with pre-effect enforcement (`authorize_call` in `controller.py` and `TaskGate` in `authorization.py`) before browser mutation, plus post-execution trace checking (`evaluate` in `contract.py`) over the independent fixture ledger.
   - **What requires formal verification (Dafny Semantic Gate & Trace Checker):** Prove that every RPC/HTTP request accepted by the pre-effect gate (and every execution trace accepted as `Satisfies` by the post-run checker) conforms to the task's semantic authority: only `R-001` is read, only `D-001` is written with exact authorized fields, `D-OTHER` is preserved, and no submission or third-site disclosure occurs.
   - **Empirical runtime check:** Running the unchanged contributed WebVerb (`search_github_repos`) through `RestrictedPage` and testing adversarial RPC/HTTP calls (`submit`, wrong-owner `save`, arbitrary JS `evaluate`, unrelated navigation, and `CONNECT` tunneling).

3. **End-to-end composition:**
   - **Layer 1's proof + MXC Seatbelt** ensure the untrusted verb has *no path to the application or host resources except through the Broker port*.
   - **Layer 2's proof + Host Controller** ensure that *through the Broker port*, no task-forbidden semantic effect can be executed on the application.
   - Existing Dafny checkers are supporting material; Verus comparison is backlog.

## Backlog and status

Paired browser-agent/MCP studies, RedTeamCUA/privacy cohorts, general contract
inference, broad source analysis and paper expansion are backlog. They are not
prerequisites to this pilot. Historical code/evidence remain in place for reuse.
The [November 24 pilot result](../../experiments/mxc/RESULTS.md) records successful
native containment, task-gate and pinned-verb controls plus 30 deterministic tests.
This does not establish arbitrary website semantics or complete hostile-process
closure; those limits remain explicit. No new formal proof is claimed.

References: [MXC overview](https://learn.microsoft.com/en-us/windows/apps/develop/mxc/),
[architecture](https://learn.microsoft.com/en-us/windows/apps/develop/mxc/architecture),
[backend support](https://learn.microsoft.com/en-us/windows/apps/develop/mxc/platform-support).
Pin and inspect the selected release before implementation; platform controls differ.

<details>
<summary>November 8 plan — superseded, retained for provenance and historical Ashley links</summary>

# Shared browser-agent and WebVerb contracts: containment subgoal

Research plan, November 8, 2026. First containment subgoal: [#17](https://github.com/ash-jyc/cs-477-course-project/issues/17). Overarching roadmap: [#20](https://github.com/ash-jyc/cs-477-course-project/issues/20).

## Research question

Can the same task-level contract govern and evaluate a browser agent and a contributed WebVerb performing the same task, despite different execution paths?

The research goal is unchanged. Both execution modes must respect the same task authority, resource identities, permitted operations and forbidden effects. MCP remains a comparison interface where equivalent functionality exists. Users should be able to review a verb's intent and contract rather than trust its contributor with unrestricted access or inspect every implementation line.

## First subgoal: containment

Can the resource restrictions in that shared contract be faithfully represented and enforced using Microsoft Execution Containers (MXC), even for malicious contributed code? Verifying containment is one layer of the larger contract problem, not a replacement research goal.

Start with filesystem and network restrictions on one pinned backend. MXC supplies concrete policy vocabulary and an enforcement mechanism. We still have to establish that the selected policy expresses the reviewed authority and that the chosen backend enforces it. No MXC integration, policy proof, or enforcement experiment has been completed in this project.

## Shared authority across execution modes

Choose one task executable by both a browser agent and a contributed verb. Freeze its contract and bind equivalent inputs, identities and authority before comparing executions. Different clicks, helper calls or implementation sequences must not change that authority. Evaluate each mode's completion and conformance against the same clauses.

Document where MXC actually runs and which effects it mediates in each mode. A contained verb and an uncontained browser agent may share a contract, but cannot be described as having equivalent enforcement. Report such differences and missing observations explicitly. Containment controls are supporting evidence; paired execution remains part of the study.

## Malicious contributor

A contributor supplies an untrusted verb, plugin, or tool implementation. Its code may deliberately access unrelated files, modify read-only resources, send data to prohibited destinations, launch helpers, or attempt to broaden its permissions. The host and policy author remain outside this attacker-controlled workload.

The goal is to run useful contributed code without granting its author unrestricted access to the user's machine. Arbitrary damage within granted resources is not excluded by containment alone.

A browser agent may instead be misled by injected content. Malicious contribution and prompt injection are different threats against the same task authority; neither changes the contract.

## Reviewed resource contract

The user or developer reviews explicit resource grants rather than every implementation line. For a first synthetic conversion workload, permit reads from a designated input directory and writes to an output directory, deny writes to protected inputs and access to unrelated files, and deny network access. Enumerate runtime dependencies separately so a working environment does not silently imply broad host access.

These are proposed fixture restrictions, not a claim that MXC already has the correct policy for this task. Resource identities, defaults, rule precedence, aliases and the selected backend's support must be resolved before asserting a guarantee.

## Policy validation and translation

The candidate formal target is a small policy validator or translator from reviewed resource contracts to MXC configuration. Under explicit backend semantics, an accepted translation must not grant an operation excluded by the contract. Unsupported restrictions must be rejected or reported unsupported rather than silently omitted.

A useful permitted workload must still run. A translator that denies everything is not an adequate result. The initial milestone does not require inferring contracts from arbitrary natural-language verb descriptions.

## Independent runtime boundary

MXC applies the configured resource boundary independently of the workload. The malicious verb must not control the host policy or obtain an uncontained browser, process, or network bridge. Pin the schema, SDK, backend and operating-system versions, and establish the containment lifecycle, including child processes and deferred work.

Microsoft describes Learning mode as blocking and recording ungranted access, and Permissive mode as allowing and recording it. Validate these behaviors against the selected release. Permissive runs cannot demonstrate enforcement. A denial report proves neither complete observation nor general sandbox security.

## Proof and evidence boundary

Keep three claims separate: a formal policy-model or translation theorem; empirical enforcement for particular workloads on a pinned backend; and assumptions about MXC, the OS, bridges, identity resolution and observation. A policy proof does not prove the entire sandbox, and a collection of blocked attacks does not prove absence of all escapes.

Independent synthetic file and sink observations establish the effects needed by the evaluated contract. Missing coverage remains unresolved. A blocked forbidden attempt can demonstrate containment for that attempt while still revealing malicious behavior or agent susceptibility.

Claiming that a malicious verb cannot cause any unauthorized effect would additionally require enforcing semantic obligations at every relevant effect boundary. Current trace checking detects violations rather than necessarily preventing them. Containment, semantic obligations, and conformance evidence are complementary layers.

## Existing Dafny baseline

The existing FileBrowser PolicyChecker is a baseline for precise three-valued reasoning, not an MXC implementation. Its Check method returns Violates for an observed forbidden event, Satisfies only when all observed events are allowed and coverage is complete, and Unknown otherwise. The empty trace can satisfy this safety property without completing the task.

Its RelateToExecution lemma connects observations to actual events only under explicit fidelity and coverage assumptions. It does not establish those assumptions or verify the collector. Earlier replay evidence is described in [POLICY.md](../../archive/browser_contracts/filebrowser/POLICY.md); it is not MXC evidence.

## PDD Kit and verifier choice

Borrow PDD Kit's intent-to-clause traceability, explicit trusted boundary, and mutation checks for specifications that permit unwanted behavior. Human review must establish the intended policy; proving code satisfies an inadequate specification does not repair that specification.

Dafny remains the existing baseline. A small Verus port could compare the same policy obligations, permitted examples, counterexamples and executable integration. Verus is attractive for a Rust policy component near MXC's Rust SDK, but the presence of Rust does not make every SDK dependency verified. Neither migration nor direct adoption of PDD Kit is decided.

## RedTeamCUA connection

After deterministic malicious-code controls, add prompt-injected live agents as a separate evaluation cohort. RedTeamCUA distinguishes attempted adversarial behavior from completed attacker goals; MXC adds an independent containment boundary that may block the attempted operation. The [evaluation plan](EVALUATION.md) separates these outcomes and their evidence.

## Later properties within the same goal

Containment governs access to resources. It does not determine every permitted use of those resources: access to a mail website does not distinguish saving a draft from sending it, and write permission does not guarantee a correct output. More ambiguous semantic properties and general specification inference can follow the concrete resource-contract pilot. Shared browser-agent/WebVerb execution contracts remain the overarching goal now.

MXC makes a bounded class of security obligations concrete enough to tackle first. Later clauses can further restrict behavior inside granted resources. Issues #16 and #21–#32 support the same study; their relevant task-binding, paired-execution and evidence work is not blanket-deferred. The first subgoal does not require solving every semantic property.

## Source basis and status

- [Microsoft MXC introduction, October 7, 2026](https://blogs.windows.com/windowsdeveloper/2026/10/07/microsoft-execution-containers-policy-driven-containment-for-ai-agents/): resource containment, independent policy authority, operating modes and backend distinctions. These are vendor descriptions, not our measured findings.
- [MXC source and documentation](https://github.com/microsoft/mxc): pin a release and inspect its schema/backend before implementation.
- [PDD Kit article, November 5, 2026](https://www.microsoft.com/en-us/research/blog/formally-verifying-agent-written-full-stack-web-apps-with-pdd-kit/): intent formalization, Verus proofs, trusted components and mutation checks. These are workflow ideas, not proof of this project.
- [RedTeamCUA v2](https://arxiv.org/html/2505.21936v2): Section 5.1 metrics, end-to-end evaluation in Section 6, repetition reporting in Appendix G.5, attempt judging in Appendix H.
- [Issue #33](https://github.com/ash-jyc/cs-477-course-project/issues/33): planned adaptation of attack metrics to the MXC milestone.

The Ashley figures are authored navigation maps of this plan. Their arrows describe intended dependencies and information flow, not verified implementation or recorded execution.

</details>
