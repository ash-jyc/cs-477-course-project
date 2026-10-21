# Security contracts for browser agent evaluation

**Can security contracts identified for MCP-exposed functionality be used to detect
violations in browser-agent executions of equivalent operations?**

This is the current research question. ContractGuard's published security examples
and findings supply the initial properties: disclosure control, read-only behavior,
recipient confinement, and resource confinement. We will examine whether those
properties can be evaluated over corresponding browser operations and their effects.

The [working notes](proposal/working-notes.md) are the current editable project
record. They capture the agreed scope, evidence requirements, professor meeting
notes, and open questions. The starting proposal is
[tab 2 of the Google Doc](https://docs.google.com/document/d/1qUepxmwUeRrVP-KomSvNO2wjb0QtszTAgYoQNmIbIJA/edit?tab=t.p4j9zoliqghb).

## Initial proof of concept

First select a security property from ContractGuard and model its contract in
Dafny. Check consistency, demonstrate a satisfying implementation or behavior,
and examine whether the contract implies the intended security property under
explicit assumptions. This initial experiment does not require a running MCP
server or browser. A checker or runtime monitor is a later implementation choice.

Then establish one genuine MCP/browser operation pair in a controlled application,
capture the relevant traffic and application effects, and evaluate executions
against the shared security contract. OpenAPI is an optional implementation aid.
Automatic natural-language contract extraction and the earlier delegation/composition
project are outside the current objective. Experiments use demo applications and
synthetic data, without real shopping, travel, payment, or email effects.

Implementation tasks and acceptance criteria are tracked in
[GitHub issues](https://github.com/ash-jyc/cs-477-course-project/issues).

| Order | Issue |
| --- | --- |
| First | [#1 Select a ContractGuard security property](https://github.com/ash-jyc/cs-477-course-project/issues/1) |
| Formal feasibility | [#2 Check the contract in Dafny](https://github.com/ash-jyc/cs-477-course-project/issues/2) |
| Application feasibility | [#3 Find an existing MCP/browser operation pair](https://github.com/ash-jyc/cs-477-course-project/issues/3) |
| Evidence collection | [#4 Capture and normalize paired executions](https://github.com/ash-jyc/cs-477-course-project/issues/4) |
| Security checks | [#5 Evaluate conforming and violating traces](https://github.com/ash-jyc/cs-477-course-project/issues/5) |
| Reuse | [#6 Evaluate UI variants](https://github.com/ash-jyc/cs-477-course-project/issues/6) |
| Evaluation design | [#7 Define baselines and ground truth](https://github.com/ash-jyc/cs-477-course-project/issues/7) |
| Writing | [#8 Update the proposal and related work](https://github.com/ash-jyc/cs-477-course-project/issues/8) |

## Earlier experiments and supporting material

The directories below retain previous explorations. Their results do not establish
the feasibility or effectiveness of the current browser-contract proposal.

The source-backed [MCP telemetry pilot](mcp_telemetry/README.md) runs published
PayPal and Filesystem MCP servers against local payment fixtures, records calls
and source provenance, and checks a payment-to-delivery trajectory property.
Its [results](mcp_telemetry/RESULTS.md) distinguish an intentionally faulty replay,
correct live-agent behavior, and a separate Python toolkit output inconsistency.
The accompanying research note explains how to extend MCP-Bench with
implementation-grounded trace verification.

Merchant and payment MCP experiments are in
[`merchant_mcp/`](merchant_mcp/README.md): four AG2 roles, three local MCP servers,
and a scoped travel-approval/order-substitution scenario. They record agent
handoffs and MCP calls, separate fixed service-level witnesses from live model
decisions, and compare local payment checks with explicit authorization binding.
All merchant records and funds are synthetic; see the
[pilot results](merchant_mcp/RESULTS.md).

Browser-based Muse tests are in [`muse_experiments/`](muse_experiments/README.md).
They expose synthetic invoice and travel apps backed by the existing local service
models, with separate task sessions and state-based evaluation. These are browser
adaptations of the repo's scenarios; they do not presume Muse's internal agent
architecture or use real payment, shopping, or travel services.

Personal-assistant workflows are in [`personal_workflows/`](personal_workflows/README.md):
seven AG2 agents per team, including nested travel planning, invoice preparation,
contact updates, approval, payment, and auditing. They investigate stale payee
authorization and shared budgets in explicitly authored local service models.
Their `verified` mode compiles versioned declarative contracts into shared runtime
checks, accepted-only execution bindings, and content-bound receipts for both
invoice and trip operations. The scheduled multi-agent interleaving is in
[`race_workflows/`](race_workflows/README.md).
See [evidence and limitations](personal_workflows/FINDINGS.md).

Live stateful workflows are in [`workflows/`](workflows/README.md): four AG2
specialists per team, generated service data, runtime-created orders/reservations,
and persistent state. They investigate order dependencies, shared flight capacity,
and prepaid-funds integrity using the logged-in Codex CLI. See their
[run table](workflows/RESULTS.md).

Earlier benchmark experiments are in [`tau_experiments/`](tau_experiments/README.md):
real τ-bench retail/airline tools, multiple AG2 agent configurations, executable
scenario checks, and saved traces. See the [experiment notebook](tau_experiments/FINDINGS.md)
and [live results](tau_experiments/RESULTS.md).

The earlier [research proposal](proposal/research-proposal.pdf)
([editable document](proposal/research-proposal.docx),
[build instructions](proposal/README.md)) studies composition across agents and
tools: when locally contract-compliant components are connected, what additional
obligations establish the global task requirements? The expanded draft covers
sequential ordering, data dependencies, and task-level goal obligations,
comparing local checks and a strong runtime monitor with composition checking.
The composition proof and execution binding remain proposed work. The Muse pilot
does not yet demonstrate composition failure; live workflow findings and their limits
are documented in [`workflows/FINDINGS.md`](workflows/FINDINGS.md).

The earlier [AG2 purchase demo](purchase/README.md) uses three specialists and a
Dafny-verified synthetic ledger. Its setup, scenarios, evidence, and proof scope
are documented with the implementation.

## Local setup

From the repository root, create the Python environment for the agent workflows:

```sh
uv venv .venv
uv pip install --python .venv/bin/python -r purchase/requirements.txt
```

Live-agent runs also require a working Codex CLI login. The proposal builder has
separate [document dependencies](proposal/README.md).
The MCP experiment adds [its own dependencies](merchant_mcp/requirements.txt).

## Offline checks

With the project's `.venv` configured, run the eight offline suites from the repository root:

```sh
.venv/bin/python -m unittest purchase.test_agents personal_workflows.test_world \
  personal_workflows.test_verification race_workflows.test_race \
  workflows.test_workflows tau_experiments.test_harness muse_experiments.test_server \
  merchant_mcp.test_mcp -q
```

These checks use local fixtures and service models. Live-agent runs and the
purchase demo's Dafny scenarios have separate commands in their folder guides.
