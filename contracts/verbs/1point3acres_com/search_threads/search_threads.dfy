// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/1point3acres_com/search_threads/search_threads.py

module Contract_search_threads_47363eff {

  // Abstract boundary: feed contains eligible cards in first-seen order. Raw counts and URLs are normalized observations; browser timing and encoding are outside this model.
  datatype OptString = Missing | Present(value: string)
  datatype OptNat = NoCount | Count(value: nat)
  datatype SearchThreadsRequest = SearchThreadsRequest(keyword: string, maxResults: int)
  datatype RawCard = RawCard(threadId: string, url: string, title: string, board: OptString, replies: OptNat, views: OptNat, lastPost: OptString)
  datatype ThreadCard = ThreadCard(title: string, threadUrl: string, author: OptString, board: OptString, replies: OptNat, views: OptNat, lastPost: OptString)
  datatype SearchThreadsResult = SearchThreadsResult(keyword: string, threads: seq<ThreadCard>, loginRequired: bool)
  datatype ErrorKind = BadKeyword | BadLimit | ContainerMissing | UnconfirmedEmpty
  datatype Outcome = Returned(ret: SearchThreadsResult) | Raised(err: ErrorKind)
  datatype State = State(accountId: string, feed: map<string, seq<RawCard>>, activeRoute: string, activeQuery: string)
  datatype Effect = Effect(navigated: bool, route: string, query: string, pageScrolls: nat, observed: seq<RawCard>, containerPresent: bool, wallVisible: bool, emptyMarkerVisible: bool)

  ghost predicate HasKeyword(s: string) {
    exists i :: 0 <= i < |s| && s[i] != ' ' && s[i] != '\t' && s[i] != '\n' && s[i] != '\r'
  }
  ghost predicate Requires(req: SearchThreadsRequest) {
    HasKeyword(req.keyword) && req.maxResults > 0
  }
  ghost predicate Canonical(c: RawCard) {
    c.threadId != "" && c.title != "" &&
    c.url == "https://www.1point3acres.com/bbs/thread-" + c.threadId + "-1-1.html"
  }
  ghost function AsThread(c: RawCard): ThreadCard {
    ThreadCard(c.title, c.url, Missing, c.board, c.replies, c.views, c.lastPost)
  }
  ghost predicate ObservedPrefix(req: SearchThreadsRequest, before: State, eff: Effect) {
    req.keyword in before.feed && |eff.observed| <= req.maxResults &&
    |eff.observed| <= |before.feed[req.keyword]| &&
    (forall i | 0 <= i < |eff.observed| && i < |before.feed[req.keyword]| ::
       eff.observed[i] == before.feed[req.keyword][i] && Canonical(eff.observed[i])) &&
    (forall i, j | 0 <= i < |eff.observed| && 0 <= j < |eff.observed| && i < j ::
       eff.observed[i].url != eff.observed[j].url)
  }
  ghost predicate ResultMatches(req: SearchThreadsRequest, eff: Effect, res: SearchThreadsResult) {
    res.keyword == req.keyword && !res.loginRequired &&
    |res.threads| == |eff.observed| && |res.threads| <= req.maxResults &&
    (forall i | 0 <= i < |res.threads| && i < |eff.observed| ::
       res.threads[i] == AsThread(eff.observed[i]))
  }
  // Contract includes invalid inputs; valid inputs assume completed navigation and page observation.
  ghost predicate Contract(req: SearchThreadsRequest, before: State, after: State, out: Outcome, eff: Effect) {
    if !Requires(req) then
      after == before && !eff.navigated && eff.pageScrolls == 0 &&
      (if !HasKeyword(req.keyword) then out == Raised(BadKeyword)
       else out == Raised(BadLimit))
    else
      before.accountId == after.accountId && before.feed == after.feed &&
      eff.navigated && eff.route == "https://www.1point3acres.com/search" &&
      eff.query == req.keyword && after.activeRoute == eff.route &&
      after.activeQuery == eff.query &&
      (if eff.wallVisible then
         eff.observed == [] && eff.pageScrolls == 0 &&
         out == Returned(SearchThreadsResult(req.keyword, [], true))
       else if !eff.containerPresent then
         eff.observed == [] && eff.pageScrolls == 0 && out == Raised(ContainerMissing)
       else
         (|eff.observed| < req.maxResults ==> eff.pageScrolls > 0) &&
         (if |eff.observed| == 0 then
            (if eff.emptyMarkerVisible then
               req.keyword in before.feed && |before.feed[req.keyword]| == 0 &&
               out == Returned(SearchThreadsResult(req.keyword, [], false))
             else out == Raised(UnconfirmedEmpty))
          else ObservedPrefix(req, before, eff) && out.Returned? &&
               ResultMatches(req, eff, out.ret)))
  }
}
