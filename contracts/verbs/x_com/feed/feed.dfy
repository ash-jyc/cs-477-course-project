// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/x_com/feed/feed.py

module Contract_feed_a25698d9 {

  // Extractor observations are abstract: DOM behavior and marker reliability are unmodeled.
  datatype Maybe<T> = Missing | Present(item: T)
  datatype Request = Request(pageId: string, maxPosts: int)
  datatype XPost = XPost(postUrl: string, authorName: Maybe<string>, authorHandle: Maybe<string>, bodyText: string, publishedAt: Maybe<string>, replies: Maybe<int>, reposts: Maybe<int>, likes: Maybe<int>, views: Maybe<int>, imageCount: Maybe<int>)
  datatype RawPost = RawPost(postId: string, statusHandle: string, bodyText: string, authorName: Maybe<string>, authorHandle: Maybe<string>, publishedAt: Maybe<string>, replies: Maybe<int>, reposts: Maybe<int>, likes: Maybe<int>, views: Maybe<int>, imageCount: Maybe<int>)
  datatype FeedResult = FeedResult(posts: seq<XPost>, loginRequired: bool)
  datatype Outcome = Returned(feedResult: FeedResult) | InvalidMaxPosts | TimelineBroken
  datatype PageState = PageState(profileId: string, currentUrl: string)
  datatype AccountState = AccountState(feed: seq<RawPost>, likedPostIds: set<string>, followingIds: set<string>, repostedPostIds: set<string>)
  datatype State = State(pages: map<string, PageState>, accounts: map<string, AccountState>)
  datatype Operation = Navigate(targetPage: string, destination: string) | Scroll(scrollPage: string, distance: int) | Pause(milliseconds: int) | Click(clickedTarget: string) | Like(likedId: string) | Follow(followedId: string) | Repost(repostedId: string) | OpenMenu(menuTarget: string)
  datatype Effect = Effect(ops: seq<Operation>, scrollCount: int, articleAppeared: bool, accountMarkerPresent: bool, observed: seq<RawPost>, captureEnds: seq<int>, selectedPositions: seq<int>)

  ghost predicate Requires(req: Request, before: State) {
    req.pageId in before.pages && before.pages[req.pageId].profileId in before.accounts
  }

  ghost predicate Frame(req: Request, before: State, after: State) {
    req.pageId in before.pages && req.pageId in after.pages &&
    after.accounts == before.accounts && after.pages.Keys == before.pages.Keys &&
    after.pages[req.pageId].profileId == before.pages[req.pageId].profileId &&
    (forall p | p in before.pages && p != req.pageId :: after.pages[p] == before.pages[p])
  }

  ghost predicate ReadTrace(req: Request, eff: Effect) {
    0 <= eff.scrollCount <= 15 && |eff.ops| == 1 + 2 * eff.scrollCount &&
    eff.ops[0] == Navigate(req.pageId, "https://x.com/home") &&
    (forall j | 0 <= j < eff.scrollCount ::
       eff.ops[1 + 2 * j].Scroll? && eff.ops[1 + 2 * j].scrollPage == req.pageId &&
       eff.ops[1 + 2 * j].distance > 0 && eff.ops[2 + 2 * j].Pause? &&
       600 <= eff.ops[2 + 2 * j].milliseconds <= 1000)
  }

  ghost predicate ValidRaw(r: RawPost) {
    r.postId != "" && r.statusHandle != "" && r.bodyText != ""
  }

  ghost function ToPost(r: RawPost): XPost {
    XPost("https://x.com/" + r.statusHandle + "/status/" + r.postId,
          r.authorName, r.authorHandle, r.bodyText, r.publishedAt,
          r.replies, r.reposts, r.likes, r.views, r.imageCount)
  }

  ghost predicate FirstSeen(eff: Effect, i: int) {
    0 <= i < |eff.observed| &&
    (forall j | 0 <= j < i :: eff.observed[j].postId != eff.observed[i].postId)
  }

  ghost predicate Captures(eff: Effect) {
    0 <= eff.scrollCount && |eff.captureEnds| == eff.scrollCount + 1 &&
    |eff.captureEnds| > 0 &&
    (forall j | 0 <= j < |eff.captureEnds| ::
       0 <= eff.captureEnds[j] <= |eff.observed| &&
       (j == 0 || eff.captureEnds[j-1] <= eff.captureEnds[j])) &&
    eff.captureEnds[|eff.captureEnds|-1] == |eff.observed|
  }

  // Once the requested distinct post has appeared, no further scroll is allowed.
  ghost predicate StopAtTarget(req: Request, eff: Effect) {
    Captures(eff) && req.maxPosts > 0 &&
    (forall c | 0 <= c < eff.scrollCount ::
       |eff.selectedPositions| < req.maxPosts ||
       (req.maxPosts <= |eff.selectedPositions| &&
        eff.selectedPositions[req.maxPosts-1] >= eff.captureEnds[c]))
  }

  ghost predicate Harvest(req: Request, before: State, eff: Effect, result: FeedResult) {
    req.pageId in before.pages &&
    before.pages[req.pageId].profileId in before.accounts &&
    StopAtTarget(req, eff) &&
    (forall i | 0 <= i < |eff.observed| ::
       ValidRaw(eff.observed[i]) &&
       (exists j :: 0 <= j < |before.accounts[before.pages[req.pageId].profileId].feed| &&
                    before.accounts[before.pages[req.pageId].profileId].feed[j] == eff.observed[i])) &&
    |eff.selectedPositions| <= req.maxPosts &&
    |result.posts| == |eff.selectedPositions| &&
    (forall k | 0 <= k < |eff.selectedPositions| ::
       0 <= eff.selectedPositions[k] < |eff.observed| &&
       FirstSeen(eff, eff.selectedPositions[k]) &&
       (k == 0 || eff.selectedPositions[k-1] < eff.selectedPositions[k]) &&
       result.posts[k] == ToPost(eff.observed[eff.selectedPositions[k]])) &&
    (forall i | 0 <= i < |eff.observed| ::
       FirstSeen(eff, i) &&
       (|eff.selectedPositions| < req.maxPosts ||
        (|eff.selectedPositions| > 0 && i <= eff.selectedPositions[|eff.selectedPositions|-1]))
       ==> (exists k :: 0 <= k < |eff.selectedPositions| && eff.selectedPositions[k] == i)) &&
    (|eff.selectedPositions| == req.maxPosts || eff.scrollCount == 15)
  }

  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, eff: Effect) {
    Requires(req, before) &&
    (if req.maxPosts <= 0 then
       outcome.InvalidMaxPosts? && after == before && |eff.ops| == 0 &&
       eff.scrollCount == 0 && |eff.observed| == 0 && |eff.captureEnds| == 0
     else
       Frame(req, before, after) && ReadTrace(req, eff) &&
       (if !eff.accountMarkerPresent then
          outcome.Returned? && outcome.feedResult == FeedResult([], true) &&
          eff.scrollCount == 0 && |eff.observed| == 0 && |eff.captureEnds| == 0
        else if !eff.articleAppeared then
          outcome.TimelineBroken? && eff.scrollCount == 0 &&
          |eff.observed| == 0 && |eff.captureEnds| == 0
        else
          (if outcome.Returned? then
             !outcome.feedResult.loginRequired &&
             |outcome.feedResult.posts| > 0 &&
             Harvest(req, before, eff, outcome.feedResult)
           else
             outcome.TimelineBroken? && |eff.observed| == 0 &&
             Captures(eff) && eff.scrollCount == 15)))
  }
}
