// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/read_draft/read_gmail_draft.py
include "../../../../src/webverb_mcp/verb_support/gmail.dfy"
module Contract_read_gmail_draft_f2f6f3e5 {
  import D0 = Contract_gmail_faec77e1
  // D0 supplies parsed links and observed draft snapshots. Failure results represent raised errors.
  datatype Request = Request(url: D0.DraftLink)
  datatype Result = DraftRead(draft_url: D0.DraftLink, to_list: seq<string>, cc_list: seq<string>, bcc_list: seq<string>, subject: string, body_text: string, attachments: seq<D0.GmailDraftAttachment>) | OpenFailed(reason: D0.GmailError) | InspectFailed | CloseFailed
  datatype ExternalEffect = ContentEdit(edited_key: D0.DraftKey) | SendDraft(sent_key: D0.DraftKey) | DiscardDraft(discarded_key: D0.DraftKey) | DownloadAttachment(download_key: D0.DraftKey, download_name: string) | FollowAttachmentLink(link_key: D0.DraftKey, link_name: string)

  // All links enter the contract, including invalid ones that must be rejected.
  ghost predicate Requires(req: Request, before: D0.GmailState) { true }
  // ExternalEffect records only actions expressly forbidden by the description.
  ghost predicate NoForbiddenEffects(effects: seq<ExternalEffect>) { effects == [] }
  ghost predicate PreservesSaved(before: D0.GmailState, after: D0.GmailState) {
    after.saved == before.saved && after.signed_in == before.signed_in
  }
  ghost predicate OtherKeyEditorsSame(before: D0.GmailState, after: D0.GmailState, focus: D0.DraftKey) {
    forall d: D0.DialogRef | d.key != focus ::
      (d in before.editors) == (d in after.editors) &&
      (d in before.editors ==> before.editors[d] == after.editors[d])
  }
  ghost predicate OtherKeyReadableSame(before: D0.GmailState, after: D0.GmailState, focus: D0.DraftKey) {
    forall d: D0.DialogRef | d.key != focus ::
      (d in before.readable) == (d in after.readable)
  }
  ghost predicate ResultMatches(result: Result, canonical: D0.DraftLink, snapshot: D0.DraftSnapshot) {
    result == DraftRead(canonical, snapshot.to, snapshot.cc, snapshot.bcc,
                        snapshot.subject, snapshot.body_text, snapshot.attachments)
  }

  // The server cache is outside this action. D0 alone defines helper behavior.
  ghost predicate Contract(req: Request, before: D0.GmailState, after: D0.GmailState, result: Result, effects: seq<ExternalEffect>) {
    Requires(req, before) && NoForbiddenEffects(effects) &&
    PreservesSaved(before, after) &&
    OtherKeyEditorsSame(before, after, D0.LinkKey(req.url)) &&
    OtherKeyReadableSame(before, after, D0.LinkKey(req.url)) &&
    (exists mid: D0.GmailState, openResult: D0.OpenResult ::
       D0.open_draft(before, mid, req.url, openResult) &&
       OtherKeyEditorsSame(before, mid, D0.LinkKey(req.url)) &&
       OtherKeyReadableSame(before, mid, D0.LinkKey(req.url)) &&
       ((openResult.OpenError? && result == OpenFailed(openResult.reason) && after == mid) ||
        (openResult.Opened? &&
         (exists inspected: D0.ReadResult ::
            D0.read_draft_state(mid, openResult.dialog, inspected) &&
            ((inspected.ReadFailure? && result == InspectFailed && after == mid) ||
             (inspected.ReadOk? &&
              (exists closed: D0.SaveResult ::
                 D0.save_and_close(mid, after, openResult.dialog, closed) &&
                 ((closed.SavedClosed? && ResultMatches(result, openResult.canonical, inspected.value)) ||
                  (closed.SaveFailure? && result == CloseFailed &&
                   (openResult.dialog in after.editors ==>
                      after.editors[openResult.dialog] == mid.editors[openResult.dialog])))))))))
    )
  }
}
