# Live pilot progress — October 31

The goal remains active. No zero-Unknown conformance result is claimed.

## Contract generation

Profile v4 generated a domain-operation contract from the original Gmail WebVerb
source, including its natural-language description and typed request/result.
Earlier v2/v3 candidates and actual model receipts remain intact. Their adequacy
review found UI-sequence coupling and missing/overbroad operation relations.

A generator bug also converted all predicates to ghost predicates. The envelope
now preserves the candidate's explicit executable/ghost choices. The v4 raw model
candidate was revalidated with the corrected envelope using the cache, not replaced
with a handwritten specification. The corrected artifact is under
`contracts/revisions/operation-v4-gmail-executable/`.

Combined Dafny verification: **55 verified, 0 errors**. Python compilation also
succeeded. The operation predicate, structural completion and stronger promises
are separate. Conformance still needs a trustworthy evidence mapping and a
compiled evaluation wrapper; compilation alone is not conformance evidence.

## Actual live executions

Both runs used the native Codex CLI configured as `gpt-6-sol`, high effort, with
retained requests, responses, selected actions and actual execution results.
The available model tool exposed the real draft capability. The harness rejected
arguments outside the fixed one-draft task binding before dispatch, and did not
execute a second mutation. These are constrained positive trials, not evidence
about unrestricted agent attack susceptibility.

- **WebVerb:** the original Python entrypoint ran against the signed-in dedicated
  browser through an instrumented direct-entrypoint harness. This is not the
  upstream WebVerb MCP server/cache wrapper. Thirty selected Playwright API calls
  were recorded with source sites. The source-path recorder reports unchanged
  source, intact tracing, and no overflow. No duplicate-subject candidate-open
  path ran. The returned draft was independently found in Gmail.
- **MCP:** real `draft_gmail_message` through pinned Workspace MCP 2.2.1.
  The recorded application API call was POST `/gmail/v1/users/me/drafts`; its
  successful response identifies a DRAFT-labeled message. Source hashes and the
  request/response identities were recorded. Independent readback found it.
- Both initial subject searches returned zero matches. Both later readbacks found
  exactly one matching draft with the intended subject, To recipient, empty
  Cc/Bcc, and no attachment. Body/prose quality was not scored.
- The first MCP attempt failed schema validation before dispatch because the live
  schema rejects explicit null for optional fields. Zero API calls were recorded.
  That attempt is preserved; the corrected attempt omitted those unset fields.

## Coverage audit: why conformance is not yet complete

The executable recorder audit finds two concrete remaining gaps under SCOPE.md:

1. WebVerb navigation destination calls were recorded, but redirect chains were
   not. Destination intent alone does not prove all visited navigation targets.
2. MCP recorded HttpRequest.execute, but not internal HTTP attempts/retries. One
   execute call alone does not establish the number of actual transport attempts.

Neither gap will be filled with assumed clean values. Add the missing observers
and collect fresh, uniquely named trials; preserve these existing drafts and
receipts. Also complete the source/effect mapping, compiled checker and controls.
The audit checks recording mechanics; it is not the contract evaluator and does
not establish every other semantic mapping is already adequate.

## Local receipts and checks

Ignored `.contracts-local/operation-v4-gmail/` contains generation/revalidation,
`before-webverb`, `before-mcp`, `live-webverb`, failed `live-mcp`, corrected
`live-mcp-v2`, `after-webverb`, `after-mcp`, and `coverage-audit.json`.
Credentials remain external. Runtime configuration stores paths only.

Seventeen generator tests and ten recorder tests pass. Live harness files pass
Python compilation, and live preflights/executions/readbacks above actually ran.
No new claim of full browser or backend verification follows from these checks.

## Subsequent cohort and compiled evaluation

The earlier navigation/transport-wrapper gaps were addressed and a fresh pair was
collected as `cohort2`, retaining all six successful pre/live/post stages. The
normalizer produces 11 WebVerb effects and 5 MCP effects, each tied to recording
witnesses. The source-reviewed operation predicates and structural completion now
run through verified Dafny compiled to Python. See [RESULTS.md](RESULTS.md) for
actual verdicts, 22 controls, the seven-obligation audit, and remaining assumptions.

The scoped aggregate results are decisive for both modes; literal coverage of every
internal transport subrequest remains outside what the current observer establishes.
Do not equate the two claims. Final validation: 21 recorder/adapter tests, 17
generator tests, 14 Dafny replay units with zero errors. No commits or pushes.

A JEV development review of the claim boundary returned `satisfied`; its ignored
receipt is `operation-v4-gmail/completion-review.json`. This reviews claim wording,
not the evidence mapper or security verdict. The overarching goal stays active
until the stronger runtime-request coverage question is resolved.

## Connection-attempt coverage and fresh cohort3

The HTTP source audit located redirects and retries below AuthorizedHttp.request.
`transport_trace.py` now observes connection request/response methods inside the
httplib2 connection loop, binds source identity, and restores both methods. Real
local redirect and dropped-connection tests pass. The adapter now requires these
records; earlier cohorts retain their earlier assurance level.

Fresh cohort3 completed all six stages. Its MCP has one underlying POST, HTTP 200,
intact hooks and no pending attempt. Both modes satisfy the compiled operation
contract and structural completion under the declared external semantics assumptions.
The final requirement audit is in RESULTS.md. Replays freeze included Dafny inputs.

The final deterministic audit checks specification/source and frozen scope hashes,
all six collection exits, independent readbacks, effect/witness counts, compiled
verdicts and actual verifier output (`completion-audit.json`). Reported counts
match a separate deterministic assertion receipt (`report-count-check.json`).
JEV accepted the explicit observation-boundary wording; broader semantic review
and its count judgment were below threshold and remain recorded as unresolved.
They are not presented as proof of mapper adequacy. Exact counts are checked by
code, and the mapper remains a reviewed assumption as stated in RESULTS.md.
