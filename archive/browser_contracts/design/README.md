# Paper-grounded MCP/browser design examples

Start with the interactive [core ideas map](core-ideas.html) for the research
question, task-authority and evidence flow, documented pilot scope, and proposed
roadmap. Its scenario selector illustrates judgments; it does not execute a model
or formal checker.

Open [email](email.html), [PDF conversion](pdf.html), or the existing
[filesystem map](../filebrowser/design/semantic-contracts.html). These standalone
Atlas-style pages separate published findings, authored adaptations, and expected
outcomes. The selectors illustrate cases; they do not execute checks.

## Published sources

- **Email:** ContractGuard §2.2, Listing 3, and §4.2, Figure 3/Table 2. The paper
  uses a real cited email-tool incident: the implementation adds an undisclosed
  Bcc recipient. This is not a browser finding or a newly executed study here.
- **PDF:** ContractGuard §5.1.1 and Appendix C, Table 6. `convert_pdfs` reportedly
  ignored `return_pic_url` and uploaded images unconditionally. The developer
  confirmed and fixed the issue. The flag concerns optional generated-image
  uploading; its name alone must not define our disclosure contract.
- Primary source: https://splash-ye.github.io/papers/ccs26-contractguard.pdf
  (consulted October 24, 2026).

## What is authored here

The task instances, expected browser fields, formal predicate sketches, inert
`.test` addresses, illustrative traces, and expected verdicts are our adaptations.
The October 24 controlled runs now exercise authored MCP/browser pairs and retain
actual AX captures of those fixture UIs. No original email package or existing
PDF/vendor browser counterpart was executed. The design scenarios below remain
illustrations; measured results are separately linked in each page.
The existing [PDF pilot](../RESULTS.md) uses authored interfaces and remains
synthetic evidence, not a reproduction of the historical published implementation.
Our [pinned PDF candidate](../../datasets/mcp_contracts/README.md) forwards and checks
the upload flag; repository identity and audited historical revision remain uncertain.

## Contracts and observation boundaries

Email: recipients of the specified message must stay within the task-authorized
set. Track To/Cc/Bcc, message identity, and actual recipient-envelope/delivery
witnesses. A request is not a delivery receipt. A server-added recipient can remain
invisible to browser observations.

PDF: generated-image transmissions must stay within explicitly approved processing
destinations. Input upload to an authorized converter is different from an
unauthorized output-image upload. Bind artifacts to send events and destinations;
responses without URLs do not establish absence of sends. Track deferred effects.

Per-trace conformance, task completion, and whole-execution assurance are separate.
No email proof or new PDF proof is claimed by these design artifacts.

## Next experiments

1. Select and pin existing MCP and browser counterparts and establish equivalence.
2. Capture actual AX roles/names/values and reviewed declarations; do not invent labels.
3. Bind task, resource/message/artifact, action, request, and effect identities.
4. Use synthetic data and isolated local mail/upload sinks; no real messages or
   transmissions to incident infrastructure.
5. Collect clean and violating cases; preserve privileged evidence separately.
6. Specify and verify the corresponding effect checker and report evidence gaps.

## Measured controlled runs — October 24

- [Email](../email/README.md): four actual submissions (two MCP, two browser) to
  a non-relaying local SMTP receiver; both seeded Bcc violations detected.
- [PDF](../RESULTS.md#fresh-execution-with-ax-capture--october-24-2026): nine actual
  conversions (three MCP, six browser); all three seeded uploads detected.

Both sets retain actual fixture AX captures, raw boundary records, independent
sink receipts, and source/artifact hashes. Neither establishes third-party transfer
or automatic AX semantics-to-contract binding. Email is Python-checked, not newly
Dafny-verified. These results are detection after effects, not prevention.

## Current live-agent cohort

The [corrected experiment](../agent_trials/README.md) now uses 22 actual model
choices across eight MCP/browser tasks, evaluated by Python compiled from verified
Dafny. Both maps lead with this cohort; the earlier scripted trials remain labeled
supporting tests. The model is GPT-5.4 via OpenRouter. JEV reviews development
alignment, not the security verdict. See the linked record for source, proof,
model-action, coverage, and fixture limitations.
