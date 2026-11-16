// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/1point3acres_com/feed/feed.py

module Contract_feed_ab7af11c {

  // State records observed page content; effects record this invocation. Browser internals are abstracted.
  datatype Opt<T> = Missing | Given(item: T)
  datatype Tab = Hot | OtherTab
  datatype FeedRow = FeedRow(path: string, title: string, board: Opt<string>)
  datatype FeedThread = FeedThread(title: string, threadUrl: string, author: Opt<string>, board: Opt<string>, replies: Opt<int>, views: Opt<int>, lastPostTime: Opt<string>)
  datatype FeedRequest = FeedRequest(maxThreads: int)
  datatype FeedResult = FeedResult(threads: seq<FeedThread>, loginRequired: bool)
  datatype Outcome = Returned(result: FeedResult) | InvalidLimit | SelectorMissing | UnusableFeed | OperationalFailure
  datatype State = State(pageId: string, accountId: string, feedOwner: string, pageUrl: string, wall: bool, mainListPresent: bool, selectedTab: Tab, mainFeed: seq<FeedRow>, carousel: seq<FeedRow>, widget: seq<FeedRow>)
  datatype NetworkRequest = NetworkRequest(url: string, aborted: bool)
  datatype Effects = Effects(adRouteInstalled: bool, navTargets: seq<string>, requests: seq<NetworkRequest>, siteWrites: seq<string>, browserFailure: bool)

  ghost function Origin(): string { "https://www.1point3acres.com" }
  ghost function FeedUrl(): string { "https://www.1point3acres.com/home" }
  ghost function ThreadPrefix(): string { "/home/thread/" }
  ghost predicate StartsWith(s: string, prefix: string) {
    |s| >= |prefix| && s[..|prefix|] == prefix
  }
  ghost predicate Contains(s: string, part: string)
    decreases |s|
  {
    StartsWith(s, part) || (|s| > 0 && Contains(s[1..], part))
  }
  ghost predicate AdUrl(url: string) {
    Contains(url, "assets.1p3a.com") || Contains(url, "rubiconproject.com") ||
    Contains(url, "googlesyndication.com") || Contains(url, "doubleclick.net") ||
    Contains(url, "adnxs.com")
  }
  ghost predicate NavigationSafety(e: Effects) {
    |e.navTargets| <= 2 &&
    (|e.navTargets| > 0 ==> e.adRouteInstalled) &&
    (forall i | 0 <= i < |e.navTargets| :: e.navTargets[i] == FeedUrl()) &&
    (forall i | 0 <= i < |e.requests| :: AdUrl(e.requests[i].url) ==> e.requests[i].aborted)
  }
  ghost predicate UsableFeed(rows: seq<FeedRow>) {
    exists i | 0 <= i < |rows| :: rows[i].title != ""
  }
  ghost predicate ThreadPaths(rows: seq<FeedRow>) {
    forall i | 0 <= i < |rows| :: StartsWith(rows[i].path, ThreadPrefix())
  }
  ghost function Prefix(rows: seq<FeedRow>, n: int): seq<FeedRow> {
    if n <= 0 then [] else if n < |rows| then rows[..n] else rows
  }
  ghost function AsThread(row: FeedRow): FeedThread {
    FeedThread(row.title, Origin() + row.path, Missing, row.board, Missing, Missing, Missing)
  }
  ghost function Project(rows: seq<FeedRow>): seq<FeedThread> {
    seq(|rows|, i requires 0 <= i < |rows| => AsThread(rows[i]))
  }
  ghost predicate Requires(req: FeedRequest, before: State) {
    before.pageId != ""
  }
  ghost predicate Frame(before: State, after: State, e: Effects) {
    after.pageId == before.pageId && after.accountId == before.accountId && e.siteWrites == []
  }
  ghost predicate MainFeedReady(s: State) {
    s.mainListPresent && s.accountId != "" && s.feedOwner == s.accountId &&
    s.selectedTab == Hot && ThreadPaths(s.mainFeed) && UsableFeed(s.mainFeed)
  }
  ghost predicate Contract(req: FeedRequest, before: State, after: State, out: Outcome, e: Effects) {
    Requires(req, before) && Frame(before, after, e) && NavigationSafety(e) &&
    (match out
     case InvalidLimit =>
       req.maxThreads <= 0 && after == before && !e.adRouteInstalled &&
       e.navTargets == [] && e.requests == [] && !e.browserFailure
     case SelectorMissing =>
       req.maxThreads > 0 && !e.browserFailure && !after.mainListPresent && !after.wall
     case UnusableFeed =>
       req.maxThreads > 0 && !e.browserFailure && after.mainListPresent &&
       !after.wall && !UsableFeed(after.mainFeed)
     case OperationalFailure => req.maxThreads > 0 && e.browserFailure
     case Returned(res) =>
       req.maxThreads > 0 && !e.browserFailure &&
       (if after.wall then res.loginRequired && res.threads == []
        else MainFeedReady(after) && !res.loginRequired &&
             res.threads == Project(Prefix(after.mainFeed, req.maxThreads))))
  }
}
