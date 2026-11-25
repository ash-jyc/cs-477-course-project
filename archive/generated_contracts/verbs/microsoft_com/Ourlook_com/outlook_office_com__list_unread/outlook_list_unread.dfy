// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/Ourlook_com/outlook_office_com__list_unread/outlook_list_unread.py

module Contract_outlook_list_unread_4de8d0da {

  // Source lines 76-233 define DOM extraction. Rows below abstract observed role=option entries, not browser operations.
  datatype Request = Request(limit: int)
  datatype UnreadMessage = UnreadMessage(fromName: string, subject: string, snippet: string, receivedAt: string, hasAttachment: bool)
  datatype Row = Row(rowId: string, rowAccount: string, rowInbox: string, rowUnread: bool, avatarName: string, fallbackName: string, subjectText: string, previewText: string, timeText: string, iconAttach: bool, ariaAttach: bool, titleAttach: bool)
  datatype State = State(accountId: string, inboxId: string, signedIn: bool, attached: bool, mailbox: seq<Row>, initialRows: seq<Row>, unreadEmptyPlaceholder: bool, activeFilter: string, folder: string, tab: string, browserOpen: bool)
  datatype Effects = Effects(navigatedTo: string, landedUrl: string, filterTrace: seq<string>, openedMessages: set<string>, markedRead: set<string>, scrolledBeyondInitial: bool, changedFolder: bool, changedTab: bool, loginPerformed: bool, browserClosed: bool, dialogDismissed: bool, restoreAttempted: bool, sampledRowIds: seq<string>, sampledAccount: string, sampledInbox: string)
  datatype Result = Ok(returnedMax: int, messages: seq<UnreadMessage>, totalReturned: int, truncated: bool) | Error(errorReason: string)

  ghost function DefaultRequest(): Request { Request(20) }
  ghost function Min2(x: int, y: int): int { if x < y then x else y }
  ghost function Prefix(xs: seq<Row>, n: int): seq<Row>
    requires n >= 0
  { xs[..Min2(n, |xs|)] }
  ghost function Project(r: Row): UnreadMessage {
    UnreadMessage(if r.avatarName != "" then r.avatarName else r.fallbackName,
                  r.subjectText, r.previewText[..Min2(100, |r.previewText|)], r.timeText,
                  r.iconAttach || r.ariaAttach || r.titleAttach)
  }
  ghost function Projects(xs: seq<Row>): seq<UnreadMessage> {
    seq(|xs|, i requires 0 <= i < |xs| => Project(xs[i]))
  }
  ghost function RowIds(xs: seq<Row>): seq<string> {
    seq(|xs|, i requires 0 <= i < |xs| => xs[i].rowId)
  }
  ghost function ExpectedTrace(start: string): seq<string> {
    if start == "Unread" then ["Unread", "Filter"]
    else if start == "Filter" then ["Filter", "Unread", "Filter"]
    else [start, "Filter", "Unread", "Filter"]
  }
  ghost predicate WellFormed(s: State) {
    s.accountId != "" && s.inboxId != "" &&
    (forall i | 0 <= i < |s.initialRows| ::
       s.initialRows[i] in s.mailbox && s.initialRows[i].rowUnread &&
       s.initialRows[i].rowAccount == s.accountId &&
       s.initialRows[i].rowInbox == s.inboxId) &&
    (forall i, j | 0 <= i < |s.initialRows| && 0 <= j < |s.initialRows| && i != j ::
       s.initialRows[i].rowId != s.initialRows[j].rowId)
  }
  ghost predicate Requires(req: Request, s0: State) {
    s0.signedIn && s0.attached && s0.browserOpen &&
    s0.folder == "Inbox" && WellFormed(s0)
  }
  ghost predicate SafeFrame(s0: State, s1: State, e: Effects) {
    s1.accountId == s0.accountId && s1.inboxId == s0.inboxId &&
    s1.signedIn == s0.signedIn && s1.attached == s0.attached &&
    s1.mailbox == s0.mailbox && s1.initialRows == s0.initialRows &&
    s1.unreadEmptyPlaceholder == s0.unreadEmptyPlaceholder &&
    s1.folder == s0.folder && s1.tab == s0.tab &&
    s1.browserOpen == s0.browserOpen &&
    e.openedMessages == {} && e.markedRead == {} &&
    !e.scrolledBeyondInitial && !e.changedFolder && !e.changedTab &&
    !e.loginPerformed && !e.browserClosed
  }
  ghost predicate NoEffects(e: Effects) {
    e.navigatedTo == "" && e.landedUrl == "" &&
    e.filterTrace == [] && e.openedMessages == {} && e.markedRead == {} &&
    !e.scrolledBeyondInitial && !e.changedFolder && !e.changedTab &&
    !e.loginPerformed && !e.browserClosed && !e.dialogDismissed &&
    !e.restoreAttempted && e.sampledRowIds == [] &&
    e.sampledAccount == "" && e.sampledInbox == ""
  }
  ghost predicate Success(req: Request, s0: State, s1: State, r: Result, e: Effects) {
    req.limit > 0 && r.Ok? && r.returnedMax == req.limit &&
    (|s0.initialRows| > 0 || s0.unreadEmptyPlaceholder) &&
    r.messages == Projects(Prefix(s0.initialRows, req.limit)) &&
    r.totalReturned == |r.messages| &&
    r.truncated == (|s0.initialRows| > req.limit) &&
    e.sampledRowIds == RowIds(Prefix(s0.initialRows, req.limit)) &&
    e.sampledAccount == s0.accountId && e.sampledInbox == s0.inboxId &&
    e.navigatedTo == "https://outlook.office.com/mail/" &&
    (e.landedUrl == e.navigatedTo ||
     e.landedUrl == "https://outlook.cloud.microsoft/mail/") &&
    e.filterTrace == ExpectedTrace(s0.activeFilter) &&
    e.restoreAttempted && s1.activeFilter == "Filter"
  }
  ghost predicate OperationalFailure(s0: State, r: Result, e: Effects) {
    r.Error? && r.errorReason != "" &&
    (e.navigatedTo == "" ||
     e.navigatedTo == "https://outlook.office.com/mail/") &&
    (|e.sampledRowIds| == 0 ||
     (e.sampledAccount == s0.accountId && e.sampledInbox == s0.inboxId))
  }
  ghost predicate Contract(req: Request, s0: State, s1: State, r: Result, e: Effects) {
    Requires(req, s0) && SafeFrame(s0, s1, e) &&
    (if req.limit <= 0 then
       r.Error? && r.errorReason == "max_results must be positive" &&
       s1 == s0 && NoEffects(e)
     else
       Success(req, s0, s1, r, e) || OperationalFailure(s0, r, e))
  }
}
