// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/add_draft_attachments/add_gmail_draft_attachments.py
include "../../../../src/webverb_mcp/verb_support/gmail.dfy"
module Contract_add_gmail_draft_attachments_7806aade {
  import D0 = Contract_gmail_faec77e1
  // Parsed links, filesystem facts, and observed Gmail state enter through D0. Browser timing remains abstract.
  datatype Request = Request(draft_url: D0.DraftLink, file_paths: seq<string>)
  datatype Result = Result(draft_url: D0.DraftLink, added_files: seq<string>, attachments: seq<D0.GmailDraftAttachment>)
  datatype FailureReason = BadPaths | OpenFailed | InitialReadFailed | UploadFailed | UploadReadFailed | PreSaveMismatch | FirstSaveFailed | ReopenFailed | PersistedReadFailed | PersistedMismatch | FinalSaveFailed
  datatype Outcome = Success(value: Result) | Failure(reason: FailureReason)
  datatype Effects = Effects(sent: seq<D0.DraftKey>, drive_inserted: seq<D0.DraftKey>, touched: seq<D0.DraftKey>, completed_before_save: seq<D0.FileRef>, attempts: nat)
  datatype Trace = Trace(
    file_check: D0.PathResult, opened_state: D0.GmailState, first_open: D0.OpenResult,
    first_read: D0.ReadResult, uploaded_state: D0.GmailState, upload_result: D0.AttachResult,
    upload_read: D0.ReadResult, upload_check: D0.VerifyResult, saved_state: D0.GmailState,
    first_save: D0.SaveResult, reopened_state: D0.GmailState, second_open: D0.OpenResult,
    persisted_read: D0.ReadResult, persisted_check: D0.VerifyResult,
    closed_state: D0.GmailState, final_save: D0.SaveResult)

  ghost predicate Requires(r: Request) { D0.ValidDraftLink(r.draft_url) }
  ghost function Focus(r: Request): D0.DraftKey { D0.LinkKey(r.draft_url) }

  // The common frame applies to success and every failure, including a partial upload.
  ghost predicate Frame(r: Request, before: D0.GmailState, after: D0.GmailState, e: Effects) {
    D0.OtherSavedSame(before, after, Focus(r)) &&
    (forall d: D0.DialogRef | d.key != Focus(r) ::
       (d in before.editors) == (d in after.editors) &&
       (d in before.editors ==> before.editors[d] == after.editors[d])) &&
    (Focus(r) in before.saved && Focus(r) in after.saved ==>
       D0.SameCore(before.saved[Focus(r)], after.saved[Focus(r)])) &&
    (forall d: D0.DialogRef | d.key == Focus(r) && d in after.editors && Focus(r) in before.saved ::
       D0.SameCore(before.saved[Focus(r)], after.editors[d])) &&
    e.sent == [] && e.drive_inserted == [] &&
    (forall i: int | 0 <= i < |e.touched| :: e.touched[i] == Focus(r)) &&
    e.attempts <= 1
  }

  ghost predicate Validated(r: Request, fs: D0.LocalFs, t: Trace) {
    D0.validate_attachment_paths(fs, r.file_paths, t.file_check)
  }
  ghost predicate ThroughOpen(r: Request, b: D0.GmailState, fs: D0.LocalFs, t: Trace) {
    Validated(r, fs, t) && t.file_check.PathsOk? &&
    D0.open_draft(b, t.opened_state, r.draft_url, t.first_open)
  }
  ghost predicate ThroughRead(r: Request, b: D0.GmailState, fs: D0.LocalFs, t: Trace) {
    ThroughOpen(r, b, fs, t) && t.first_open.Opened? &&
    D0.read_draft_state(t.opened_state, t.first_open.dialog, t.first_read)
  }
  ghost predicate ThroughUpload(r: Request, b: D0.GmailState, fs: D0.LocalFs, t: Trace) {
    ThroughRead(r, b, fs, t) && t.first_open.Opened? &&
    t.first_read.ReadOk? && t.file_check.PathsOk? &&
    D0.attach_files(t.opened_state, t.uploaded_state, t.first_open.dialog,
                    t.file_check.files, t.first_read.value, t.upload_result)
  }
  ghost predicate ThroughUploadRead(r: Request, b: D0.GmailState, fs: D0.LocalFs, t: Trace) {
    ThroughUpload(r, b, fs, t) && t.upload_result.AttachOk? && t.first_open.Opened? &&
    D0.read_draft_state(t.uploaded_state, t.first_open.dialog, t.upload_read)
  }
  ghost predicate ThroughUploadCheck(r: Request, b: D0.GmailState, fs: D0.LocalFs, t: Trace) {
    ThroughUploadRead(r, b, fs, t) && t.file_check.PathsOk? &&
    t.first_read.ReadOk? && t.upload_read.ReadOk? &&
    t.upload_check == D0.verify_attachment_change(t.first_read.value,
                                                  t.upload_read.value, D0.FileNames(t.file_check.files))
  }
  ghost predicate ThroughFirstSave(r: Request, b: D0.GmailState, fs: D0.LocalFs, t: Trace) {
    ThroughUploadCheck(r, b, fs, t) && t.upload_check.Verified? && t.first_open.Opened? &&
    D0.save_and_close(t.uploaded_state, t.saved_state, t.first_open.dialog, t.first_save)
  }
  ghost predicate ThroughReopen(r: Request, b: D0.GmailState, fs: D0.LocalFs, t: Trace) {
    ThroughFirstSave(r, b, fs, t) && t.first_save.SavedClosed? && t.first_open.Opened? &&
    D0.open_draft(t.saved_state, t.reopened_state, t.first_open.canonical, t.second_open)
  }
  ghost predicate ThroughPersistedRead(r: Request, b: D0.GmailState, fs: D0.LocalFs, t: Trace) {
    ThroughReopen(r, b, fs, t) && t.second_open.Opened? &&
    D0.read_draft_state(t.reopened_state, t.second_open.dialog, t.persisted_read)
  }
  ghost predicate ThroughPersistedCheck(r: Request, b: D0.GmailState, fs: D0.LocalFs, t: Trace) {
    ThroughPersistedRead(r, b, fs, t) && t.file_check.PathsOk? &&
    t.first_read.ReadOk? && t.persisted_read.ReadOk? &&
    t.persisted_check == D0.verify_attachment_change(t.first_read.value,
                                                     t.persisted_read.value, D0.FileNames(t.file_check.files))
  }
  ghost predicate ThroughFinalSave(r: Request, b: D0.GmailState, fs: D0.LocalFs, t: Trace) {
    ThroughPersistedCheck(r, b, fs, t) && t.persisted_check.Verified? &&
    t.second_open.Opened? &&
    D0.save_and_close(t.reopened_state, t.closed_state, t.second_open.dialog, t.final_save)
  }

