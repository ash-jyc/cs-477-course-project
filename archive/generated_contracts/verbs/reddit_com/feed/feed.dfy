// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/reddit_com/feed/feed.py

module Contract_feed_cc0c5b84 {

  // Snapshots contain extracted, normalized feed elements; browser and parsing mechanics are abstracted.
  datatype Maybe<T> = Absent | Present(value: T)
  datatype FeedRequest = FeedRequest(maxPosts: int)
  datatype FeedElement = FeedElement(postId: string, community: string, title: string, author: Maybe<string>, score: Maybe<int>, comments: Maybe<int>, created: Maybe<string>, kind: Maybe<string>, promoted: bool)
  datatype RedditPost = RedditPost(url: string, postId: string, title: string, author: Maybe<string>, subreddit: Maybe<string>, score: Maybe<int>, comments: Maybe<int>, created: Maybe<string>, kind: Maybe<string>, promoted: bool)
  datatype FeedResult = FeedResult(posts: seq<RedditPost>, loginRequired: bool)
  datatype Outcome = Returned(value: FeedResult) | InvalidMaxPosts | FeedRenderFailed | InvalidPostElements
  datatype Interaction = Upvote(targetId: string) | Downvote(targetId: string) | Comment(targetId: string, body: string) | Join(community: string) | Follow(account: string)
  datatype State = State(accountId: string, feed: seq<FeedElement>, interactions: seq<Interaction>)
  datatype ReadEffect = ReadEffect(navigations: seq<string>, scrolls: nat, snapshots: seq<seq<FeedElement>>, mutations: seq<Interaction>, selectorAppeared: bool, loggedIn: bool, selected: seq<int>)

  ghost predicate Requires(req: FeedRequest) { req.maxPosts > 0 }
  ghost predicate Eligible(e: FeedElement) {
    |e.postId| > 3 && e.postId[..3] == "t3_" && e.community != "" && e.title != ""
  }
  ghost function CanonicalUrl(e: FeedElement): string
    requires Eligible(e)
  { "https://www.reddit.com/r/" + e.community + "/comments/" + e.postId[3..] + "/" }
  ghost function PostFrom(e: FeedElement): RedditPost
    requires Eligible(e)
  { RedditPost(CanonicalUrl(e), e.postId, e.title, e.author, Present("r/" + e.community), e.score, e.comments, e.created, e.kind, e.promoted) }
  ghost function Flatten(snaps: seq<seq<FeedElement>>): seq<FeedElement>
    decreases |snaps|
  { if |snaps| == 0 then [] else snaps[0] + Flatten(snaps[1..]) }
  ghost function DistinctIds(xs: seq<FeedElement>): set<string> {
    set i | 0 <= i < |xs| && Eligible(xs[i]) :: xs[i].postId
  }
  ghost predicate First(xs: seq<FeedElement>, i: int)
    requires 0 <= i < |xs|
  { Eligible(xs[i]) && forall j | 0 <= j < i :: !Eligible(xs[j]) || xs[j].postId != xs[i].postId }
  ghost predicate Selection(target: int, xs: seq<FeedElement>, indices: seq<int>) {
    target > 0 && |indices| <= target &&
    (forall k | 0 <= k < |indices| :: 0 <= indices[k] < |xs| && First(xs, indices[k])) &&
    (forall k | 0 <= k && k + 1 < |indices| :: indices[k] < indices[k + 1]) &&
    (forall i | 0 <= i < |xs| && First(xs, i) ::
       (exists k | 0 <= k < |indices| :: indices[k] == i) ||
       (|indices| == target && forall k | 0 <= k < |indices| :: indices[k] < i))
  }
  ghost predicate ObservedFromFeed(snaps: seq<seq<FeedElement>>, feed: seq<FeedElement>) {
    forall t | 0 <= t < |snaps| ::
      forall i | 0 <= i < |snaps[t]| && Eligible(snaps[t][i]) ::
        exists j | 0 <= j < |feed| :: Eligible(feed[j]) && PostFrom(snaps[t][i]) == PostFrom(feed[j])
  }
  ghost predicate FeedOrder(posts: seq<RedditPost>, feed: seq<FeedElement>) {
    exists positions: seq<int> :: |positions| == |posts| &&
                                  (forall k | 0 <= k < |posts| ::
                                     0 <= positions[k] < |feed| && Eligible(feed[positions[k]]) && posts[k] == PostFrom(feed[positions[k]])) &&
                                  (forall k | 0 <= k && k + 1 < |positions| :: positions[k] < positions[k + 1])
  }
  ghost predicate Harvest(req: FeedRequest, before: State, eff: ReadEffect) {
    eff.scrolls <= 15 && |eff.snapshots| == eff.scrolls + 1 &&
    ObservedFromFeed(eff.snapshots, before.feed) &&
    Selection(req.maxPosts, Flatten(eff.snapshots), eff.selected) &&
    (forall t | 1 <= t < |eff.snapshots| ::
       |DistinctIds(Flatten(eff.snapshots[..t]))| < req.maxPosts) &&
    (|eff.selected| < req.maxPosts ==> eff.scrolls == 15)
  }
  ghost predicate Matches(posts: seq<RedditPost>, eff: ReadEffect) {
    var xs := Flatten(eff.snapshots);
    |posts| == |eff.selected| &&
    forall k | 0 <= k < |posts| && 0 <= k < |eff.selected| ::
      0 <= eff.selected[k] < |xs| && Eligible(xs[eff.selected[k]]) && posts[k] == PostFrom(xs[eff.selected[k]])
  }
  ghost predicate ReadOnlyFrame(before: State, after: State, eff: ReadEffect) {
    after.accountId == before.accountId && after.feed == before.feed &&
    after.interactions == before.interactions && eff.mutations == []
  }
  ghost predicate HomeNavigation(eff: ReadEffect) {
    exists i | 0 <= i < |eff.navigations| :: eff.navigations[i] == "https://www.reddit.com/"
  }
  // The valid-request branch is conditional on Requires; invalid input has its own error branch.
  ghost predicate Contract(req: FeedRequest, before: State, after: State, outcome: Outcome, eff: ReadEffect) {
    ReadOnlyFrame(before, after, eff) &&
    (if !Requires(req) then
       outcome.InvalidMaxPosts? && eff.navigations == [] && eff.scrolls == 0 &&
       eff.snapshots == [] && eff.selected == []
     else
       HomeNavigation(eff) &&
       (if !eff.selectorAppeared || !eff.loggedIn then
          eff.scrolls == 0 && eff.snapshots == [] && eff.selected == [] &&
          (if !eff.loggedIn then outcome.Returned? && outcome.value == FeedResult([], true)
           else outcome.FeedRenderFailed?)
        else
          Harvest(req, before, eff) &&
          (if |eff.selected| == 0 then outcome.InvalidPostElements?
           else outcome.Returned? && !outcome.value.loginRequired &&
                Matches(outcome.value.posts, eff) && FeedOrder(outcome.value.posts, before.feed))))
  }
}
