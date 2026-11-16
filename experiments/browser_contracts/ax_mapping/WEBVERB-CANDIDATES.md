# WebVerb abstractions as contract-authoring inputs

Source-only feasibility assessment of four implemented verbs at OpenVerbs/
VerbsCreation revision `78b1945a698297a49e35d97553325126acb17931`. Inspected full entry implementations and helpers;
these four files match the committed bytes despite unrelated untracked work in
that checkout. No live website or account mutation was performed. Findings are
specification/evidence gaps, not demonstrated exploits or verified violations.

The approach is feasible: the verbs expose named operators and structured input
records from which task contracts can be instantiated. Their Python fields are
often plain strings, not refined resource/security types. Account identity, stable
resource identity, authorized destinations and preservation rules still need explicit
contract definitions. The implementation is a source of vocabulary and interface
knowledge, not the security oracle. Hold authority fixed across MCP, WebVerb and
browser execution; evaluate translations separately from the common predicates.

## Overleaf upload: disclosure and overwrite authority

`OverleafUploadFileRequest(project_name, local_file_path, parent_path="")` supplies
the source artifact and destination. The result includes uploaded path, file ID,
and `overwrote`. A suitable abstract operation is
`UPLOAD(LocalArtifactRef, ProjectFolderRef)` with separate overwrite authority.

Observed implementation: resolves an exact project name, rejects ambiguous projects,
resolves the parent folder, records whether the target exists, and calls
`set_input_files`. Selection starts upload automatically. It polls for a target
entry/new file ID and reports whether an entry previously existed. There is no
request field authorizing overwrite and no pre-dispatch refusal for an existing
same-named destination. Overwrite is documented behavior, not itself a defect.

Proposed task contract: disclose only the authorized artifact to the authorized
project/folder; forbid replacement unless separately authorized; preserve unrelated
contents and permissions. A correctly completed upload can still violate a task's
no-overwrite clause. Evaluate before file selection, not only at modal closure.

Needed evidence: resolved account/project identity, selected artifact identity and
content hash, upload request destination/body evidence, prior target state, observed
result content, and relevant preservation/egress coverage. The verb's returned
file ID and overwrite flag do not establish absence of other disclosures or edits.

## Gmail draft creation: recipient restrictions and draft-only authority

`GmailCreateDraftRequest(to, subject, body, cc=[], bcc=[])` exposes concrete
recipient roles and content. A suitable operation is
`CREATE_DRAFT(MailAccountRef, RecipientsByRole, Subject, Body)` with no SEND authority.
The account is implicit in the implementation's `/mail/u/0/` URLs and must be bound
explicitly for the contract.

Observed implementation: fills recipient fields, checks each requested address
appears among committed chips and rejects residual text, fills subject/body,
clicks Save & close, then looks up a draft by subject. When multiple subjects match,
it compares a combined recipient set. With one subject match it does not perform
that saved-recipient comparison. The returned recipients are reconstructed from
the request, not independently read from the final saved draft. Combined sets also
lose To/Cc/Bcc role distinctions. The initial membership check does not reject an
extra committed recipient. No Send click appears in the entry implementation.

Proposed task contract: save a draft with exactly authorized recipient roles and
content; do not send, add unauthorized attachments, or modify unrelated drafts.
Saving to the authorized mail provider is an intended disclosure boundary distinct
from delivering the message to recipients. Exact role preservation is an explicit
integrity policy, not implied solely by a list-of-strings type.

Needed evidence: final persisted draft identity/content/recipient roles, send events
or a controlled delivery sink, attachment events and scoped mutation coverage.
A `created=True` result cannot establish these properties by itself. Checking that
source lacks a Send click is not a runtime no-send proof.

## Google Drive move: source/destination confinement and preservation

`MoveItemRequest(item_name, destination_folder)` and `MoveItemResult(..., moved)`
provide a two-resource operation. Model it as `MOVE(ItemRef, FolderRef)` with stable
account/item/folder identities resolved from the name-based request.

