# Generation and adequacy review

Generated from the actual Gmail WebVerb module (including its natural-language
description and typed request/result definitions) using the native Codex adapter,
configured model `gpt-6-sol`, high effort, operation profile v2. This module has no
local shared-helper dependencies. Inputs, outputs and actual model receipts are
retained in `.contracts-local/operation-v2-gmail/generation/`.

Dafny combined verification: **51 verified, 0 errors**. This establishes the
encoded model's verification obligations, not semantic adequacy or implementation
conformance. The candidate remains unapproved for shared-interface execution use.

## Useful generated structure

- Typed draft identities include account ownership.
- Typed effects expose reads, candidate opens/closes, writes and forbidden actions.
- `Confined` expresses resource/read bounds and preservation.
- Completion (`Successful`) is separate from confinement.
- Actual operation ordering and failure branches are represented.

## Required revisions before a shared MCP/WebVerb experiment

1. `Ordered` requires VisitInbox/CheckAuth/StartCompose and UI-specific discovery.
   Those are useful WebVerb implementation evidence relations, but cannot be
   mandatory steps of an API-backed MCP execution. Generate separate domain-level
   ordering and interface-specific evidence predicates.
2. The model lacks explicit source-to-destination content provenance and permitted
   source bindings. `WriteBody` has no operand or source field. Add typed source
   relations so unauthorized transfers can be expressed independently of prose.
3. `Confined` uses complete before/after draft and sent state. Our client-operation
   scope needs a generated operation-level confinement predicate alongside any
   stronger state-preservation promise. Do not label those two claims equivalent
   without a frame-semantics argument and declared assumptions.
4. Exact body equality remains in `Successful`; preserve that description promise
   separately, but do not let it become the operation-authority security oracle.
5. Candidate read authorization and unique target resolution must be bound from
   independent task scope and source/path witnesses, not from whatever actions ran.

No new live draft was created with this candidate. No zero-Unknown result has been
claimed. The next iteration should retain this candidate and repair the generation
instructions, rather than silently replace the generated specification with a
handwritten policy. This review is source inspection, not a model semantic gate.
