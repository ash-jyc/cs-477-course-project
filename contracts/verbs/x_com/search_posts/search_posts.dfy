// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/x_com/search_posts/search_posts.py

module Contract_search_posts_0e2e63bf {

  // Observable search behavior; EncodedQuery abstracts byte-level URL encoding.
  datatype Option<T> = None | Some(value: T)
  datatype SearchPostsRequest = SearchPostsRequest(keyword: string, maxResults: int, latest: bool)
  datatype XPost = XPost(postUrl: string, authorName: Option<string>, authorHandle: Option<string>, text: string, publishedAt: Option<string>, replies: Option<nat>, reposts: Option<nat>, likes: Option<nat>, views: Option<nat>, imageCount: nat)
  datatype SearchPostsResult = SearchPostsResult(keyword: string, posts: seq<XPost>, loginRequired: bool)
  datatype Outcome = Returned(value: SearchPostsResult) | InvalidKeyword | InvalidLimit | SelectorRot | TransportFailure
  datatype EncodedQuery = EncodedQuery(raw: string)
  datatype SearchRoute = SearchRoute(origin: string, routePath: string, query: EncodedQuery, source: string, live: bool)
  datatype LandingState = AccountMarkerAbsent | NoResultsMessage(query: string) | TimelineRendered | UnknownPage
  datatype Interaction = Click | Like | Follow | Repost | OpenMenu
  datatype RawArticle = RawArticle(postId: string, handle: string, ownText: string, quotedText: Option<string>, authorName: Option<string>, authorHandle: Option<string>, publishedAt: Option<string>, replies: Option<nat>, reposts: Option<nat>, likes: Option<nat>, views: Option<nat>, imageCount: nat)
  datatype Snapshot = Snapshot(visible: seq<RawArticle>)
  datatype Occurrence = Occurrence(snapshotIndex: int, articleIndex: int, raw: RawArticle)
  datatype SearchEffects = SearchEffects(navigations: seq<SearchRoute>, landing: LandingState, snapshots: seq<Snapshot>, scrolls: seq<int>, pausesMs: seq<int>, interactions: seq<Interaction>, harvested: seq<Occurrence>)
  datatype State = State(profileId: string, accountId: string, pageId: string, likedPosts: set<string>, followedAccounts: set<string>, repostedPosts: set<string>, pageRoute: Option<SearchRoute>)

