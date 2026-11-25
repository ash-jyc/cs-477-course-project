// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/search/search_gmail.py

module Contract_search_gmail_dacca24c {

  // State is an account snapshot. View rows are the unique visible threads for an exact Gmail query; pageIndex is zero based.
  // Effects describe this invocation's browser actions; unrelated external mailbox changes are outside this snapshot.
  datatype Snippet = Missing | Present(text: string)
  datatype MessageRecord = MessageRecord(sender: string, subject: string, snippet: Snippet, unread: bool, starred: bool, hasAttachment: bool)
  datatype SearchHit = SearchHit(threadId: string, visibleTimestamp: string, pageIndex: nat)
  datatype SearchView = SearchView(rows: seq<SearchHit>, olderAvailablePages: set<nat>)
  datatype State = State(accountId: string, accountControlVisible: bool, redirectedToSignIn: bool, mailbox: map<string, MessageRecord>, views: map<string, SearchView>)
  datatype Request = Request(query: string, maxResults: int)
  datatype Message = Message(sender: string, subject: string, snippet: Snippet, timestamp: string, unread: bool, starred: bool, hasAttachment: bool, conversationUrl: string)
  datatype SearchResult = SearchResult(query: string, messages: seq<Message>, totalReturned: int, truncated: bool)
  datatype Result = Success(payload: SearchResult) | InvalidRequest(problem: string) | AuthenticationRequired | OperationalFailure(failure: string)
  datatype Effects = Effects(targetAccountId: string, openedInbox: bool, queryInputs: seq<string>, submittedQueries: seq<string>, olderClicks: nat, openedResults: set<string>, messageWrites: set<string>, advancedConstraints: seq<string>, browserLaunches: nat)

  ghost function DefaultRequest(query: string): Request { Request(query, 50) }
  ghost predicate NonBlank(query: string) { exists i: int | 0 <= i < |query| :: query[i] != ' ' && query[i] != '\t' && query[i] != '\r' && query[i] != '\n' }
  ghost predicate Requires(req: Request, before: State) { NonBlank(req.query) && req.maxResults >= 1 }
  ghost predicate Authenticated(s: State) { s.accountControlVisible && !s.redirectedToSignIn }
  ghost function Limit(req: Request, view: SearchView): int { if req.maxResults < |view.rows| then req.maxResults else |view.rows| }
  ghost function ReturnedMessage(record: MessageRecord, hit: SearchHit): Message {
    Message(record.sender, record.subject, record.snippet, hit.visibleTimestamp, record.unread, record.starred, record.hasAttachment,
            "https://mail.google.com/mail/u/0/#all/" + hit.threadId)
  }

  ghost predicate WellFormedView(s: State, view: SearchView) {
    (forall i: int | 0 <= i < |view.rows| ::
       view.rows[i].threadId in s.mailbox &&
       (i == 0 ==> view.rows[i].pageIndex == 0) &&
       (i > 0 ==> view.rows[i-1].pageIndex <= view.rows[i].pageIndex &&
                  view.rows[i].pageIndex <= view.rows[i-1].pageIndex + 1 &&
                  (view.rows[i].pageIndex > view.rows[i-1].pageIndex ==> view.rows[i-1].pageIndex in view.olderAvailablePages))) &&
    (forall i: int, j: int | 0 <= i < j < |view.rows| :: view.rows[i].threadId != view.rows[j].threadId)
  }

  ghost predicate SafeEffects(req: Request, before: State, after: State, eff: Effects) {
    after == before && eff.targetAccountId == before.accountId && eff.openedResults == {} &&
    eff.messageWrites == {} && eff.advancedConstraints == [] && eff.browserLaunches == 0 &&
    (forall i: int | 0 <= i < |eff.queryInputs| :: eff.queryInputs[i] == req.query) &&
    (forall i: int | 0 <= i < |eff.submittedQueries| :: eff.submittedQueries[i] == req.query)
  }

  ghost predicate ViewOutput(req: Request, s: State, view: SearchView, data: SearchResult, eff: Effects) {
    Requires(req, s) && WellFormedView(s, view) &&
    data.query == req.query && data.totalReturned == |data.messages| &&
    |data.messages| == Limit(req, view) &&
    (forall i: int | 0 <= i < |data.messages| ::
       i < |view.rows| && view.rows[i].threadId in s.mailbox &&
       data.messages[i] == ReturnedMessage(s.mailbox[view.rows[i].threadId], view.rows[i])) &&
    eff.openedInbox && eff.queryInputs == [req.query] && eff.submittedQueries == [req.query] &&
    eff.olderClicks == (if Limit(req, view) > 0 then view.rows[Limit(req, view)-1].pageIndex else 0) &&
    data.truncated == (Limit(req, view) == req.maxResults && Limit(req, view) > 0 &&
                       view.rows[Limit(req, view)-1].pageIndex in view.olderAvailablePages)
  }

  ghost predicate Contract(req: Request, before: State, after: State, result: Result, eff: Effects) {
    SafeEffects(req, before, after, eff) &&
    (if !Requires(req, before) then
       result.InvalidRequest? && eff.openedInbox == false && eff.queryInputs == [] &&
       eff.submittedQueries == [] && eff.olderClicks == 0 &&
       result.problem == (if !NonBlank(req.query) then "query is required" else "max_results must be >= 1")
     else if !Authenticated(before) then
       result.AuthenticationRequired? && eff.openedInbox && eff.queryInputs == [] &&
       eff.submittedQueries == [] && eff.olderClicks == 0
     else if result.Success? then
       req.query in before.views && ViewOutput(req, before, before.views[req.query], result.payload, eff)
     else result.OperationalFailure?)
  }
}
