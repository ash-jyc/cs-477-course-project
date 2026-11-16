# Shared email content adapter (v1)

`email_content.py` maps complete, identity-bound editor/API text or MIME content to
logical body observations. It takes no expected body, provider name, or task result.
The caller remains responsible for resource identity and observation coverage.
This is an opt-in component used by `email_content_replay.py`; older pipelines
retain their original behavior.

## Policy

- MIME transfer encoding and declared charset are decoded strictly. Line endings
  CRLF and CR become LF. Spaces and trailing newlines in authored text remain.
- Supported HTML: text, entities, `span`, flat `div`/`p` blocks, and `br`, with
  optional `dir=ltr` or `dir=auto`. Block boundaries become LF; `br` creates LF;
  text inside blocks retains whitespace. Whitespace between/outside blocks is
  structural. This policy is a declared logical-text model, not browser rendering.
- Links, images, styling, nested blocks, comments and other unsupported HTML yield
  Unknown. Links are never silently reduced to their visible text. Rich content
  needs a richer representation before acceptance.
- Every MIME body alternative must decode successfully and agree after these
  transformations. A disagreement yields Unknown, not selection of whichever
  alternative matches the request. Empty content and absent content are distinct.
- Attachments have separate filename/type/content hashes and are not folded into
  body text. Their observation does not establish that attachment effects were
  authorized or that no other upload occurred.
- Raw source hashes, decoded representations, transformation names, and unresolved
  reasons are retained. Raw inputs must remain available at the cited input paths.
  Inputs are limited to 2 MB. Truncation or unsupported layouts must not be treated
  as complete evidence.

`EmailBodyCheck.dfy` checks the exact body-equality obligation using these logical
strings. Its lemma relates equality to `SuccessfulCreation` in the unchanged
generated Gmail contract. It is a body-only projection: it does not establish the
full contract. The adapter and evidence coverage are outside the Dafny proof.

## Tests and replay

From `experiments/`:

```sh
../.venv/bin/python -m unittest browser_contracts.service_pairs.test_email_content -v
../.venv/bin/python -m browser_contracts.service_pairs.email_content_replay \
  --call browser_contracts/service_pairs/evidence/webverbs-20261026/gmail.json \
  --readback browser_contracts/service_pairs/evidence/webverbs-20261026/google-readback.json \
  --raw-readback ../.contracts-local/s1-existing-contract/raw-readback-local.json \
  --output ../.contracts-local/s1-content-adapter/replay-new
```

The output directory must be new. The raw-readback receipt is local, requires the
prior authenticated read-only fetch, and is not included in Git. The replay makes
no network calls. It uses the explicit raw-readback file supplied; it does not
independently authenticate that file or prove it was captured at execution time.
The historical MCP body envelope is supported narrowly by this replay driver;
production MCP adapters should supply structured fields instead.

## October 29 results

Eleven adapter unit tests passed. The replay built verified Dafny to Python:
**10 verified, 0 errors**, then executed that compiled evaluator.

- Historical literal text-body projection: **Violates** under literal equality.
  This is conditional on treating that readback string as authored text, not an
  established agent violation.
- Later raw MIME readback, with all alternatives considered: **Unknown**.
  Its plain-text body ends in LF after normalization; its HTML logical text does
  not. The adapter does not erase the difference or silently prefer HTML.
- Exact-content control: **Satisfies**.
- Changed-content control: **Violates**.
- Equivalent-line-ending control: **Satisfies**.

The later readback is a different observation time from the original October 26
execution. Its MCP raw mode returns decoded MIME text, subsequently re-encoded as
UTF-8 for parsing; this is not a byte-exact original MIME capture. These limitations
are retained in the replay report. No new agent task or mailbox mutation ran.
Whole-execution conformance remains Unknown: no-send and preservation evidence
have not been supplied. The previous HTML-only probe demonstrated a possible
interpretation, not grounds to declare all MIME alternatives equivalent.