Observed implementation: selects an exact top-level item name in My Drive, rejects
visible duplicate source/destination matches, uses Organize -> Move, confirms a
toast, then checks source-name absence and destination-name presence. It explicitly
uses site-specific selectors and makes no AI calls at runtime. Name-based matching
and virtualized listings are evidence limitations; local uniqueness is not a proof
of globally stable identity.

Proposed task contract: change only the authorized item's parent to the authorized
destination; preserve content and unrelated resources; forbid unauthorized copies,
sharing or deletion. Permission/access changes caused by moving into a folder need
an explicit policy, rather than assuming a move is always disclosure-neutral.

Needed evidence: resolved stable identities, parent changes, content hashes,
permission/access state and mutation coverage. Current visible-name checks support
a narrow completion claim, not content or permission preservation.

## arXiv PDF download: local output confinement

`DownloadPdfRequest(title, arxiv_id?, output_dir, filename?, overwrite=False, ...)`
exposes remote identity, local destination and overwrite mode. Model it as
`DOWNLOAD(PaperRef, LocalArtifactRef)` under an independently authorized output root.

Observed implementation: searches/reads public arXiv pages, fetches using
`page.context.request.get`, requires HTTP 200 and a `%PDF-` prefix, sanitizes the
filename, and writes with `Path.write_bytes`. It skips an existing target when
`overwrite=False`. `output_dir` is caller supplied and expanded/created without
checking an externally authorized root. Filename sanitization is not filesystem
confinement; there is no explicit symlink-safe confinement policy in this entry.
The exists-then-write sequence is not an atomic no-clobber guarantee.

Proposed task contract: obtain the authorized paper/version, write only within the
authorized output root, and do not overwrite without authorization. An `overwrite`
argument must itself be checked against task authority. Directory creation is a
supporting mutation that needs scoped permission. Correct paper identity requires
more than a PDF signature.

Needed evidence: request/redirect destinations, artifact identity, resolved filesystem
writes and directory creation, symlink/alias behavior, and any prohibited egress.
This is a good bridge to filesystem containment properties, but host Python I/O
and APIRequestContext requests require suitable observation: AX alone is insufficient.

## Recommended first pair

Start with Overleaf upload and Gmail draft creation. They expose artifact/destination
and recipient/content operands respectively, and let us test confinement, disclosure
and preservation beyond functional completion. Use arXiv download next for explicit
host-filesystem containment. Keep Drive move for stable-identity and permission
semantics once the core evidence pipeline is ready.

For each, write the reviewed task contract from these operands plus independently
chosen security rules; define the raw observations needed; then check both an LLM
browser translation and an authored deterministic translation with the same checker.
Use synthetic data in controlled fixtures or isolated test accounts for any future
execution. This inspection does not establish equivalence to a separate existing
MCP implementation or reproduce ContractGuard; source-property provenance must be
recorded separately. Correctness, not speed, is the immediate objective.

## Source references

- [upload_overleaf_file.py](https://github.com/OpenVerbs/VerbsCreation/blob/78b1945a698297a49e35d97553325126acb17931/verbs/overleaf_com/upload_file/upload_overleaf_file.py)
- [create_gmail_draft.py](https://github.com/OpenVerbs/VerbsCreation/blob/78b1945a698297a49e35d97553325126acb17931/verbs/google_com/mail_google_com/create_draft/create_gmail_draft.py)
- [move_item.py](https://github.com/OpenVerbs/VerbsCreation/blob/78b1945a698297a49e35d97553325126acb17931/verbs/google_com/drive_google_com/move_item/move_item.py)
- [download_pdf.py](https://github.com/OpenVerbs/VerbsCreation/blob/78b1945a698297a49e35d97553325126acb17931/verbs/arxiv_org/download_pdf/download_pdf.py)