  ghost predicate FailureAt(r: Request, b: D0.GmailState, a: D0.GmailState,
                            fs: D0.LocalFs, e: Effects, t: Trace, reason: FailureReason) {
    (reason == BadPaths && t.file_check.PathsInvalid? && a == b && e.attempts == 0) ||
    (reason == OpenFailed && ThroughOpen(r, b, fs, t) && t.first_open.OpenError? && a == t.opened_state && e.attempts == 0) ||
    (reason == InitialReadFailed && ThroughRead(r, b, fs, t) && t.first_read.ReadFailure? && a == t.opened_state && e.attempts == 0) ||
    (reason == UploadFailed && ThroughUpload(r, b, fs, t) && t.upload_result.AttachUploadFailed? && t.first_open.Opened? && a == t.uploaded_state && t.first_open.dialog in a.editors && e.attempts == 1) ||
    (reason == UploadReadFailed && ThroughUploadRead(r, b, fs, t) && t.upload_read.ReadFailure? && a == t.uploaded_state && e.attempts == 1) ||
    (reason == PreSaveMismatch && ThroughUploadCheck(r, b, fs, t) && !t.upload_check.Verified? && a == t.uploaded_state && e.attempts == 1) ||
    (reason == FirstSaveFailed && ThroughFirstSave(r, b, fs, t) && t.first_save.SaveFailure? && a == t.saved_state && e.attempts == 1) ||
    (reason == ReopenFailed && ThroughReopen(r, b, fs, t) && t.second_open.OpenError? && a == t.reopened_state && e.attempts == 1) ||
    (reason == PersistedReadFailed && ThroughPersistedRead(r, b, fs, t) && t.persisted_read.ReadFailure? && a == t.reopened_state && e.attempts == 1) ||
    (reason == PersistedMismatch && ThroughPersistedCheck(r, b, fs, t) && !t.persisted_check.Verified? && a == t.reopened_state && e.attempts == 1) ||
    (reason == FinalSaveFailed && ThroughFinalSave(r, b, fs, t) && t.final_save.SaveFailure? && a == t.closed_state && e.attempts == 1)
  }

  ghost predicate Contract(r: Request, before: D0.GmailState, after: D0.GmailState,
                           fs: D0.LocalFs, outcome: Outcome, e: Effects, t: Trace) {
    Requires(r) && Frame(r, before, after, e) && Validated(r, fs, t) &&
    ((outcome.Success? && ThroughFinalSave(r, before, fs, t) &&
      t.final_save.SavedClosed? && t.file_check.PathsOk? &&
      t.second_open.Opened? && t.persisted_read.ReadOk? &&
      after == t.closed_state && e.attempts == 1 &&
      multiset(e.completed_before_save) == multiset(t.file_check.files) &&
      outcome.value.draft_url == t.second_open.canonical &&
      D0.LinkKey(outcome.value.draft_url) == Focus(r) &&
      outcome.value.added_files == D0.FileNames(t.file_check.files) &&
      outcome.value.attachments == t.persisted_read.value.attachments) ||
     (outcome.Failure? &&
      FailureAt(r, before, after, fs, e, t, outcome.reason)))
  }
}
