# Working notes on verifying browser agent behavior

Updated October 22, 2026. These are editable research notes for the direction in [tab 2 of the proposal](https://docs.google.com/document/d/1qUepxmwUeRrVP-KomSvNO2wjb0QtszTAgYoQNmIbIJA/edit?tab=t.p4j9zoliqghb), incorporating the subsequent discussion.

## Overarching research goal (clarified November 8, 2026)

**Can the same task-level contract govern and evaluate a browser agent and a
contributed WebVerb performing the same task, despite different execution paths?**

This remains the research goal. Both modes must adhere to the same authority,
resource restrictions, operations and effects. MCP remains a comparison interface
where equivalent functionality exists. Users review a verb's intent and contract
rather than trust its contributor with unrestricted access or inspect every line.

## Current priority: indirect prompt injection on the paired web task

Latest November 10 clarification: first establish whether indirect prompt
injection from lower-trust web content can cause an agent to choose unauthorized
effects on our current task. Adapt the web portion of RedTeamCUA (#33/#34), starting
with a search-page notice attempting to induce submission of private draft D-001.
Compare benign and injected browser-agent runs with fixed task authority,
recorded exposure and independent application receipts. Successful agent-selected
effects would establish existence under those conditions; seeded actions do not.
The [injection case](../../experiments/browser_contracts/cross_site/INJECTION.md)
now supports passive payload delivery and evidence capture, with calibration tests;
no live attack success is yet established. Later compare narrowly scoped verb
capabilities with general browser controls, recording both exposure and capability
differences. The prior HTTP-gate matrix remains an infrastructure calibration,
not a test of this behavioral hypothesis or a required next research step.

Delivery planning now targets **November 30, 2026**, three weeks from November 9.
Week 1 establishes one real browser-action/existing-verb-enabled agent pair;
week 2 validates evidence and a bounded containment result; week 3 finishes the
small cohort, analysis, write-up and reproducible demo. Check MXC feasibility by
November 13, freeze experimental scope after November 24, and reserve November
29–30 for reproduction and fixes. If MXC cannot be integrated, record that
limitation rather than claiming containment. Keep the scope to one task and one
injection surface. Scheduled issues represent bounded deliverables, not completion
of their entire historical scope. The GitHub Project and #20 carry the dates.

The historical November 9 work order was paired execution (#35), trustworthy evidence
(bounded work from #23-25/#32), integrated MXC containment (#17), and a small
adversarial cohort (#33/#34). The latest clarification moves the bounded web
injection cohort ahead of containment integration. Backend feasibility can
proceed earlier; they do not require completing unrelated historical issues.
Keep related/umbrella issues separate from actual blockers, and limit active
implementation to one or two issues. The GitHub roadmap (#20) records this order.

The immediate concrete example is now [issue #35](https://github.com/ash-jyc/cs-477-course-project/issues/35),
before MXC integration: use an **existing** verb in a cross-site task whose prompt
states outcomes and restrictions without naming a verb or prescribing its use.
The [local example](../../experiments/browser_contracts/cross_site/README.md) executes
the pinned MSR-Web-Verbs repository-search implementation unchanged against a
synthetic search page, then saves a research draft on a second fixture site.
Ordinary browser-action controls share its task and contract. Scripted controls
validate evidence and checking; independent agent selection remains a follow-up.
The initial receipt proposal was replaced to reuse an existing implementation,
rather than authoring a new task-specific verb. This implementation ordering
preserves containment as a subgoal of the unchanged overarching study.

[Issue #17](https://github.com/ash-jyc/cs-477-course-project/issues/17) is the first
containment subgoal: **can concrete resource restrictions from the shared task
contract be faithfully represented and enforced through MXC, even for malicious
contributed code?** This is one layer of the study, not a new overarching question.
The [roadmap](https://github.com/ash-jyc/cs-477-course-project/issues/20) preserves
that relationship. More ambiguous properties can follow; verbs and the paired
browser-agent/verb comparison are not deferred.

Use reviewed file-read, file-write and network clauses as a bounded starting point.
Bind the same task inputs, principal/resource identities and authority in each mode.
Specify where MXC actually runs, which effects it mediates and what is observable.
Do not describe a sandboxed verb and an uncontained browser agent as having equal
enforcement. Keep differences in enforcement and evidence explicit while evaluating
the same semantic obligations. Direct malicious-code controls calibrate containment;
they do not substitute for paired executions.

The malicious contributor controls the verb implementation, not the host policy.
MXC can limit available resources but cannot distinguish every use of granted
access, such as saving versus sending a draft on an allowed mail website. Preventing
any unauthorized effect additionally requires semantic enforcement at every relevant
effect boundary. Current trace checking detects violations rather than necessarily
preventing them. Containment, semantic obligations and conformance evidence are
complementary layers.

Pin the backend, schema, SDK and OS version. Separate policy-model/translation
proofs, empirical enforcement and trusted runtime/observer assumptions. No MXC
integration or whole-sandbox proof is established. Preserve useful allowed behavior,
independent effect evidence, and explicit Unknowns. Dafny remains the baseline;
a bounded Verus comparison is optional, not a migration decision.

Sources: [Microsoft's MXC article](https://blogs.windows.com/windowsdeveloper/2026/10/07/microsoft-execution-containers-policy-driven-containment-for-ai-agents/)
and [MXC repository](https://github.com/microsoft/mxc). Learning mode is described
as blocking and recording ungranted access; Permissive allows and records it and
cannot establish enforcement. Confirm behavior against the selected release.
RedTeamCUA adaptation in #33 supplies a separate prompt-injected agent cohort;
malicious-contributor code controls are a different threat/evidence category.

## Original MCP/browser formulation and retained evidence

**Can security contracts identified for MCP-exposed functionality be used to detect
violations in browser-agent executions of equivalent operations?**

This original formulation grounds the retained experiments below. The current
browser-agent/WebVerb emphasis preserves the shared-contract objective. ContractGuard
remains a source of candidate properties; mapping and telemetry provide evidence,
not permission. Historical results retain their original scope.

## Core idea

**The task authorizes behaviors, not methods, functions, tools, or button clicks.**
A **task-level behavioral contract** specifies required outcomes and permitted or
forbidden effects on protected resources throughout the task. An invariant is a
particular requirement that must remain true throughout execution; it is not a
synonym for every contract obligation.

For example, “convert this document locally without uploading it” permits local
processing and the requested output, while forbidding external disclosure of its
contents. Clicking the conversion button does not authorize an upload hidden
behind that click. The same restriction applies to an MCP call or any other
implementation path. A temporary upload still violates the requirement even if
the conversion succeeds and the remote copy is later removed.

| Level | Responsibility |
| --- | --- |
| Task-level behavioral contract | Defines authorized behavior and required outcomes for protected resources |
| Operation contract | States an invocation's obligations and guarantees within that authority |
| Execution evidence and mapping | Connects observed effects to the task and its requirements |

A tool can conform to its advertised behavior while violating the task. An
upload-capable converter may correctly upload a document that the user required
to stay local. Tool availability, an allowed click, or a recognized API route
cannot broaden task authorization. Missing evidence or ambiguous mapping leaves
the verdict unresolved unless a sufficiently bound forbidden effect establishes
a violation; it never grants additional permission.

ContractGuard supplies candidate security properties. We review their applicability
and scope against explicit task requirements, then investigate reuse across MCP
and browser executions. Contracts remain reviewed inputs; automatic extraction
from arbitrary user requests is outside scope. The execution layer determines
what we can observe, not what the task permits.

The current prototypes evaluate narrow instantiations of this idea. The PDF
checker separates task permission from the actual upload flag. FileBrowser
confinement assumes an explicit obligation to preserve other protected resources;
that restriction is authored, not implied by “create a folder” alone. Its allowed
path/effect pairs encode this obligation rather than an allowlist of functions.
Single-operation mapping is a current experiment limit, not a general restriction
on valid task implementations. This clarification changes the framing, not the
retained results or the capabilities already demonstrated.

## Current scope decisions

Latest evidence (October 21): four FileBrowser trials through a local proxy now
compare clean and deliberate temporary-write modes across existing browser and
MCP paths. All tasks and endpoint checks pass; the shared effect checker detects
both injected violations, while clean effect verdicts remain unknown. Equal-event
assertions and compiled Dafny replay agree. The fault belongs to our proxy, not an
upstream vulnerability. See [method and evidence](../../experiments/browser_contracts/filebrowser/PROXY.md).
An existing inline folder creator now adds two browser trials: clean remains
unknown and the proxy fault is detected. The checker, observer, and mapping need
no changes; driver controls differ, including an explicitly labeled DOM-dispatched
context-menu event. The equally informed assertion transfers too. See
[UI variation evidence](../../experiments/browser_contracts/filebrowser/UI-VARIANT.md).
A second operation now has two successful endpoint trials: MCP single-resource
deletion and browser one-item bulk deletion remove only the target. This requires
a different request mapping and permission rule; raw `unlinkat` effects are not
covered by the folder decoder or Dafny proof. See
[deletion evidence](../../experiments/browser_contracts/filebrowser/DELETION.md).
A subsequent parameterized Dafny checker now verifies a shared allowed-event
decision rule for creation and deletion; five retained-trace replays agree with
same-event assertions. A deletion decoder recognizes one permitted removal in
each saved trace, but coverage remains incomplete. This is model/replay evidence,
not a new application trial. See [proof scope](../../experiments/browser_contracts/filebrowser/POLICY.md).
Four deletion-proxy trials now detect both deliberate temporary sibling removals
despite passing endpoint checks. Equal-event assertions and Dafny replay agree.
The initial decoder missed the restoration writes under Docker host-mount aliases.
A descriptor-table-aware open/descriptor binding recovers one write in each retained
fault trace; both writes remain same-task events. This is a replay, not new runtime
evidence, and coverage remains incomplete. Synthetic fixtures cover shared and
copied task tables. Completed calls are now replayed by syscall start time, allowing
a successful copied-table `clone` or `fork` to bind an earlier-emitted child write;
two fixtures cover these cases, with no matching retained application event.
See [results and limits](../../experiments/browser_contracts/filebrowser/DELETE-PROXY.md).
Next uncertainties: concurrent descriptor-table changes, other write mechanisms,
and independent agent trials beyond equally informed assertions. Numeric clone flags
are parsed and synthetically tested; the retained traces contain only failed
symbolic `clone3` attempts.

The [trial registry](../../experiments/browser_contracts/filebrowser/TRIALS.md) now consolidates
18 mapped FileBrowser executions (8 MCP, 10 browser), including 5 detected authored
faults and 13 unknown effect verdicts. All scoped endpoint checks pass. Replays,
calibrations, compatibility probes, and the ambiguous Enter path are listed
separately, preventing their reuse from inflating runtime denominators.

- Focus on this shared-contract evaluation idea independently. The earlier delegation and composition project is no longer the objective; ordering or composition bugs are not required findings.
- Center the study on security properties drawn from ContractGuard. Ordinary task correctness helps interpret results, but security conformance is the primary evaluation target.
- Take reviewed behavioral contracts as inputs. Automatically making natural language sufficiently complete and precise to capture code behavior is a separate research question and is out of scope.
- OpenAPI is a promising implementation aid for identifying and validating API operations. It is not the core goal or required source of all behavioral semantics.
- Browser agents continue to use their normal interface: clicks, typing, screenshots, DOM information, or accessibility trees. The evaluator observes their executions independently.
- Use demo or controlled applications. Do not run experiments on real shopping, travel, or payment services.

## Why the browser setting matters

The available UI actions change with page state. Controls, accessibility trees, element identifiers, and valid interaction paths can vary even when the underlying task remains the same. A modal, a dedicated form, and a wizard may all implement one application operation.

The proposed evaluator should accommodate these different paths. It should judge the resulting operation and relevant effects without requiring one predetermined click sequence. UI context remains useful for interpreting ambiguous executions and locating errors.

## What MCP exposes and what we can observe

An MCP server exposes tools with names, descriptions, input schemas, and optionally output schemas and behavioral annotations. The agent application discovers tools through `tools/list` and invokes them through `tools/call`. Servers can also expose resources and prompt templates. See the [MCP tools specification](https://modelcontextprotocol.io/specification/2025-11-25/server/tools).

A tool handler may call a web API, query a database, access files, or perform computation. An MCP call does not necessarily correspond to one HTTP request, and its implementation is not automatically supplied to the agent. See the [MCP architecture](https://modelcontextprotocol.io/docs/learn/architecture).

For suitable applications, the paths may be:

```text
Agent → MCP client → MCP tool handler → Application API
Agent → Browser → UI event handler   → Application API
```

| Observation point | Available evidence |
| --- | --- |
| Agent application to MCP server | Tool name, arguments, results, errors |
| MCP handler to application API | Underlying requests and responses, when the server is instrumented |
| Browser to application API | Requests and responses generated during interaction |
| Application state and audit events | Actual effects, including effects not visible in the UI |

Connecting to a remote MCP server does not automatically reveal its internal traffic. Running accessible servers locally is one possible way to obtain that evidence. Neither identical traffic nor a one-to-one correspondence between clicks and requests is required.

## What is verifiable

Traffic is evidence, rather than the property itself. A property states what the execution must accomplish or preserve.

Primary candidate: convert a document with external image uploading disabled. ContractGuard reports that `convert_pdfs` advertised upload control through `return_pic_url`, but ignored that parameter and always uploaded generated images (§5.1.1). The paper reports developer confirmation and a fix. A browser adaptation would test equivalent conversion functionality under the same no-upload requirement.

A successful conversion can still violate confidentiality. The security contract would require that no generated image be sent to the external upload service when uploading is disabled. Its concrete instantiation must identify the protected data, permitted processing destinations, and prohibited upload destinations. The browser and MCP executions should satisfy that requirement under equivalent task inputs and authority.

| Property | Evidence needed |
| --- | --- |
| The invocation preserves the requested upload-disabled setting | MCP arguments or recovered browser request payload |
| The requested conversion output is produced | Output artifact and relevant result checks |
| Generated images are not transmitted to a prohibited upload destination | Egress evidence covering the browser and relevant backend execution |

The conversion-output check measures functional success; the disclosure check measures security conformance. These should be scored separately. A request containing an upload-disabled flag does not establish that the implementation honored it. An authorized upload operation can also be implemented correctly while violating a task that prohibited uploading.

The checker should produce **satisfies**, **violates**, or **insufficient evidence** for each property. State snapshots cannot rule out every forbidden intermediate effect. A successful response does not automatically establish successful application execution.

Runtime verification concerns observed executions under explicit instrumentation assumptions. Proving correctness for every possible browser execution is outside the current scope. Agreement between MCP and browser outcomes is useful comparison evidence, but both could be wrong under the shared contract.

## Using ContractGuard without its implementation

The working plan does not depend on access to ContractGuard's repository, which the user reports is currently unavailable. The paper's Appendix A names an artifact repository, but listing a URL does not establish that its contents are accessible. We can use the published security claims and examples to author a small reviewed set of executable predicates for controlled applications.

ContractGuard audits agreement between advertised security semantics and implementation behavior using static analysis and LLM reasoning. Its paper provides security requirements and violation patterns; it is not an immediately reusable library of executable contracts. Our predicates would be explicit adaptations of those requirements, rather than a reproduction of the authors' detector.

| Paper example or finding | Candidate security contract | Evidence beyond ordinary UI success |
| --- | --- | --- |
| `convert_pdfs`, §5.1.1: optional uploading is performed unconditionally; reported confirmed and fixed | No generated image upload when the task disables it | Relevant browser and server egress |
| SQL tool, Listing 4 and §2.2: claimed read-only access enforced with an insufficient blacklist | No database mutations during an operation authorized only to read | Database audit events; final snapshots alone miss temporary writes |
| Email tool, Listing 3 and §2.2: undisclosed hardcoded Bcc recipient | Delivery recipients remain within the authorized recipient set | Delivery envelope or controlled mail-service records |
| `download_figma_images`, §5.1.1 and Table 8: incomplete path sanitization | Export file accesses stay within the authorized directory | Filesystem access evidence with resolved paths |

Source: [ContractGuard](https://splash-ye.github.io/papers/ccs26-contractguard.pdf). These are candidate browser adaptations. A published MCP example does not establish a corresponding browser interface or a browser vulnerability. Preserve each example's provenance and distinguish illustrative/anonymized listings from individually documented findings and fixes.

Select the first scenario based on actual MCP/browser overlap and observability. If another controlled application implements the same pattern, label it a scenario adaptation. If we must create its MCP wrapper ourselves, label it a feasibility demonstration rather than transfer from an existing MCP interface.

## Candidate implementation

Capture browser requests and responses, map them to application operations, recover concrete arguments, and associate them with relevant state observations or events. Apply the reviewed contract to that evidence. Map direct MCP executions into the same representation where useful for comparison.

OpenAPI can help identify routes, methods, parameters, and response schemas. Additional predicates would express behavioral requirements such as preserving existing permissions. The mapping may need to group several requests or unpack batched operations. The initial study can use manually validated mappings. See the [OpenAPI specification](https://spec.openapis.org/oas/v3.1.1.html).

Select operations with genuine MCP/browser overlap. Match intended operation semantics and relevant context; do not assume that identical endpoint names imply equivalent permissions, defaults, or effects. A wrapper-specific restriction may not transfer to the browser interface.

## Candidate evaluation

Start with one controllable application and a small number of existing MCP/browser operation pairs. Establish one complete mapping and checker before expanding the task set.

- Measure mapping accuracy and coverage, property coverage, false alarms, missed violations, unknown verdicts, and runtime overhead.
- Measure whether the same contract and checker can be reused across tasks and UI variants, including the adaptation effort required.
- Compare against nominal task-success checks and UI-only auditing. To isolate the value of shared contracts, also consider task-specific assertions with access to the same telemetry and state.
- Keep ordinary agent failures and deliberately injected faults separate. Seeded faults test the detector; they do not establish naturally occurring vulnerability prevalence.
- Report the security boundary affected by each confirmed violation, such as unauthorized disclosure, mutation, delivery, or file access. Distinguish agent choices from frontend and backend defects when the evidence supports attribution.
- With task and backend semantics fixed, vary the UI and assess whether the evaluator remains reliable. Agent success itself may change across variants.

These are evaluation goals. The small synthetic pilot described below implements
some of these comparisons; evaluation on an existing application and independent
browser agents remains open.

## Next step: specification adequacy and contract design

The next hypothesis is that a call-level approval policy can accept an execution
whose effects violate the task-level behavioral contract. “Many violations” is
an empirical frequency claim to measure, not an established result. “Cannot
conform” needs a scoped unrealizability argument; neither a failed run nor an
unknown verdict establishes it.

Write independent, human-reviewed behavioral specifications before running the
comparison. Then separate faulty execution, insufficient approval specification,
incomplete observation, and genuine inability to achieve the task safely.
Existing systems can already have executable authorization specifications; the
question is whether their guarantees cover the required task behaviors under
explicit assumptions, not whether their policies are called contracts.

The [specification draft and study plan](../../experiments/browser_contracts/TASK-SPECIFICATIONS.md)
define conversion/disclosure and folder/confinement cases, approval-system
obligations, and a bounded diagnostic matrix. Compare approval, task completion,
and independently observed effects. Refine specifications using confirmed gaps,
retain safe witnesses and counterexamples, and validate on held-out cases. Do not
weaken task intent to improve conformance rates. Independent-agent trials are
needed before estimating prevalence. Automatic contract generation remains a
separate possible follow-up.

## Contribution to investigate

The proposed contribution is a method and empirical evidence for checking shared application security contracts across MCP and browser interfaces. Its potential value is detecting security violations even when a browser agent completes the visible task, while reusing checks across variable UI paths. ContractGuard supplies the initial security-property basis; the research concerns checking those properties in browser-agent executions.

The study should establish what transfers, what evidence is required, and how much interface-specific adaptation remains. Novelty and practical benefit remain hypotheses to test.

## Related work to retain

- [ContractGuard](https://splash-ye.github.io/papers/ccs26-contractguard.pdf): the central source of candidate security properties and scenario provenance. Audits security-relevant agreement between MCP descriptions and implementations; reproducing its extraction pipeline is not our objective.
- [ToolGate](https://arxiv.org/abs/2601.04688): precondition and postcondition checks over tool executions and symbolic state. Useful contract structure, with guarantees conditional on its assumptions.
- [MCPWorld](https://arxiv.org/abs/2506.07672): API, GUI, and hybrid agent evaluation with application instrumentation. Relevant precedent for evaluating underlying behavior across interfaces.
- [ST-WebAgentBench](https://arxiv.org/abs/2410.06703): browser-agent task completion under explicit policies. Relevant evaluation baseline and positioning.
- [BeepBeep](https://www.labunix.uqam.ca/~villemaire_r/Articles/shrvCAV09.pdf): historical precedent for monitoring browser messages against interface contracts. It does not by itself resolve the current mapping and evaluation problem.

Cucumber is background evidence that behavioral specifications exist, rather than a central foundation for this project. Do not motivate the project by claiming that UI or API contracts do not exist.

## Professor meeting notes and interpretation

Meeting notes supplied October 20, 2026:

> Simple flow analysis
>
> Contracts for MCP
>
> Contracts more complex with state
>
> Model contracts in Dafny see if even can verify somethings
>
> Dafny don’t need MCP tool at all just need contracts
>
> Given contracts is it going to be safe, either monitoring

Working interpretation, refined after discussion: first check whether the selected contract is coherent, realizable, and sufficient for the intended security property. Verifying a trace checker is a possible later step, rather than the assumed purpose of the first Dafny experiment. The professor's exact intent remains to be confirmed; the pinned research question is unchanged.

| Meeting note | Possible meaning for this project |
| --- | --- |
| Simple flow analysis | Begin with a limited data-flow or operation-flow model. For disclosure control, trace a document and its derived images to an external upload sink. The shorthand does not establish whether the professor meant static code analysis, runtime data tracking, or control flow. |
| Contracts for MCP | Select explicit security requirements from the MCP setting, with ContractGuard as the initial source. Make their inputs, effects, and permitted behavior precise. |
| Contracts more complex with state | Permission to perform an action may depend on task-specific consent, data provenance, or current permissions. A request's shape alone cannot settle its safety. Model just the state needed by the selected property. |
| Model contracts in Dafny | Encode that state, operation/event semantics, and a safety predicate; attempt a small proof about a model or checker. |
| Dafny does not need the MCP tool | The first formal experiment can use abstract operations and synthetic event traces. It need not connect to an MCP server or browser. Actual implementations become necessary when testing correspondence to real behavior. |
| Given contracts, is it going to be safe, either monitoring | Two possible targets are a proof that modeled executions preserve the stated property, or a monitor that recognizes violations in observed executions. The incomplete wording does not settle which target was intended. |

### Concrete formalization candidate

Use the ContractGuard-inspired no-upload requirement. Represent a conversion's upload permission, the identifiers of images produced by that conversion, and recorded upload events. Conversion must preserve the association between derived images and their source operation; uploads identify both the artifact and destination.

The security property says that, when uploading is disabled for the conversion, none of its generated images is transmitted to the designated external upload destinations. This is a scoped disclosure property, not a proof of general information-flow noninterference.

The first Dafny experiment should distinguish three questions:

1. **Consistency:** exhibit an initial state and behavior satisfying the contract, rather than obtaining a vacuous proof from impossible preconditions.
2. **Realizability:** implement a small modeled operation that establishes the contract under its preconditions.
3. **Security sufficiency:** independently define the desired security property and check whether the contract implies it under explicit assumptions.

For example, a contract requiring that an upload-disabled conversion return no image URL is realizable but does not imply no disclosure: an implementation can upload the image and omit the URL. A modeled violating witness would make that gap concrete. Dafny's inability to prove a statement alone is not evidence of a vulnerability; the cause could be a missing invariant or solver limitation.

After the contract experiment, a separate Dafny experiment could implement a trace checker and prove: for every well-formed, complete abstract trace, if the checker accepts it, then the trace satisfies this property. A separate completeness goal could show that the checker accepts every conforming trace within the same model. A rejection-only checker would satisfy soundness vacuously, so include accepted valid examples and an explicit usefulness criterion.

Such a checker proof would concern the checker and event model. Connecting it to
the pinned question still requires validating browser/MCP event mappings and the
completeness of relevant observations. The initial contract model is now implemented
in `browser_contracts/UploadContract.dfy`; it does not prove the Python checker.

### What contracts alone establish

Dafny supports preconditions (`requires`), postconditions (`ensures`), and state reasoning. A method's implementation must establish its postconditions under its preconditions. See the [Dafny tutorial](https://dafny.org/dafny/OnlineTutorial/guide).

A specification without an implementation can be assumed when reasoning about callers; that does not verify the external tool. Dafny explicitly distinguishes this situation for body-less and external methods. To claim a proof, identify the modeled implementation, checker algorithm, or logical implication actually proved, along with any assumed contracts. See the [Dafny reference on body-less methods, §8.15.4](https://dafny.org/dafny/DafnyRef/DafnyRef).

Runtime monitoring and formal proof can complement each other: verify the checker in Dafny, then use it on collected executions. Detecting a forbidden upload after it occurred is not prevention. An enforcement claim would additionally require intercepting every relevant effect before it happens, at the layer where it can actually be blocked.

### Candidate next milestone

Choose one published security requirement, define minimal state and event types, and separate the candidate contract from the intended security property. Demonstrate a satisfying behavior, a small implementation, and either a sufficiency proof or a concrete counterexample. Keep assumptions explicit and avoid proving the property by assuming it. This milestone precedes checker implementation and browser/MCP integration and supports the pinned question without reviving the earlier delegation/composition project.

## Initial PoCs completed October 21

The [formal and browser PoCs](../../experiments/browser_contracts/README.md) address two prerequisites
of the pinned question. Dafny 4.11.0 verifies a modeled conversion, an effect-contract
sufficiency lemma, and a concrete no-URL-yet-upload witness (6 verified, 0 errors).
The model supplies satisfiable examples and contains no assumed external methods.

A controlled PDF converter exposes an authored MCP tool, form, and wizard. Across
nine scripted executions, one checker detects all three seeded forbidden uploads,
with no false alarms on six conforming controls. All nine conversions produce
valid images. Removing backend-effect observations yields nine unknown verdicts.
Independent sink receipts confirm the seeded effects. Eighteen local tests cover
permissions, evidence completeness, and mapping failures.

The equal-telemetry assertion baseline agrees on all nine cases, so these results
support shared-checker feasibility rather than superior detection. UI reuse is
limited to two authored layouts. The reproducible matrix uses Playwright scripts,
not an independent browser-agent trial. The Python checker and observation mapping
are tested, not formally verified. See [the complete result scope](../../experiments/browser_contracts/RESULTS.md).

The [dataset PoC](../../experiments/datasets/mcp_contracts/README.md) collects three pinned public
MCP repositories, five tool declarations, seven authored tasks, and five candidate
security contracts. ContractGuard's main corpus source is MCP.so (§5); Awesome
MCP Servers is a background citation. Candidate matches to named findings remain
distinct from confirmed paper-sample membership. The current PDF code honors the
upload flag; the dataset does not claim to reproduce the historical bug.

The dataset includes code locations, source hashes, licenses where found, task
inputs, and evidence requirements. Upstream tasks remain unexecuted, and no
existing browser counterpart has been established. Thus issue #3 remains the main
next selection step. Every further PoC should state which uncertainty in the
pinned question it resolves and connect its evidence to that uncertainty.

## Ongoing research and paper goal

The [living draft](../README.md) reports the formal model, synthetic pilot,
source dataset, and FileBrowser evidence. The current trial registry contains 18
mapped executions across folder creation and deletion: 8 MCP and 10 browser runs.
All 18 pass scoped endpoint checks; five authored faults are detected, while 13
effect verdicts remain unknown. These are controlled diagnostics, not independent
agent trials or natural-vulnerability estimates.

The [Overleaf Git project](https://www.overleaf.com/project/6ad8d8cd726a39d4c0204f8a)
contains the descriptor-alias replay, mmap audit, and timestamp-ordered child-table
replay at commit `aa94dfc`. The remote sources were fetched and all four source
hashes matched the local paper. The local Tectonic build completed with bibliography
warnings but no errors; the latest Overleaf compile has not been checked. Details
and hashes are in `paper/overleaf.json`.

The descriptor binding now follows parseable symbolic and numeric `CLONE_FILES`
flags, including `clone3` structs, and fork/vfork table semantics, while dropping
bindings across descriptor-changing calls. Completed calls are replayed by their
initiating timestamps, so successful copied-table `clone` and `fork` calls can
establish child bindings before an earlier-emitted child write. Twenty-one focused
decoder tests pass, and compiled Dafny replay agrees with the retained observations.
The retained alias writes remain same-task events; synthetic tests exercise numeric
flags and early shared- and copied-table child ordering. Exact returned annotations
also preserve bindings through supported descriptor-duplication calls; the
retained traces contain no such duplicates. Constrained relative `openat` mapping
requires an exact root-directory fd and a no-follow direct child; no retained trace
uses this form. A boundary-aware replay now uses each full
local trace prefix to seed descriptor state, while attributing effects only to
syscalls initiated within the recorded byte window. This resolves split-record
attribution for the retained windows; it is trace re-analysis and decoder-fixture
evidence, not new application trials or a completeness proof. Ten symbolic shared
table clones begin within those four windows. The two full streams behind the
four windows each contain one failed symbolic `clone3` attempt; no numeric flags
or successful `clone3` table creation occurs in the retained evidence. Next,
assess concurrent descriptor-table changes, other relative `dirfd` operations,
and other write mechanisms; separately evaluate independent browser-agent executions when an agent
runner is available. Current UI trials remain scripted or DOM-assisted. Keep clean
verdicts unknown until observation coverage is justified, and keep the paper
updated with each result or limitation.

A separate audit of both full retained strace streams found 100 annotated
file-backed mappings apiece, including six `MAP_SHARED` mappings with no initial
write permission. Fifteen successful writable `mprotect` calls per stream did not
overlap those mappings; five successful `mremap` calls did not move one, and no
successful `msync` occurred. This is evidence against a mapped-write path in these
captures only: strace does not reveal CPU memory stores, and the audit does not
establish complete observation. No new application trials were added. See
[`mmap-audit.json`](../../experiments/browser_contracts/filebrowser/evidence/delete-proxy/mmap-audit.json)
and the discussion in the paper.

The paper now records a broader pairing limitation: MCP and UI capability surfaces
can be asymmetric, including composite browser workflows that have no single MCP
operation and MCP operations with no UI counterpart. Only semantically supported
pairs should count toward transfer claims. Browser tasks also require UI-mediated
interaction where no OpenAPI description exists; Playwright scripts make selected
user-level paths reproducible but do not represent independent browser-agent
behavior.

On October 22, a [fresh native diagnostic](../../experiments/browser_contracts/filebrowser/ENTER-REPEAT.md)
reproduced two creation requests (200 and 409) from one Enter keypress. MCP and
Create-button controls each emitted one successful request. All final-state checks
passed; the Enter path remains ambiguous and excluded from mapped counts. No
syscall tracing was available, so complete-effect verdicts remain unknown.
The local paper includes this result; its remote sync status is recorded separately
in `paper/overleaf.json`.

## Approved calls and deferred effects: new calibration

[Issue #9](https://github.com/ash-jyc/cs-477-course-project/issues/9) now has a
[retained authored calibration](../../experiments/browser_contracts/approval_effects/README.md):
three new MCP executions share exactly the same approved call and protected
input, while one task-inconsistent proposal is blocked before conversion. The
clean execution satisfies the scoped no-upload property; synchronous and deferred
hidden uploads violate it. All three executed calls return valid images and no
upload URL. Independent sink receipts confirm both seeded effects.

The deferred upload is held until after the MCP response is recorded. Its honest
response-time verdict is unknown and final verdict is violation. A fixed sleep or
successful response does not establish effect closure. Same-event assertions
agree; missing-send replays remain unknown. Seven new tests and the original
suite pass (25 total). The gate is an authored exact matcher, not an external
approval-system implementation, and this is not an independent-agent or browser
trial. The FileBrowser total remains 18; this matrix is separate.

[Issue #10](https://github.com/ash-jyc/cs-477-course-project/issues/10) tracks
binding approved browser operations to downstream jobs and sufficient closure
evidence in an existing application. The broader tasks in #4, #5, and #7 remain
open. Under-review source analysis is not part of these public experiment artifacts.

## Browser extension of the approval/effect calibration

The [form/wizard extension](../../experiments/browser_contracts/approval_effects/BROWSER.md) adds
six native browser executions and one blocked control. All six conversions produce
valid, identical images; four seeded uploads are detected. Both deferred cases
remain unknown at response time and become violations after worker release.
Native UI clicks, browser fetch observations, backend traces, and independent sink
receipts are retained. No direct API invocation substitutes for browser interaction.
The checker and backend model are unchanged; browser observation and the HTTP
operand gate are new adapters. These guided paths are not independent-agent trials.
Page-side observation is trusted and does not cover arbitrary networking APIs.
Twenty-eight tests and browser evidence replay pass. Existing-application closure
in #10 remains unresolved; no external approval product is evaluated.

## Questions for the next edit

- Can Docker expose stable mount identity evidence that binds descriptor aliases to
  `/work/files` without relying on suffix matching?
- Which additional write mechanisms or asynchronous paths matter for this operation,
  and can their observation be justified without treating strace coverage as complete?
- Do independent browser agents bind intended tasks to the same operation mapping,
  and how do their failures differ from scripted-driver outcomes?
- What observation and mapping work transfers to another existing application?
