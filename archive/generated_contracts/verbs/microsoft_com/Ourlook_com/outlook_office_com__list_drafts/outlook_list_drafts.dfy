// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/Ourlook_com/outlook_office_com__list_drafts/outlook_list_drafts.py

module Contract_outlook_list_drafts_a71bb353 {

  // The state models mailbox contents and the active view. RenderedOption is a projection
  // of a browser row; DOM matching, timing, and CDP attachment remain outside this model.
  datatype Request = Request(maxResults: int)
  datatype AttachmentSignal = AttachIcon | AttachmentAria | AttachmentTitle
  datatype ListingFields = ListingFields(recipientText: string, subjectText: string, previewText: string, timestampText: string, attachmentSignals: set<AttachmentSignal>)
  datatype DraftRecord = DraftRecord(fields: ListingFields, editOrder: int)
  datatype RenderedOption = RenderedOption(draftId: string, fields: ListingFields, editOrder: int)
  datatype View = InboxView | DraftsView | OtherView
  datatype State = State(account: string, signedIn: bool, mailboxes: map<string, map<string, DraftRecord>>, view: View)
  datatype Action = NavigateMail | AttemptDrafts | ScrollDrafts | ReadRows | AttemptInbox | InboxRestored | OpenDraft | EditDraft | SendDraft | DeleteDraft | FlagDraft | MoveDraft
  datatype Effects = Effects(actions: seq<Action>, observed: seq<RenderedOption>)
  datatype Draft = Draft(toSummary: string, subject: string, snippet: string, lastEditedAt: string, hasAttachment: bool)
  datatype Result = Result(maxResults: int, drafts: seq<Draft>, totalReturned: int, truncated: bool)
  datatype Outcome = Success(payload: Result) | InvalidLimit | OperationalError

  ghost predicate Requires(req: Request, before: State) {
    before.signedIn && before.account in before.mailboxes
  }
  ghost function Recipient(f: ListingFields): string {
    if f.recipientText == "" then "(No recipients)" else f.recipientText
  }
  ghost function Subject(f: ListingFields): string {
    if f.subjectText == "" then "(No subject)" else f.subjectText
  }
  ghost function Snippet(f: ListingFields): string {
    if |f.previewText| <= 80 then f.previewText else f.previewText[..80]
  }
  ghost function Output(row: RenderedOption): Draft {
    Draft(Recipient(row.fields), Subject(row.fields), Snippet(row.fields), row.fields.timestampText, row.fields.attachmentSignals != {})
  }
  ghost function Count(n: int, rows: seq<RenderedOption>): int {
    if n <= 0 then 0 else if |rows| < n then |rows| else n
  }
  ghost predicate ValidRows(s: State, rows: seq<RenderedOption>) {
    forall i | 0 <= i && i < |rows| ::
      s.account in s.mailboxes &&
      rows[i].draftId in s.mailboxes[s.account] &&
      rows[i].fields == s.mailboxes[s.account][rows[i].draftId].fields &&
      rows[i].editOrder == s.mailboxes[s.account][rows[i].draftId].editOrder
  }
  ghost predicate OrderedRows(rows: seq<RenderedOption>) {
    forall i, j | 0 <= i && i < j && j < |rows| ::
      rows[i].editOrder >= rows[j].editOrder
  }
  ghost predicate ReadOnly(actions: seq<Action>) {
    forall i | 0 <= i && i < |actions| ::
      actions[i].NavigateMail? || actions[i].AttemptDrafts? ||
      actions[i].ScrollDrafts? || actions[i].ReadRows? ||
      actions[i].AttemptInbox? || actions[i].InboxRestored?
  }
  ghost predicate SuccessPath(actions: seq<Action>) {
    exists i, j, k, l |
      0 <= i && i < j && j < k && k < l && l < |actions| ::
      actions[i].NavigateMail? && actions[j].AttemptDrafts? &&
      actions[k].ReadRows? && actions[l].AttemptInbox?
  }
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, effects: Effects) {
    Requires(req, before) &&
    after.account == before.account &&
    after.signedIn == before.signedIn &&
    after.mailboxes == before.mailboxes &&
    ReadOnly(effects.actions) &&
    (InboxRestored in effects.actions ==> after.view == InboxView) &&
    (if req.maxResults <= 0 then
       outcome.InvalidLimit? && after == before &&
       |effects.actions| == 0 && |effects.observed| == 0
     else if outcome.Success? then
       SuccessPath(effects.actions) &&
       ValidRows(before, effects.observed) &&
       OrderedRows(effects.observed) &&
       outcome.payload.maxResults == req.maxResults &&
       outcome.payload.drafts == seq(Count(req.maxResults, effects.observed), i requires 0 <= i && i < Count(req.maxResults, effects.observed) => Output(effects.observed[i])) &&
       outcome.payload.totalReturned == |outcome.payload.drafts| &&
       outcome.payload.truncated == (|effects.observed| > req.maxResults)
     else
       outcome.OperationalError? &&
       (AttemptDrafts in effects.actions ==> AttemptInbox in effects.actions))
  }
}
