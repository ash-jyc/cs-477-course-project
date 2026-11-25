// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/list_inbox/list_gmail_inbox.py

module Contract_list_gmail_inbox_03fb4ef2 {

  // Source lines 71-90 and 184-262 identify Gmail rows and navigation.
  // Rows are abstract observations of rendered markup, not a browser implementation.
  datatype OptionalText = NoText | Text(value: string)
  datatype RowKind = Message | Category | Advertisement | Navigation | Structural
  datatype AuthEvidence = SignedIn | Redirected | AccountControlMissing
  datatype InboxRow = InboxRow(kind: RowKind, pageIndex: nat, laidOut: bool, hasThreadId: bool, legacyId: string, sender: string, subject: string, snippet: OptionalText, timestamp: string, unreadClass: bool, starredControl: bool, attachmentIcon: bool)
  datatype InboxSnapshot = InboxSnapshot(rows: seq<InboxRow>, selected: seq<nat>, pageCount: nat, olderEnabled: seq<bool>)
  datatype State = State(profileId: string, accountId: string, auth: AuthEvidence, mailboxes: map<string, InboxSnapshot>, pageIndex: nat)
  datatype UiStep = VisitInbox(visitProfile: string) | UseOlder(olderProfile: string, fromPage: nat) | OpenMessage(openProfile: string, openedThread: string) | AlterMailbox(alterProfile: string, alteredThread: string)
  datatype Request = Request(maxResults: int)
  datatype GmailMessage = GmailMessage(sender: string, subject: string, snippet: OptionalText, timestamp: string, unread: bool, starred: bool, hasAttachment: bool, conversationUrl: string)
  datatype Result = Result(messages: seq<GmailMessage>, totalReturned: int, truncated: bool)
  datatype Outcome = Completed(value: Result) | InvalidMaximum | AuthenticationRequired | ReadFailure

  ghost predicate Eligible(r: InboxRow) { r.kind.Message? && r.laidOut && r.hasThreadId }
  ghost predicate FirstThread(m: InboxSnapshot, i: int) {
    0 <= i < |m.rows| && Eligible(m.rows[i]) &&
    (forall q | 0 <= q < i :: !Eligible(m.rows[q]) || m.rows[q].legacyId != m.rows[i].legacyId)
  }
  ghost predicate WellFormed(m: InboxSnapshot) {
    m.pageCount > 0 && |m.olderEnabled| == m.pageCount &&
    (forall p | 0 <= p < m.pageCount :: m.olderEnabled[p] == (p + 1 < m.pageCount)) &&
    (forall i | 0 <= i < |m.rows| ::
       m.rows[i].pageIndex < m.pageCount &&
       (i == 0 || m.rows[i-1].pageIndex <= m.rows[i].pageIndex)) &&
    (forall i | 0 <= i < |m.selected| ::
       m.selected[i] < |m.rows| && FirstThread(m, m.selected[i]) &&
       (i == 0 || m.selected[i-1] < m.selected[i])) &&
    (forall j | 0 <= j < |m.rows| :: FirstThread(m, j) ==> j in m.selected)
  }
  ghost predicate Requires(req: Request, before: State) {
    before.profileId != "" &&
    (before.auth.SignedIn? ==>
       before.accountId != "" && before.accountId in before.mailboxes &&
       WellFormed(before.mailboxes[before.accountId]))
  }
  ghost function Count(req: Request, m: InboxSnapshot): nat {
    if req.maxResults <= 0 then 0
    else if req.maxResults < |m.selected| then req.maxResults else |m.selected|
  }
  ghost function StopPage(req: Request, m: InboxSnapshot): nat
    requires req.maxResults >= 1 && WellFormed(m)
  {
    if Count(req, m) == 0 || Count(req, m) < req.maxResults then m.pageCount - 1
    else m.rows[m.selected[Count(req, m) - 1]].pageIndex
  }
  ghost predicate Represents(g: GmailMessage, r: InboxRow) {
    g.sender == r.sender && g.subject == r.subject && g.snippet == r.snippet &&
    g.timestamp == r.timestamp && g.unread == r.unreadClass &&
    g.starred == r.starredControl && g.hasAttachment == r.attachmentIcon &&
    g.conversationUrl == "https://mail.google.com/mail/u/0/#inbox/" + r.legacyId
  }
  ghost predicate Frame(before: State, after: State, steps: seq<UiStep>) {
    after.profileId == before.profileId && after.accountId == before.accountId &&
    after.auth == before.auth && after.mailboxes == before.mailboxes &&
    (|steps| == 0 ==> after.pageIndex == before.pageIndex) &&
    (|steps| > 0 ==>
       steps[0] == VisitInbox(before.profileId) &&
       (forall i | 1 <= i < |steps| :: steps[i] == UseOlder(before.profileId, i-1)) &&
       after.pageIndex == |steps| - 1)
  }
  ghost predicate Successful(req: Request, m: InboxSnapshot, after: State, result: Result, steps: seq<UiStep>) {
    req.maxResults >= 1 && WellFormed(m) &&
    |result.messages| == Count(req, m) && result.totalReturned == |result.messages| &&
    (forall i | 0 <= i < |result.messages| ::
       Represents(result.messages[i], m.rows[m.selected[i]])) &&
    |steps| == StopPage(req, m) + 1 && after.pageIndex == StopPage(req, m) &&
    result.truncated ==
    (Count(req, m) == req.maxResults && m.olderEnabled[StopPage(req, m)])
  }
  // ReadFailure represents operational failures such as navigation or wait timeouts.
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, steps: seq<UiStep>) {
    Requires(req, before) && Frame(before, after, steps) &&
    (outcome.InvalidMaximum? <==> req.maxResults < 1) &&
    (outcome.InvalidMaximum? ==> |steps| == 0) &&
    (outcome.AuthenticationRequired? ==>
       req.maxResults >= 1 && !before.auth.SignedIn? &&
       steps == [VisitInbox(before.profileId)]) &&
    (outcome.ReadFailure? ==> req.maxResults >= 1) &&
    (outcome.Completed? ==>
       req.maxResults >= 1 && before.auth.SignedIn? &&
       Successful(req, before.mailboxes[before.accountId], after, outcome.value, steps)) &&
    (req.maxResults >= 1 && !before.auth.SignedIn? && !outcome.ReadFailure? ==>
       outcome.AuthenticationRequired?)
  }
}
