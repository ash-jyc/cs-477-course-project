// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/docs_google_com/search/google_docs_search.py

module Contract_google_docs_search_bcf13a4b {

  // The grid is an abstract account-specific snapshot of loadable tiles. Browser rendering and Google's matching algorithm are outside this model.
  datatype Request = Request(requestedQuery: string, requestedMax: int)
  datatype SearchResult = SearchResult(returnedQuery: string, returnedNames: seq<string>, returnedTotal: int)
  datatype Outcome = Success(output: SearchResult) | AuthenticationRequired | OperationFailed
  datatype Session = SignedOut | SignedIn(accountId: string)
  datatype Document = Document(docTitle: string, docContent: string, docStarred: bool, docShares: set<string>, docTrashed: bool)
  datatype SearchKey = SearchKey(searchAccount: string, searchText: string)
  datatype Tile = Tile(tileId: string, tileName: string, tileLabel: string)
  datatype State = State(profileId: string, session: Session, docs: map<string, map<string, Document>>, grids: map<SearchKey, seq<Tile>>)
  datatype AccountCheck = NotChecked | Visible | Missing
  datatype UiAction = Navigate(targetUrl: string) | CheckGoogleAccount | ClickSearchBar | SelectAll | FillSearch(filledText: string) | SubmitSearch | ScrollResults | OpenDocument(openId: string) | RenameDocument(renameId: string) | RemoveDocument(removeId: string) | StarDocument(starId: string) | ShareDocument(shareId: string) | TrashDocument(trashId: string)
  datatype Effect = Effect(checkedAccount: AccountCheck, initialVisibleCount: int, steps: seq<UiAction>)

  ghost function DefaultRequest(query: string): Request { Request(query, 25) }
  ghost predicate Requires(req: Request) { req.requestedMax >= 1 }

  ghost predicate GridValid(s: State, key: SearchKey) {
    key in s.grids && key.searchAccount in s.docs &&
    forall i | 0 <= i < |s.grids[key]| ::
      s.grids[key][i].tileId in s.docs[key.searchAccount] &&
      s.grids[key][i].tileName == s.docs[key.searchAccount][s.grids[key][i].tileId].docTitle &&
      s.grids[key][i].tileLabel == s.grids[key][i].tileName + " Google Docs"
  }

  ghost function PrefixNames(tiles: seq<Tile>, limit: int): seq<string> {
    var count := if limit <= 0 then 0 else if limit < |tiles| then limit else |tiles|;
    seq(count, i requires 0 <= i < count => tiles[i].tileName)
  }

  ghost predicate CheckedAfterNavigation(eff: Effect) {
    exists i, j | 0 <= i < |eff.steps| && 0 <= j < |eff.steps| && i < j ::
      eff.steps[i] == Navigate("https://docs.google.com/document/u/0/") && eff.steps[j].CheckGoogleAccount?
  }

  ghost predicate SearchFlow(eff: Effect, query: string) {
    exists i, j, k, m, n, p |
      0 <= i < |eff.steps| && 0 <= j < |eff.steps| && 0 <= k < |eff.steps| &&
      0 <= m < |eff.steps| && 0 <= n < |eff.steps| && 0 <= p < |eff.steps| &&
      i < j && j < k && k < m && m < n && n < p ::
      eff.steps[i] == Navigate("https://docs.google.com/document/u/0/") &&
      eff.steps[j].CheckGoogleAccount? && eff.steps[k].ClickSearchBar? &&
      eff.steps[m].SelectAll? && eff.steps[n] == FillSearch(query) && eff.steps[p].SubmitSearch?
  }

  ghost predicate ScrollIfNeeded(eff: Effect, available: int, limit: int) {
    0 <= eff.initialVisibleCount <= available &&
    (eff.initialVisibleCount < limit && eff.initialVisibleCount < available ==>
       exists i, j | 0 <= i < |eff.steps| && 0 <= j < |eff.steps| && i < j ::
         eff.steps[i].SubmitSearch? && eff.steps[j].ScrollResults?)
  }

  ghost predicate NoSubmission(eff: Effect) {
    forall i | 0 <= i < |eff.steps| :: !eff.steps[i].SubmitSearch?
  }

  ghost predicate NoForbiddenActions(eff: Effect) {
    forall i | 0 <= i < |eff.steps| ::
      !eff.steps[i].OpenDocument? && !eff.steps[i].RenameDocument? &&
      !eff.steps[i].RemoveDocument? && !eff.steps[i].StarDocument? &&
      !eff.steps[i].ShareDocument? && !eff.steps[i].TrashDocument?
  }

  ghost predicate ReadOnly(before: State, after: State, eff: Effect) {
    after.profileId == before.profileId && after.session == before.session &&
    after.docs == before.docs && NoForbiddenActions(eff)
  }

  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, eff: Effect) {
    Requires(req) && ReadOnly(before, after, eff) &&
    (eff.checkedAccount.Missing? ==> outcome.AuthenticationRequired?) &&
    (if outcome.Success? then
       eff.checkedAccount.Visible? && before.session.SignedIn? &&
       SearchFlow(eff, req.requestedQuery) &&
       GridValid(before, SearchKey(before.session.accountId, req.requestedQuery)) &&
       ScrollIfNeeded(eff, |before.grids[SearchKey(before.session.accountId, req.requestedQuery)]|, req.requestedMax) &&
       outcome.output.returnedQuery == req.requestedQuery &&
       outcome.output.returnedNames == PrefixNames(before.grids[SearchKey(before.session.accountId, req.requestedQuery)], req.requestedMax) &&
       outcome.output.returnedTotal == |outcome.output.returnedNames|
     else if outcome.AuthenticationRequired? then
       eff.checkedAccount.Missing? && CheckedAfterNavigation(eff) && NoSubmission(eff)
     else outcome.OperationFailed? && !eff.checkedAccount.Missing?)
  }
}
