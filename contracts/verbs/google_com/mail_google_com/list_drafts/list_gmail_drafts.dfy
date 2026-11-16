// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/list_drafts/list_gmail_drafts.py

module Contract_list_gmail_drafts_e3d0081e {

  // The view is a stable logical snapshot of visible draft rows across accessible Older pages.
  // UI extraction and loading are outside this abstraction; mailbox content is framed exactly.
  datatype TextCell = Missing | Present(value: string)
  datatype ListRequest = ListRequest(maxResults: int)
  datatype DraftRecord = Stored(content: string, starred: bool, labels: set<string>, folder: string)
  datatype ViewRow = Row(legacyId: string, recipientsText: TextCell, subject: TextCell, snippet: TextCell, timestamp: TextCell)
  datatype DraftItem = DraftItem(recipientsText: TextCell, subject: TextCell, snippet: TextCell, timestamp: TextCell, draftUrl: string)
  datatype ListResult = Listed(listedDrafts: seq<DraftItem>, totalReturned: int, truncated: bool) | InvalidMaxResults | AuthenticationRequired
  datatype Effect = NavigateDrafts(navAccount: string, navUrl: string) | ReadRows(readAccount: string) | ClickOlder(olderAccount: string, olderPage: int) | OpenDraft(targetId: string) | EditDraft(editId: string) | SendDraft(sendId: string) | DiscardDraft(discardId: string) | StarDraft(starId: string) | MoveDraft(moveId: string) | LabelDraft(labelId: string)
  datatype ListState = ListState(profileAccount: string, browserAttached: bool, redirectedToSignin: bool, accountControlVisible: bool, mailboxes: map<string, map<string, DraftRecord>>, visibleRows: seq<ViewRow>, pageEnds: seq<int>, olderEnabledAtStop: bool)
  ghost function DefaultRequest(): ListRequest { ListRequest(50) }
  ghost predicate Authenticated(s: ListState) { !s.redirectedToSignin && s.accountControlVisible }
  ghost predicate ViewWellFormed(s: ListState) {
    s.profileAccount in s.mailboxes && |s.pageEnds| > 0 &&
    s.pageEnds[|s.pageEnds| - 1] == |s.visibleRows| &&
    (forall p | 0 <= p < |s.pageEnds| ::
       0 <= s.pageEnds[p] <= |s.visibleRows| &&
       (p == 0 || s.pageEnds[p - 1] <= s.pageEnds[p])) &&
    (forall i | 0 <= i < |s.visibleRows| ::
       s.visibleRows[i].legacyId != "" &&
       s.visibleRows[i].legacyId in s.mailboxes[s.profileAccount] &&
       (forall j | 0 <= j < i :: s.visibleRows[j].legacyId != s.visibleRows[i].legacyId))
  }
  ghost predicate Requires(req: ListRequest, before: ListState) {
    before.browserAttached && (Authenticated(before) ==> ViewWellFormed(before))
  }
  ghost function TakeRows(rows: seq<ViewRow>, limit: int): seq<ViewRow> {
    if limit <= 0 then [] else if limit < |rows| then rows[..limit] else rows
  }
  ghost function AsDraft(row: ViewRow): DraftItem {
    DraftItem(row.recipientsText, row.subject, row.snippet, row.timestamp,
              "https://mail.google.com/mail/u/0/#drafts/" + row.legacyId)
  }
  ghost function ExpectedDrafts(before: ListState, req: ListRequest): seq<DraftItem>
    requires req.maxResults >= 1
  {
    seq(|TakeRows(before.visibleRows, req.maxResults)|,
    i requires 0 <= i < |TakeRows(before.visibleRows, req.maxResults)| =>
      AsDraft(TakeRows(before.visibleRows, req.maxResults)[i]))
  }
  ghost predicate MailboxFrame(before: ListState, after: ListState) {
    after.mailboxes == before.mailboxes && after.profileAccount == before.profileAccount
  }
  ghost predicate OnlyReadEffects(before: ListState, effects: seq<Effect>) {
    forall i | 0 <= i < |effects| ::
      (effects[i].NavigateDrafts? && effects[i].navAccount == before.profileAccount &&
       effects[i].navUrl == "https://mail.google.com/mail/u/0/#drafts") ||
      (effects[i].ReadRows? && effects[i].readAccount == before.profileAccount) ||
      (effects[i].ClickOlder? && effects[i].olderAccount == before.profileAccount)
  }
  ghost predicate OlderOnlyWhenNeeded(req: ListRequest, before: ListState, effects: seq<Effect>) {
    forall i | 0 <= i < |effects| ::
      effects[i].ClickOlder? ==>
        (0 <= effects[i].olderPage < |before.pageEnds| - 1 &&
         before.pageEnds[effects[i].olderPage] < req.maxResults)
  }
  ghost predicate OpenedDraftsView(effects: seq<Effect>) {
    exists i | 0 <= i < |effects| :: effects[i].NavigateDrafts?
  }
  ghost predicate ReadDraftRows(effects: seq<Effect>) {
    exists i | 0 <= i < |effects| :: effects[i].ReadRows?
  }
  ghost predicate Contract(req: ListRequest, before: ListState, after: ListState, result: ListResult, effects: seq<Effect>) {
    Requires(req, before) && MailboxFrame(before, after) &&
    OnlyReadEffects(before, effects) && OlderOnlyWhenNeeded(req, before, effects) &&
    (if req.maxResults < 1 then
       result.InvalidMaxResults? && |effects| == 0
     else if !Authenticated(before) then
       result.AuthenticationRequired? && OpenedDraftsView(effects)
     else
       result.Listed? && OpenedDraftsView(effects) && ReadDraftRows(effects) &&
       result.listedDrafts == ExpectedDrafts(before, req) &&
       result.totalReturned == |result.listedDrafts| &&
       result.truncated ==
       (result.totalReturned == req.maxResults && before.olderEnabledAtStop))
  }
}
