// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/read_conversation/read_gmail_conversation.py

module Contract_read_gmail_conversation_0c0ad4db {

  // The mailbox and rendered fields abstract Gmail observations; UI actions abstract browser effects.
  datatype Request = Request(conversationUrl: string)
  datatype Message = Message(sender: string, recipients: seq<string>, timestamp: string, bodyText: string, attachmentNames: seq<string>)
  datatype Result = Result(subject: string, messages: seq<Message>, totalMessages: int)
  datatype Outcome = Ok(value: Result) | InvalidConversationUrlError | AuthenticationRequiredError | ConversationNotFoundError
  datatype StoredMessage = StoredMessage(visibleSender: string, visibleRecipients: seq<string>, visibleTimestamp: string, normalizedBody: string, visibleAttachments: seq<string>)
  datatype Conversation = Conversation(threadId: string, subjectText: string, storedMessages: seq<StoredMessage>, rendered: bool, firstBodyRendered: bool, labels: set<string>, starred: bool, archived: bool, deleted: bool)
  datatype State = State(browserId: string, accountId: string, mailbox: map<(string, string), Conversation>, readThreads: set<(string, string)>, signInRedirects: set<(string, string)>)
  datatype UiAction = Navigate(targetUrl: string) | Expand(targetThread: string, messageIndex: int) | ShowDetails(detailThread: string, detailIndex: int) | OtherAction(kind: string)

  ghost function AlphaNum(c: char): bool {
    ('a' <= c && c <= 'z') || ('A' <= c && c <= 'Z') || ('0' <= c && c <= '9')
  }
  ghost function IdentifierAt(u: string, lo: int, hi: int): bool {
    0 <= lo && lo + 12 <= hi && hi <= |u| &&
    (forall i | lo <= i < hi :: AlphaNum(u[i]))
  }
  ghost predicate ValidConversationUrl(u: string) {
    var prefix := "https://mail.google.com/mail/";
    |u| >= |prefix| && u[..|prefix|] == prefix &&
    (exists hash, lo, hi: int ::
       |prefix| <= hash < lo && lo < hi <= |u| && u[hash] == '#' &&
       (lo == hash + 1 || u[lo - 1] == '/') &&
       (hi == |u| || u[hi] == '/') && IdentifierAt(u, lo, hi))
  }
  ghost predicate Requires(req: Request, before: State) { before.browserId != "" && before.accountId != "" }
  ghost predicate Present(req: Request, before: State) {
    (before.accountId, req.conversationUrl) in before.mailbox &&
    before.mailbox[(before.accountId, req.conversationUrl)].rendered &&
    before.mailbox[(before.accountId, req.conversationUrl)].firstBodyRendered &&
    |before.mailbox[(before.accountId, req.conversationUrl)].storedMessages| > 0
  }
  ghost predicate MessageMatches(actual: Message, stored: StoredMessage) {
    actual.sender == stored.visibleSender &&
    actual.recipients == stored.visibleRecipients &&
    actual.timestamp == stored.visibleTimestamp &&
    actual.bodyText == stored.normalizedBody &&
    actual.attachmentNames == stored.visibleAttachments
  }
  ghost predicate SuccessMatches(req: Request, before: State, result: Result) {
    Present(req, before) &&
    result.subject == before.mailbox[(before.accountId, req.conversationUrl)].subjectText &&
    result.totalMessages == |result.messages| &&
    |result.messages| == |before.mailbox[(before.accountId, req.conversationUrl)].storedMessages| &&
    (forall i | 0 <= i < |result.messages| && i < |before.mailbox[(before.accountId, req.conversationUrl)].storedMessages| ::
       MessageMatches(result.messages[i], before.mailbox[(before.accountId, req.conversationUrl)].storedMessages[i]))
  }
  ghost predicate AllowedFollowup(req: Request, before: State, action: UiAction) {
    (before.accountId, req.conversationUrl) in before.mailbox &&
    ((action.Expand? && action.targetThread == before.mailbox[(before.accountId, req.conversationUrl)].threadId &&
      0 <= action.messageIndex < |before.mailbox[(before.accountId, req.conversationUrl)].storedMessages|) ||
     (action.ShowDetails? && action.detailThread == before.mailbox[(before.accountId, req.conversationUrl)].threadId &&
      0 <= action.detailIndex < |before.mailbox[(before.accountId, req.conversationUrl)].storedMessages|))
  }
  ghost predicate AllowedActions(req: Request, before: State, actions: seq<UiAction>) {
    if ValidConversationUrl(req.conversationUrl) then
      |actions| > 0 && actions[0].Navigate? && actions[0].targetUrl == req.conversationUrl &&
      (forall i | 1 <= i < |actions| :: AllowedFollowup(req, before, actions[i]))
    else actions == []
  }
  ghost predicate ReadFrame(req: Request, before: State, after: State) {
    before.readThreads <= after.readThreads &&
    (if (before.accountId, req.conversationUrl) in before.mailbox then
       after.readThreads - before.readThreads <=
       {(before.accountId, before.mailbox[(before.accountId, req.conversationUrl)].threadId)}
     else after.readThreads == before.readThreads)
  }
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, actions: seq<UiAction>) {
    Requires(req, before) &&
    after.browserId == before.browserId && after.accountId == before.accountId &&
    after.mailbox == before.mailbox && after.signInRedirects == before.signInRedirects &&
    ReadFrame(req, before, after) && AllowedActions(req, before, actions) &&
    (if !ValidConversationUrl(req.conversationUrl) then
       outcome.InvalidConversationUrlError? && after.readThreads == before.readThreads
     else if (before.accountId, req.conversationUrl) in before.signInRedirects then
       outcome.AuthenticationRequiredError? && |actions| == 1 && after.readThreads == before.readThreads
     else if !Present(req, before) then
       outcome.ConversationNotFoundError? && after.readThreads == before.readThreads
     else
       outcome.Ok? && SuccessMatches(req, before, outcome.value))
  }
}
