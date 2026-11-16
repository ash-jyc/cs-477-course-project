// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/reddit_com/search_posts/search_posts.py

module Contract_search_posts_e14c916c {

  // Observations abstract the page after navigation; this does not implement Playwright or DOM parsing.
  datatype SortOrder = Relevance | Newest
  datatype Request = Request(keyword: string, maxResults: int, sortOrder: SortOrder)
  datatype OptString = Absent | SomeString(text: string)
  datatype OptNumber = NoNumber | SomeNumber(value: int)
  datatype RawPost = RawPost(fullname: string, base36: string, title: string, community: string, author: OptString, score: OptNumber, commentCount: OptNumber, createdAt: OptString)
  datatype Post = Post(postUrl: string, postId: string, title: string, author: OptString, subreddit: OptString, score: OptNumber, commentCount: OptNumber, createdAt: OptString, postType: OptString, isPromoted: bool)
  datatype Result = Result(keyword: string, posts: seq<Post>, loginRequired: bool)
  datatype Outcome = Returned(payload: Result) | InvalidKeyword | InvalidLimit | SelectorFailure
  datatype SearchRoute = SearchRoute(baseUrl: string, decodedQuery: string, newSort: bool)
  datatype MaybeRoute = NoRoute | Go(route: SearchRoute)
  datatype SearchObservation = NoCards(noCardsLoggedIn: bool, noResultsText: bool) | Cards(cardsLoggedIn: bool, snapshots: seq<seq<RawPost>>)
  datatype Interaction = Upvote | Downvote | Comment | Join | Follow | OtherInteraction
  datatype State = State(pageId: string, accountId: string, votes: map<string, int>, commentsByPost: map<string, seq<string>>, joined: set<string>, followed: set<string>, observation: SearchObservation)
  datatype Effects = Effects(navigation: MaybeRoute, scrollSteps: nat, harvests: seq<seq<RawPost>>, interactions: seq<Interaction>)

  ghost predicate AsciiSpace(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate HasKeyword(s: string) { exists i | 0 <= i < |s| :: !AsciiSpace(s[i]) }
  // All typed requests are admitted; validation errors are modeled in Contract.
  ghost predicate Requires(req: Request, s0: State) { true }
  ghost function Destination(req: Request): SearchRoute { SearchRoute("https://www.reddit.com/search/", req.keyword, req.sortOrder == Newest) }
  ghost predicate Forbidden(a: Interaction) { a == Upvote || a == Downvote || a == Comment || a == Join || a == Follow }
  ghost predicate ReadOnly(s0: State, s1: State, fx: Effects) {
    s0.pageId == s1.pageId && s0.accountId == s1.accountId &&
    s0.votes == s1.votes && s0.commentsByPost == s1.commentsByPost &&
    s0.joined == s1.joined && s0.followed == s1.followed &&
    (forall i | 0 <= i < |fx.interactions| :: !Forbidden(fx.interactions[i]))
  }
  ghost predicate Eligible(r: RawPost) {
    r.base36 != "" && r.fullname == "t3_" + r.base36 &&
    r.title != "" && r.community != ""
  }
  ghost function Flatten(ss: seq<seq<RawPost>>): seq<RawPost>
    decreases |ss|
  { if |ss| == 0 then [] else ss[0] + Flatten(ss[1..]) }
  // chosen contains each eligible ID at its first encounter, in encounter order.
  ghost predicate DistinctHarvest(xs: seq<RawPost>, chosen: seq<RawPost>) {
    exists idx: seq<nat> ::
      |idx| == |chosen| &&
      (forall j | 0 <= j < |idx| ::
         idx[j] < |xs| && Eligible(xs[idx[j]]) && chosen[j] == xs[idx[j]] &&
         (j == 0 || idx[j-1] < idx[j]) &&
         (forall k | 0 <= k < idx[j] ::
            !Eligible(xs[k]) || xs[k].fullname != xs[idx[j]].fullname)) &&
      (forall i | 0 <= i < |xs| ::
         !Eligible(xs[i]) ||
         (exists j | 0 <= j < |chosen| :: xs[i].fullname == chosen[j].fullname))
  }
  ghost predicate Mapped(r: RawPost, p: Post) {
    p.postId == r.fullname && p.title == r.title &&
    p.postUrl == "https://www.reddit.com/r/" + r.community + "/comments/" + r.base36 + "/" &&
    p.subreddit == SomeString("r/" + r.community) && p.author == r.author &&
    p.score == r.score && p.commentCount == r.commentCount && p.createdAt == r.createdAt
  }
  ghost predicate EmptyReturn(req: Request, out: Outcome, login: bool) {
    out.Returned? && out.payload.keyword == req.keyword &&
    out.payload.loginRequired == login && out.payload.posts == []
  }
  ghost predicate PostsReturn(req: Request, out: Outcome, chosen: seq<RawPost>) {
    out.Returned? && out.payload.keyword == req.keyword && !out.payload.loginRequired &&
    |out.payload.posts| <= req.maxResults && |out.payload.posts| <= |chosen| &&
    (|out.payload.posts| == req.maxResults || |out.payload.posts| == |chosen|) &&
    (forall i | 0 <= i < |out.payload.posts| :: Mapped(chosen[i], out.payload.posts[i]))
  }
  ghost predicate Contract(req: Request, s0: State, s1: State, out: Outcome, fx: Effects) {
    Requires(req, s0) && ReadOnly(s0, s1, fx) &&
    (if !HasKeyword(req.keyword) then
       out.InvalidKeyword? && fx.navigation == NoRoute && fx.scrollSteps == 0 && fx.harvests == []
     else if req.maxResults <= 0 then
       out.InvalidLimit? && fx.navigation == NoRoute && fx.scrollSteps == 0 && fx.harvests == []
     else
       fx.navigation == Go(Destination(req)) &&
       (if s1.observation.NoCards? then
          fx.scrollSteps == 0 && fx.harvests == [] &&
          (if !s1.observation.noCardsLoggedIn then EmptyReturn(req, out, true)
           else if s1.observation.noResultsText then EmptyReturn(req, out, false)
           else out.SelectorFailure?)
        else if !s1.observation.cardsLoggedIn then
          fx.scrollSteps == 0 && fx.harvests == [] && EmptyReturn(req, out, true)
        else
          fx.harvests == s1.observation.snapshots && |fx.harvests| == fx.scrollSteps + 1 &&
          (exists chosen: seq<RawPost> ::
             DistinctHarvest(Flatten(fx.harvests), chosen) &&
             (if |chosen| == 0 then out.SelectorFailure?
              else PostsReturn(req, out, chosen)))))
  }
}
