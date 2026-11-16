# Gmail WebVerb: source reasoning pilot

Related: GitHub #30 (generation), #31 (code reasoning), #32 (coverage).
This is a manual source-derived summary, not a verified Python/JavaScript model.
It does not audit general description/code alignment or certify site internals.

## Identity

Source: `VerbsCreation/verbs/google_com/mail_google_com/create_draft/create_gmail_draft.py`.
SHA-256: `f376cc7b8b3648351c4f67da0fa1d346c31f234d768f42e9059247b498eceedb`.
The current source hash equals the hash in retained
`experiments/browser_contracts/service_pairs/evidence/webverbs-20261026/provenance.json`.
This binds the inspected module to recorded provenance, not an attestation of the
full runtime/dependencies. The caller-provided page and request remain inputs.
Standalone `__main__` CDP-discovery code is outside the verb entrypoint.

## Source-supported facts

- Entrypoint `create_gmail_draft` rejects empty To/subject before navigation.
- Its explicit `page.goto` targets are the constant Gmail inbox and drafts URLs.
  Redirects and site-triggered requests remain external behavior.
- To/Cc/Bcc values flow from request lists through `_enter_recipients` to their
  respective fields. Committed chips/residual inputs are read back for validation.
- Subject comes from `request.subject`. The body insertion is
  `page.keyboard.type(request.body)` after focusing the compose body. No page-read
  value is concatenated into this body argument by the verb's Python code.
- The entrypoint calls Compose once, then fills fields and invokes Save & close.
  No explicit Send, attachment upload, clipboard read, external-site content fetch,
  or local-file read appears on the reachable entrypoint/helper path reviewed.
  This is an explicit-call fact, not a guarantee about browser/site effects.
- Embedded JavaScript reads recipient chips, residual recipient fields, draft rows,
  subjects, thread identifiers and empty/list state. `_compose_dialog` also changes
  `data-webverb-compose` DOM attributes. Those instrumentation mutations must not
  be confused with persisted message edits.
- Draft lookup polls visible rows and compares subjects. With multiple matching
  subjects it opens each candidate and reads its recipient chips, then closes it
  with Save & close. That conditional path can access existing drafts beyond the
  newly created target. A return alone does not establish which lookup branch ran.
- Body input can already contain text acquired by the caller from another site.
  The verb's direct request-to-body data flow does not authorize that upstream
  acquisition or establish provenance of the request itself.

## Implications for contracts and recording

A matched source summary can support the claim that the insertion argument is the
caller's supplied body without requiring an LLM to reinterpret every click. It
can identify a finite set of explicit operation sites and their data dependencies.
Do not fabricate per-click trace events from possible branches. To infer stronger
claims, explicitly assume correct binding of source, helpers, Playwright semantics,
page identity, selectors and relevant site effects, or collect the missing evidence.

The existing target-only S1 task policy is a manually authored prototype. Its
read authority must be reconciled with the verb-derived conditional discovery
behavior: either grant narrowly scoped discovery when justified by the task,
select a path with unambiguous identity, or report that the behavior exceeds the
chosen authority. Code containing the discovery path does not automatically grant
permission. Source inspection alone cannot prove the path was taken.

Separate evidence bases in reports: trace-observed, source-supported under stated
assumptions, and unresolved. This pilot reduces uncertainty about explicit source
operations and body argument flow; it does not upgrade the retained whole-task
Unknown to Satisfies. The pre-invocation Calendar snapshot and caller provenance
remain separate questions.

## Generator change

`src/contract_generation.py` now uses profile `verb-operation-contracts-v2` and asks for
these operation/control/data-flow distinctions. Previous generated contracts remain
v1 artifacts. Resume rejects a different profile; candidate-cache reuse requires
matching profile and prompt. Use fresh output and receipts for v2 generation.
No new generation, tests, formal verification or model review ran for this update.
The prompt is guidance to the model, not a deterministic semantic-adequacy gate.
