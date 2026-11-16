// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/hotcrp_com/list_papers/hotcrp_list_papers.py

module Contract_hotcrp_list_papers_42fd8b34 {

  // State models HotCRP account data; Effect records browser navigation and server writes.
  // Server responses are abstract observations, not a browser implementation.
  datatype MaybeInt = Absent | Present(number: int)
  datatype PaperRow = PaperRow(paperId: int, title: string, topicScore: MaybeInt, preference: MaybeInt)
  datatype Request = Request(site: string, query: string, maxResults: int)
  datatype ListResult = ListResult(site: string, query: string, papers: seq<PaperRow>, totalMatched: nat, totalReturned: nat, truncated: bool)
  datatype Outcome = Success(data: ListResult) | AuthenticationRequired | ReadFailure
  datatype ViewKey = ViewKey(account: string, host: string, search: string)
  datatype PreferenceKey = PreferenceKey(account: string, host: string, paperId: int)
  datatype ReviewKey = ReviewKey(account: string, host: string, paperId: int)
  datatype PageView = SignInPage | NoMatchPage | RowsPage(rows: seq<PaperRow>) | UnexpectedPage
  datatype State = State(currentAccount: string, responses: map<ViewKey, PageView>, preferences: map<PreferenceKey, MaybeInt>, reviews: map<ReviewKey, string>)
  datatype WriteAction = SetPreference | SubmitReview | OtherServerWrite
  datatype Effect = Effect(scheme: string, host: string, path: string, search: string, account: string, writes: set<WriteAction>)

  ghost function DefaultRequest(site: string): Request { Request(site, "", 100) }

  ghost predicate ValidHost(site: string) {
    |site| > 0 && (forall i | 0 <= i < |site| ::
                     site[i] != '/' && site[i] != ':' && site[i] != '?' && site[i] != '#' && site[i] != ' ')
  }

  // Positive limits are an inferred input domain; the source clamps other values.
  ghost predicate Requires(req: Request, before: State) {
    ValidHost(req.site) && req.maxResults > 0
  }

  ghost function StoredPreference(st: State, site: string, pid: int): MaybeInt {
    var k := PreferenceKey(st.currentAccount, site, pid);
    if k in st.preferences then st.preferences[k] else Absent
  }

  ghost predicate UniqueIds(rows: seq<PaperRow>) {
    forall i: int, j: int | 0 <= i < |rows| && 0 <= j < |rows| && i != j ::
      rows[i].paperId != rows[j].paperId
  }

  ghost predicate EmptyResult(req: Request, res: ListResult) {
    res.site == req.site && res.query == req.query && res.papers == [] &&
    res.totalMatched == 0 && res.totalReturned == 0 && !res.truncated
  }

  ghost predicate RowsResult(req: Request, st: State, rows: seq<PaperRow>, res: ListResult) {
    req.maxResults > 0 && UniqueIds(rows) &&
    (forall i | 0 <= i < |rows| ::
       rows[i].preference == StoredPreference(st, req.site, rows[i].paperId)) &&
    res.site == req.site && res.query == req.query &&
    res.papers == rows[..(if |rows| <= req.maxResults then |rows| else req.maxResults)] &&
    res.totalMatched == |rows| && res.totalReturned == |res.papers| &&
    res.truncated == (|rows| > |res.papers|)
  }

  ghost predicate ReadEffect(req: Request, before: State, after: State, effect: Effect) {
    after == before && effect.scheme == "https" && effect.host == req.site &&
    effect.path == "/reviewprefs" && effect.search == req.query &&
    effect.account == before.currentAccount && effect.writes == {}
  }

  ghost predicate ViewOutcome(req: Request, before: State, view: PageView, outcome: Outcome) {
    if view.SignInPage? then outcome.AuthenticationRequired?
    else if view.NoMatchPage? then outcome.Success? && EmptyResult(req, outcome.data)
    else if view.RowsPage? then
      if |view.rows| == 0 then outcome.ReadFailure?
      else outcome.Success? && RowsResult(req, before, view.rows, outcome.data)
    else outcome.ReadFailure?
  }

  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, effect: Effect) {
    Requires(req, before) && ReadEffect(req, before, after, effect) &&
    (var k := ViewKey(before.currentAccount, req.site, req.query);
     if k in before.responses then ViewOutcome(req, before, before.responses[k], outcome)
     else outcome.ReadFailure?)
  }
}
