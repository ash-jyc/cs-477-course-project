// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/OneNote/onenote_com__search/onenote_search.py

module Contract_onenote_search_4082d571 {

  // SearchState is a snapshot of OneNote data and rendered listings. Browser actions are modeled separately.
  // Card provenance and flattened visible text are abstract inputs, not browser extraction code.
  datatype SearchRequest = SearchRequest(requestQuery: string, requestedMax: int)
  datatype SearchKey = SearchKey(accountKey: string, termKey: string)
  datatype Notebook = Notebook(storedPageIds: set<string>)
  datatype Card = Card(cardPageId: string, cardNotebookId: string, visibleTitle: string, flattenedSnippet: string, visibleModified: string)
  datatype Listing = Listing(listingCards: seq<Card>, emptyMessageVisible: bool)
  datatype SearchState = SearchState(currentAccount: string, userSignedIn: bool, notebookStore: map<string, Notebook>, accessibleByAccount: map<string, set<string>>, searchListings: map<SearchKey, Listing>)
  datatype SearchItem = SearchItem(itemTitle: string, itemSection: string, itemNotebook: string, itemSnippet: string, itemModified: string)
  datatype SearchResult = SearchResult(resultQuery: string, resultMax: int, resultItems: seq<SearchItem>, resultTotal: nat)
  datatype SearchErrorKind = InvalidLimit | EmptyQuery | LoadFailure
  datatype SearchOutcome = SearchSuccess(successValue: SearchResult) | SearchError(failureKind: SearchErrorKind)
  datatype SearchEvent = GoHome | ShellReady | SearchFor(submittedQuery: string) | ResultsReady | ReadListing | OpenCard | ScrollMore | ChangeFilter | SwitchQuery | WriteOneNote | SignIn | CloseBrowser

  ghost predicate NonBlank(q: string) {
    exists i | 0 <= i < |q| :: q[i] != ' ' && q[i] != '\t' && q[i] != '\n' && q[i] != '\r'
  }

  ghost predicate Requires(req: SearchRequest, before: SearchState) {
    req.requestedMax > 0 && NonBlank(req.requestQuery) &&
    before.currentAccount != "" && before.userSignedIn &&
    before.currentAccount in before.accessibleByAccount
  }

  ghost predicate CardFromAccount(st: SearchState, card: Card) {
    st.currentAccount in st.accessibleByAccount &&
    card.cardNotebookId in st.accessibleByAccount[st.currentAccount] &&
    card.cardNotebookId in st.notebookStore &&
    card.cardPageId in st.notebookStore[card.cardNotebookId].storedPageIds
  }

  ghost predicate ValidListing(st: SearchState, listing: Listing) {
    (listing.emptyMessageVisible ==> |listing.listingCards| == 0) &&
    (forall i | 0 <= i < |listing.listingCards| :: CardFromAccount(st, listing.listingCards[i]))
  }

  ghost predicate Ready(listing: Listing) {
    |listing.listingCards| > 0 || listing.emptyMessageVisible
  }

  ghost function Project(card: Card): SearchItem {
    SearchItem(card.visibleTitle, "", "",
               if |card.flattenedSnippet| > 150 then card.flattenedSnippet[..150] else card.flattenedSnippet,
               card.visibleModified)
  }

  ghost function TakeCount(cards: seq<Card>, cap: int): nat {
    if cap <= 0 then 0 else if |cards| < cap then |cards| else cap
  }

  ghost function ProjectPrefix(cards: seq<Card>, cap: int): seq<SearchItem> {
    seq(TakeCount(cards, cap), i requires 0 <= i < TakeCount(cards, cap) => Project(cards[i]))
  }

  // Only relevant actions and readiness observations appear in this trace.
  ghost function ExpectedTrace(req: SearchRequest): seq<SearchEvent> {
    [GoHome, ShellReady, SearchFor(req.requestQuery), ResultsReady, ReadListing]
  }

  ghost predicate AllowedPrefix(req: SearchRequest, events: seq<SearchEvent>) {
    |events| <= |ExpectedTrace(req)| && events == ExpectedTrace(req)[..|events|]
  }

  ghost predicate SuccessShape(req: SearchRequest, before: SearchState, value: SearchResult) {
    SearchKey(before.currentAccount, req.requestQuery) in before.searchListings &&
    ValidListing(before, before.searchListings[SearchKey(before.currentAccount, req.requestQuery)]) &&
    Ready(before.searchListings[SearchKey(before.currentAccount, req.requestQuery)]) &&
    value.resultQuery == req.requestQuery && value.resultMax == req.requestedMax &&
    value.resultItems == ProjectPrefix(before.searchListings[SearchKey(before.currentAccount, req.requestQuery)].listingCards, req.requestedMax) &&
    value.resultTotal == |value.resultItems|
  }

  ghost predicate Contract(req: SearchRequest, before: SearchState, after: SearchState, outcome: SearchOutcome, events: seq<SearchEvent>) {
    before == after &&
    (if req.requestedMax <= 0 then
       outcome.SearchError? && outcome.failureKind == InvalidLimit && events == []
     else if !NonBlank(req.requestQuery) then
       outcome.SearchError? && outcome.failureKind == EmptyQuery && events == []
     else
       Requires(req, before) &&
       ((outcome.SearchSuccess? && events == ExpectedTrace(req) && SuccessShape(req, before, outcome.successValue)) ||
        (outcome.SearchError? && outcome.failureKind == LoadFailure && AllowedPrefix(req, events))))
  }
}
