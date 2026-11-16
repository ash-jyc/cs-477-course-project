// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/teams_microsoft_com/teams_microsoft_com__search/teams_search_messages.py

module Contract_teams_search_messages_58ecba57 {

  // Durable Teams data and browser identity are state; search-pane activity is modeled as effects.
  // Cards are ordered observations after DOM extraction. Exact selector and text normalization are outside this boundary.
  datatype Request = SearchRequest(searchText: string, maxResults: int)
  datatype Message = SearchMessage(sender: string, container: string, containerKind: string, snippet: string, sentAt: string)
  datatype SearchResult = FoundMessages(query: string, rows: seq<Message>, totalReturned: int, truncated: bool)
  datatype Outcome = SearchOk(value: SearchResult) | InvalidRequest(errorText: string) | BrowserError(browserErrorText: string)
  datatype State = TeamsState(accountId: string, pageId: string, signedAccounts: set<string>, tabIds: set<string>, threads: map<string, seq<Message>>)
  datatype Effect = GoToTeams | DismissWebDialog | SubmitSearch(submittedText: string) | ChooseMessages | ClickNext(fromPage: int) | OpenCard | OpenConversation | ChangeThread | OpenTab | ScrollResults | LogIn
  datatype Card = VisibleCard(headerLines: seq<string>, cardSender: string, cardTime: string, cardSnippet: string)
  datatype PageView = MessagePage(cards: seq<Card>)
  datatype Observation = SearchObservation(observedAccount: string, observedPage: string, pages: seq<PageView>, tabInitiallySelected: bool, tabSelectedAtEnd: bool, nextUsableAtEnd: bool)
  ghost function DefaultRequest(q: string): Request { SearchRequest(q, 20) }
  ghost predicate AsciiWhitespace(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate VisibleQuery(s: string) { exists i | 0 <= i < |s| :: !AsciiWhitespace(s[i]) }
  ghost predicate ValidRequest(r: Request) { r.maxResults > 0 && VisibleQuery(r.searchText) }
  ghost predicate Requires(r: Request, before: State) { before.pageId in before.tabIds && before.accountId in before.signedAccounts }
  ghost predicate Allowed(e: Effect) { e.GoToTeams? || e.DismissWebDialog? || e.SubmitSearch? || e.ChooseMessages? || e.ClickNext? }
  ghost function Prefix80(s: string): string { if |s| <= 80 then s else s[..80] }
  ghost predicate SameKey(a: Message, b: Message) { a.sender == b.sender && a.container == b.container && a.sentAt == b.sentAt && Prefix80(a.snippet) == Prefix80(b.snippet) }
  ghost function ContainerName(c: Card): string {
    if |c.headerLines| == 0 then ""
    else if |c.headerLines| == 1 then c.headerLines[0]
    else c.headerLines[0] + " > " + c.headerLines[1]
  }
  ghost predicate HasChannelSeparator(s: string)
    decreases |s|
  { if |s| < 3 then false else s[..3] == " > " || HasChannelSeparator(s[1..]) }
  ghost function ParseCard(c: Card): Message {
    SearchMessage(c.cardSender, ContainerName(c),
                  if HasChannelSeparator(ContainerName(c)) then "channel" else "chat",
                  c.cardSnippet, c.cardTime)
  }
  ghost function ParseCards(cards: seq<Card>): seq<Message>
    decreases |cards|
  { if |cards| == 0 then [] else [ParseCard(cards[0])] + ParseCards(cards[1..]) }
  ghost function Flatten(pages: seq<PageView>): seq<Message>
    decreases |pages|
  { if |pages| == 0 then [] else ParseCards(pages[0].cards) + Flatten(pages[1..]) }
  ghost predicate Seen(acc: seq<Message>, m: Message) { exists i | 0 <= i < |acc| :: SameKey(acc[i], m) }
  ghost function Collect(xs: seq<Message>, cap: int, acc: seq<Message>): seq<Message>
    decreases |xs|
  { if |xs| == 0 || |acc| >= cap then acc
    else if Seen(acc, xs[0]) then Collect(xs[1..], cap, acc)
    else Collect(xs[1..], cap, acc + [xs[0]]) }
  ghost function NextCount(es: seq<Effect>): int
    decreases |es|
  { if |es| == 0 then 0 else (if es[0].ClickNext? then 1 else 0) + NextCount(es[1..]) }
  ghost predicate HasPageClicks(es: seq<Effect>, n: int)
    decreases n
  { if n <= 0 then true else ClickNext(n - 1) in es && HasPageClicks(es, n - 1) }
  ghost predicate RoomBeforeLaterPages(pages: seq<PageView>, cap: int, acc: seq<Message>)
    decreases |pages|
  { |pages| <= 1 ||
    (|Collect(ParseCards(pages[0].cards), cap, acc)| < cap &&
     RoomBeforeLaterPages(pages[1..], cap, Collect(ParseCards(pages[0].cards), cap, acc))) }
  ghost predicate PageShape(obs: Observation) {
    1 <= |obs.pages| <= 10 &&
    (forall i | 0 <= i < |obs.pages| ::
       (forall j | 0 <= j < |obs.pages[i].cards| ::
          1 <= |obs.pages[i].cards[j].headerLines| <= 2))
  }
  ghost predicate SuccessTrace(r: Request, before: State, out: SearchResult, es: seq<Effect>, obs: Observation) {
    obs.observedAccount == before.accountId && obs.observedPage == before.pageId &&
    PageShape(obs) && SubmitSearch(r.searchText) in es && obs.tabSelectedAtEnd &&
    (ChooseMessages in es <==> !obs.tabInitiallySelected) &&
    NextCount(es) == |obs.pages| - 1 && HasPageClicks(es, |obs.pages| - 1) &&
    RoomBeforeLaterPages(obs.pages, r.maxResults, []) &&
    out.query == r.searchText &&
    out.rows == Collect(Flatten(obs.pages), r.maxResults, []) &&
    out.totalReturned == |out.rows| && |out.rows| <= r.maxResults &&
    out.truncated == (|out.rows| == r.maxResults && obs.nextUsableAtEnd)
  }
  ghost predicate Contract(r: Request, before: State, after: State, outcome: Outcome, es: seq<Effect>, obs: Observation) {
    Requires(r, before) && before == after &&
    (forall i | 0 <= i < |es| ::
       Allowed(es[i]) && (!es[i].SubmitSearch? || es[i].submittedText == r.searchText)) &&
    (if r.maxResults <= 0 then
       outcome.InvalidRequest? && outcome.errorText == "max_results must be positive" && |es| == 0
     else if !VisibleQuery(r.searchText) then
       outcome.InvalidRequest? && outcome.errorText == "query must be non-empty" && |es| == 0
     else if outcome.SearchOk? then SuccessTrace(r, before, outcome.value, es, obs)
     else outcome.BrowserError?)
  }
}