  ghost predicate Whitespace(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate HasContent(s: string) { exists i | 0 <= i < |s| :: !Whitespace(s[i]) }
  ghost predicate Requires(r: SearchPostsRequest) { HasContent(r.keyword) && r.maxResults > 0 }
  ghost function ExpectedRoute(r: SearchPostsRequest): SearchRoute { SearchRoute("https://x.com", "/search", EncodedQuery(r.keyword), "typed_query", r.latest) }
  ghost predicate Eligible(a: RawArticle) { a.postId != "" && a.handle != "" && a.ownText != "" }
  ghost function ToPost(a: RawArticle): XPost { XPost("https://x.com/" + a.handle + "/status/" + a.postId, a.authorName, a.authorHandle, a.ownText, a.publishedAt, a.replies, a.reposts, a.likes, a.views, a.imageCount) }
  ghost predicate Earlier(si: int, ai: int, sj: int, aj: int) { si < sj || (si == sj && ai < aj) }
  ghost predicate FirstAt(e: SearchEffects, si: int, ai: int) {
    0 <= si < |e.snapshots| && 0 <= ai < |e.snapshots[si].visible| &&
    Eligible(e.snapshots[si].visible[ai]) &&
    !(exists sj, aj | 0 <= sj < |e.snapshots| && 0 <= aj < |e.snapshots[sj].visible| ::
        Earlier(sj, aj, si, ai) && Eligible(e.snapshots[sj].visible[aj]) &&
        e.snapshots[sj].visible[aj].postId == e.snapshots[si].visible[ai].postId)
  }
  ghost predicate ValidOccurrence(e: SearchEffects, o: Occurrence) {
    0 <= o.snapshotIndex < |e.snapshots| &&
    0 <= o.articleIndex < |e.snapshots[o.snapshotIndex].visible| &&
    o.raw == e.snapshots[o.snapshotIndex].visible[o.articleIndex]
  }
  ghost predicate HarvestCorrect(e: SearchEffects) {
    (forall k | 0 <= k < |e.harvested| ::
       ValidOccurrence(e, e.harvested[k]) && FirstAt(e, e.harvested[k].snapshotIndex, e.harvested[k].articleIndex)) &&
    (forall si | 0 <= si < |e.snapshots| ::
       forall ai | 0 <= ai < |e.snapshots[si].visible| ::
         FirstAt(e, si, ai) ==> (exists k | 0 <= k < |e.harvested| ::
                                   e.harvested[k].snapshotIndex == si && e.harvested[k].articleIndex == ai)) &&
    (forall k, j | 0 <= k < j < |e.harvested| ::
       Earlier(e.harvested[k].snapshotIndex, e.harvested[k].articleIndex,
               e.harvested[j].snapshotIndex, e.harvested[j].articleIndex))
  }
  ghost predicate TimelineTrace(r: SearchPostsRequest, e: SearchEffects) {
    |e.snapshots| == |e.scrolls| + 1 && |e.snapshots[0].visible| > 0 &&
    |e.scrolls| <= 15 && |e.pausesMs| == |e.scrolls| &&
    (forall i | 0 <= i < |e.scrolls| :: e.scrolls[i] > 0 && e.pausesMs[i] > 0) &&
    HarvestCorrect(e) &&
    (|e.harvested| < r.maxResults ==> |e.scrolls| == 15) &&
    (forall si {:trigger e.snapshots[si]} | 0 <= si < |e.snapshots| - 1 ::
       |set k | 0 <= k < |e.harvested| && e.harvested[k].snapshotIndex <= si :: k| < r.maxResults)
  }
  ghost predicate EmptyTrace(e: SearchEffects) {
    e.snapshots == [] && e.scrolls == [] && e.pausesMs == [] && e.harvested == []
  }
  ghost predicate NavigationPerformed(r: SearchPostsRequest, e: SearchEffects) {
    e.navigations == [ExpectedRoute(r)]
  }
  ghost predicate ReadOnly(before: State, after: State, e: SearchEffects) {
    before.profileId == after.profileId && before.accountId == after.accountId &&
    before.pageId == after.pageId && before.likedPosts == after.likedPosts &&
    before.followedAccounts == after.followedAccounts &&
    before.repostedPosts == after.repostedPosts && e.interactions == []
  }
  ghost predicate ReturnedPosts(r: SearchPostsRequest, value: SearchPostsResult, e: SearchEffects) {
    value.keyword == r.keyword && !value.loginRequired &&
    |value.posts| == (if |e.harvested| < r.maxResults then |e.harvested| else r.maxResults) &&
    (forall i | 0 <= i < |value.posts| :: value.posts[i] == ToPost(e.harvested[i].raw))
  }
  ghost predicate ReturnedCase(r: SearchPostsRequest, value: SearchPostsResult, e: SearchEffects) {
    NavigationPerformed(r, e) &&
    (match e.landing
     case AccountMarkerAbsent => EmptyTrace(e) && value.keyword == r.keyword && value.posts == [] && value.loginRequired
     case NoResultsMessage(q) => q == r.keyword && EmptyTrace(e) && value.keyword == r.keyword && value.posts == [] && !value.loginRequired
     case TimelineRendered => TimelineTrace(r, e) && |e.harvested| > 0 && ReturnedPosts(r, value, e)
     case UnknownPage => false)
  }
  ghost predicate ValidCase(r: SearchPostsRequest, out: Outcome, e: SearchEffects) {
    match out
    case Returned(value) => ReturnedCase(r, value, e)
    case SelectorRot => NavigationPerformed(r, e) &&
                        ((e.landing.UnknownPage? && EmptyTrace(e)) ||
                         (e.landing.TimelineRendered? && TimelineTrace(r, e) && e.harvested == []))
    case TransportFailure => |e.navigations| <= 1 && |e.scrolls| <= 15
    case InvalidKeyword => false
    case InvalidLimit => false
  }
  ghost predicate InvalidCase(r: SearchPostsRequest, before: State, after: State, out: Outcome, e: SearchEffects) {
    before == after && e.navigations == [] && EmptyTrace(e) &&
    (if !HasContent(r.keyword) then out.InvalidKeyword? else out.InvalidLimit?)
  }
  // Transport failures retain the read-only frame; external browser exceptions are otherwise unspecified.
  ghost predicate Contract(r: SearchPostsRequest, before: State, after: State, out: Outcome, e: SearchEffects) {
    ReadOnly(before, after, e) &&
    (if Requires(r) then ValidCase(r, out, e) else InvalidCase(r, before, after, out, e))
  }
}
