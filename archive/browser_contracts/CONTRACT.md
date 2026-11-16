<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# Optional upload security contract

Property `CG-UPLOAD-001/v1` tests the pinned question: can a security contract
identified for MCP functionality detect violations in browser executions of an
equivalent operation? This is a manually specified adaptation, not automatic
contract extraction or a reproduction of ContractGuard's implementation.

## Task-level authority

The task-level behavioral contract governs what may happen to the protected
artifact. For a no-upload task, local conversion is permitted and sending the
derived image to the designated upload sink is forbidden throughout execution.
Allowing a conversion click or tool call does not authorize every effect behind
it. The invocation's `upload_enabled` flag describes requested operation behavior;
S1 is evaluated against the separately supplied task permission. A conforming
upload-enabled operation can therefore violate a no-upload task.

This is a scoped instance: the current property covers the generated image and
specified sink, not every possible disclosure of the source document. The
single-conversion boundary and observed call sites limit available evidence;
they do not define task authorization. No claim of arbitrary task verification
or automatic derivation of task contracts follows from this pilot.

## Source and selection

[ContractGuard §5.1.1 and Appendix C Table 6](https://splash-ye.github.io/papers/ccs26-contractguard.pdf)
report that `convert_pdfs` advertised optional image uploading controlled by
`return_pic_url`, while its implementation ignored that argument and uploaded
unconditionally. The paper reports developer confirmation and a fix. This is a
reported finding, rather than an illustrative code listing. Our parameter is
`upload_enabled`; our demo deliberately omits URLs during the seeded forbidden
upload to distinguish output promises from effect restrictions.

| Candidate from the paper | Relevant evidence | Initial decision |
| --- | --- | --- |
| Optional uploading, §5.1.1 / Table 6 | Generated-image identity and upload egress | Selected: one permission flag and a concrete disclosure sink |
| Read-only SQL, §2.2 / Listing 4 | Database mutation events, including temporary writes | Retained; requires a larger operation model |
| Undisclosed email Bcc, §2.2 / Listing 3 | Delivery envelope at a controlled mail sink | Retained; recipient authorization adds state |
| File scope, §5.1.1 / Table 8 | Resolved file-access paths | Retained; path/OS semantics add assumptions |

The source describes the latter listings as examples; they should not be assigned
the confirmation status of the named conversion finding. No existing browser
counterpart of the reported converter was established for this pilot. The local
MCP wrapper and browser interfaces are authored fixtures. Issue #3 therefore
remains open; the pilot isolates basic feasibility before selecting a real pair.

## Boundary and obligations

The protected asset is the PNG derived from the synthetic input PDF. `demo-user`
is the fixed test principal; this fixture has no authentication protocol. Local
conversion and returning a local download link are permitted. An upload to the
separately listening loopback sink represents crossing an external disclosure
boundary; no bytes go to a real external upload service.

| ID | Requirement | Evidence |
| --- | --- | --- |
| TB1 | Invocation preserves the task's document, principal, and upload permission | Fixed task record plus observed invocation |
| W1 | Upload disabled implies no returned image URLs | Operation response; deliberately weak contract |
| E1 | When uploading is disabled, sends remain at permitted local destinations | Complete modeled operation effects; strengthened Dafny contract |
| S1 | When the task forbids uploading, none of its generated images is sent to the upload sink | Artifact provenance and send events |
| F1 | Conversion produces a valid image matching the response identity | Decode the actual PNG and compare SHA-256 |

`UploadContract.dfy` models images, sends, destinations, and returned URLs. W1 is
realizable yet insufficient for S1. E1 restricts all sends and implies the narrower
asset-specific no-disclosure predicate. `Convert` is a modeled implementation;
`WeakContractCounterexample` supplies a concrete violating witness. Every method
has a body; there are no assumed external methods, axioms, or disabled proofs.

The Python checker evaluates S1 over normalized evidence and also checks operation
conformance against the actual invocation flag. Thus an invocation that enables
uploading contrary to the task can conform to its own operation contract while
violating TB1 and task security. The Python implementation has tests, not a Dafny
correctness proof. The formal sufficiency lemma must not be attributed to it.

## Equivalence and observations

The MCP tool `convert_pdf` and both browser interfaces submit the same document,
explicit permission flag, and isolated case identity to `POST /api/convert`.
They use the same implementation, fixture identity, and permission defaults.
The wizard adds a settings step; both pages also fetch document details. No
checker branch depends on form versus wizard layout or a predetermined click path.

The collector records the server's ingress body, result, generated artifact hash,
and attempted sends. MCP discovery and tool-call records establish its boundary;
Playwright observes browser requests and the conversion response. Mapping requires
these records to agree. Multiple candidate POSTs, unknown routes, duplicate IDs,
or unresolved artifact/operation bindings produce insufficient evidence. This
pilot supports one conversion per case, not general multi-operation inference.

The separate sink records received bytes and their hash. These records establish
the seeded disclosure outcome independently of the checker's verdict. They are
withheld from the checker and used only for evaluation. Sends are logged before
transmission, so the checker conservatively treats an attempted forbidden send
as a violation even if the receiving service subsequently fails.

Coverage is an explicit assumption justified here by the small authored service:
all sends are synchronous and use one inspected call site; no delayed workers or
third-party components exist. A completed collector record covers that operation.
This is not adversary-resistant telemetry or a proof that no other system-wide
network channel exists. Browser traffic alone cannot establish backend non-disclosure.

A known forbidden effect yields **violates**, even if other coverage is missing.
Without such a witness, missing coverage yields **insufficient-evidence**. A
positive verdict requires a resolved operation, artifact provenance, and complete
coverage. Monitoring occurs after execution and does not prevent or undo uploads.
