# Working notes on verifying browser agent behavior

Updated October 20, 2026. These are editable research notes for the direction in [tab 2 of the proposal](https://docs.google.com/document/d/1qUepxmwUeRrVP-KomSvNO2wjb0QtszTAgYoQNmIbIJA/edit?tab=t.p4j9zoliqghb), incorporating the subsequent discussion.

## Pinned research question

**Can security contracts identified for MCP-exposed functionality be used to detect violations in browser-agent executions of equivalent operations?**

This is the agreed research question. ContractGuard supplies the initial security properties; operation mapping, traffic collection, state observation, and optional OpenAPI support serve this question.

## Core idea

An application can expose an operation through both an MCP tool and a browser UI. For equivalent operations, correctness should be evaluated against the same behavioral requirements, regardless of the interface used to invoke them.

The project studies whether browser-agent executions can be mapped to those application operations and checked against shared security contracts. ContractGuard's published security examples and findings are the initial source of properties: disclosure control, read-only guarantees, recipient confinement, and resource scope. Existing MCP descriptions, implementations, and supporting documentation help instantiate those properties for a selected application. The contract ultimately describes application behavior.

## Current scope decisions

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

These are proposed evaluation choices, not completed experiments for this direction.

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

The proof concerns the checker and event model. Connecting it to the pinned question still requires validating browser/MCP event mappings and the completeness of relevant observations. No Dafny model or proof for this candidate has been implemented yet.

### What contracts alone establish

Dafny supports preconditions (`requires`), postconditions (`ensures`), and state reasoning. A method's implementation must establish its postconditions under its preconditions. See the [Dafny tutorial](https://dafny.org/dafny/OnlineTutorial/guide).

A specification without an implementation can be assumed when reasoning about callers; that does not verify the external tool. Dafny explicitly distinguishes this situation for body-less and external methods. To claim a proof, identify the modeled implementation, checker algorithm, or logical implication actually proved, along with any assumed contracts. See the [Dafny reference on body-less methods, §8.15.4](https://dafny.org/dafny/DafnyRef/DafnyRef).

Runtime monitoring and formal proof can complement each other: verify the checker in Dafny, then use it on collected executions. Detecting a forbidden upload after it occurred is not prevention. An enforcement claim would additionally require intercepting every relevant effect before it happens, at the layer where it can actually be blocked.

### Candidate next milestone

Choose one published security requirement, define minimal state and event types, and separate the candidate contract from the intended security property. Demonstrate a satisfying behavior, a small implementation, and either a sufficiency proof or a concrete counterexample. Keep assumptions explicit and avoid proving the property by assuming it. This milestone precedes checker implementation and browser/MCP integration and supports the pinned question without reviving the earlier delegation/composition project.

## Questions for the next edit

1. Which ContractGuard security scenario has an accessible MCP/browser operation pair and sufficiently observable effects?
2. What is the smallest useful contract and operation representation?
3. Which checks can use traffic alone, and which require backend evidence?
4. How should execution boundaries and ambiguous mappings be handled?
5. Which comparison best demonstrates the benefit of sharing contracts across interfaces?
6. Which UI variations test generalization beyond the examples used to build the mappings?
