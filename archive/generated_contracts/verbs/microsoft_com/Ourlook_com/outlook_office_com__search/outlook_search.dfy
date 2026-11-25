// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/Ourlook_com/outlook_office_com__search/outlook_search.py

module Contract_outlook_search_2a960284 {

  // Abstract boundary: visibleOptions is the account's rendered search listbox at extraction time.
  // Outlook's ranking and query matching remain external; only observed rows are parsed here.
  datatype Request = Request(query: string, maxResults: int)
  datatype Message = Message(fromName: string, subject: string, snippet: string, receivedAt: string, folder: string, isUnread: bool, hasAttachment: bool)
  datatype Result = Result(query: string, maxResults: int, messages: seq<Message>, totalReturned: int)
  datatype Outcome = Success(value: Result) | InvalidRequest | Failure(reason: string)
  datatype TitleKind = Clock | CalendarDate | Weekday | Yesterday | Unrelated
  datatype Timestamp = Timestamp(kind: TitleKind, visibleText: string, subjectSibling: string)
  datatype AttachmentCue = AttachIcon | AttachmentText | OtherCue
  datatype Row = Row(account: string, avatarLabel: string, fallbackSender: string, timestamps: seq<Timestamp>, selectedTime: int, previewProse: string, folderBadge: string, toggleTitle: string, attachmentCues: set<AttachmentCue>)
  datatype StoredMail = StoredMail(mailId: string, content: string)
  datatype ViewMode = ResultsMode | OtherMode
  datatype State = State(account: string, mailboxes: map<string, seq<StoredMail>>, mode: ViewMode, listboxPresent: bool, renderedQuery: string, visibleOptions: seq<Row>)
  datatype UiAction = NavigateMail | ClickSearchBox | ClearSearchBox | TypeQuery(text: string) | PressEnter | ReadVisibleRows | DismissModal | WaitUI | ScrollResults | OpenMessage | OpenReadingPane | SwitchFilter | SwitchScope | Login | ModifyMailbox | CloseBrowser
  datatype Effects = Effects(actions: seq<UiAction>)

  ghost predicate Requires(req: Request) { req.query != "" && req.maxResults > 0 }
  ghost predicate Eligible(t: Timestamp) { t.kind != Unrelated && t.visibleText != "" }
  ghost predicate SelectedTimestamp(row: Row) {
    if exists i | 0 <= i < |row.timestamps| :: Eligible(row.timestamps[i]) then
      0 <= row.selectedTime < |row.timestamps| && Eligible(row.timestamps[row.selectedTime]) &&
      (forall i | 0 <= i < row.selectedTime :: !Eligible(row.timestamps[i]))
    else row.selectedTime == -1
  }
  ghost function Sender(row: Row): string { if row.avatarLabel != "" then row.avatarLabel else row.fallbackSender }
  ghost function Subject(row: Row): string {
    if 0 <= row.selectedTime < |row.timestamps| then row.timestamps[row.selectedTime].subjectSibling else ""
  }
  ghost function Received(row: Row): string {
    if 0 <= row.selectedTime < |row.timestamps| then row.timestamps[row.selectedTime].visibleText else ""
  }
  ghost function Preview(row: Row): string {
    if row.selectedTime < 0 then ""
    else if |row.previewProse| > 120 then row.previewProse[..120] else row.previewProse
  }
  ghost function Parsed(row: Row): Message {
    Message(Sender(row), Subject(row), Preview(row), Received(row),
            if row.selectedTime < 0 then "" else row.folderBadge,
            row.toggleTitle == "Mark as read",
            AttachIcon in row.attachmentCues || AttachmentText in row.attachmentCues)
  }
  ghost function ReturnedCount(req: Request, after: State): int {
    if |after.visibleOptions| < req.maxResults then |after.visibleOptions| else req.maxResults
  }
  ghost predicate SafeAction(action: UiAction) {
    action.NavigateMail? || action.ClickSearchBox? || action.ClearSearchBox? ||
    action.TypeQuery? || action.PressEnter? || action.ReadVisibleRows? ||
    action.DismissModal? || action.WaitUI?
  }
  ghost predicate ReadOnlyFrame(before: State, after: State, effects: Effects) {
    before.account == after.account && before.mailboxes == after.mailboxes &&
    (forall i | 0 <= i < |effects.actions| :: SafeAction(effects.actions[i]))
  }
  ghost predicate OrderedSearch(req: Request, effects: Effects) {
    exists n, c, k, t, e, x |
      0 <= n && n < c && c < k && k < t && t < e && e < x && x < |effects.actions| ::
      effects.actions[n] == NavigateMail && effects.actions[c] == ClickSearchBox &&
      effects.actions[k] == ClearSearchBox && effects.actions[t] == TypeQuery(req.query) &&
      effects.actions[e] == PressEnter && effects.actions[x] == ReadVisibleRows
  }
  ghost predicate SuccessRows(req: Request, after: State, result: Result) {
    after.mode == ResultsMode && after.listboxPresent && after.renderedQuery == req.query &&
    result.query == req.query && result.maxResults == req.maxResults &&
    |result.messages| == ReturnedCount(req, after) && result.totalReturned == |result.messages| &&
    (forall i | 0 <= i < |result.messages| && i < |after.visibleOptions| ::
       after.visibleOptions[i].account == after.account &&
       SelectedTimestamp(after.visibleOptions[i]) &&
       result.messages[i] == Parsed(after.visibleOptions[i]))
  }
  // Contract covers validation failure and, conditional on Requires, search success or operational failure.
  ghost predicate Contract(req: Request, before: State, after: State, out: Outcome, effects: Effects) {
    ReadOnlyFrame(before, after, effects) &&
    (if !Requires(req) then
       out.InvalidRequest? && after == before && |effects.actions| == 0
     else if out.Success? then
       before.account in before.mailboxes && OrderedSearch(req, effects) &&
       SuccessRows(req, after, out.value)
     else out.Failure?)
  }
}
