// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/x_com/post_comments/post_comments.py

module Contract_post_comments_f5916623 {

  // Abstract DOM observations and account state; no browser implementation is modeled.
  datatype Opt<T> = Missing | Present(value: T)
  datatype PostCommentsRequest = PostCommentsRequest(postUrl: string, maxComments: int)
  datatype XComment = XComment(authorName: Opt<string>, authorHandle: Opt<string>, text: string, publishedAt: Opt<string>, likes: Opt<nat>, commentUrl: string)
  datatype PostCommentsResult = PostCommentsResult(postUrl: string, comments: seq<XComment>, loginRequired: bool)
  datatype Article = Article(ownId: Opt<string>, ownHandle: Opt<string>, ownText: string, authorName: Opt<string>, authorHandle: Opt<string>, publishedAt: Opt<string>, likes: Opt<nat>, ownReplyCount: Opt<nat>)
  datatype Grab = Grab(rows: seq<Article>)
  datatype BrowserState = BrowserState(pageId: string, accountId: string, remotePosts: map<string,string>, liked: set<string>, followed: set<string>, reposted: set<string>, currentUrl: string, grabs: seq<Grab>, articleSeen: bool, loggedIn: bool, longform: bool)
  datatype Effect = Navigate(url: string) | Scroll | Wait | ReadDom | Click | Like | Follow | Repost | OpenMenu
  datatype Position = Position(g: int, i: int)
  datatype Outcome = Returned(result: PostCommentsResult) | BadUrl | BadLimit | NoTweet(noTweetUrl: string, noTweetId: string) | UnsupportedArticle(articleUrl: string, articleId: string) | NoTarget(targetUrl: string, targetId: string) | UnrenderedReplies(repliesUrl: string, repliesId: string)
  ghost predicate Digit(c: char) { '0' <= c <= '9' }
  ghost predicate UrlIdentifies(url: string, handle: string, id: string) {
    |handle| > 0 && |id| > 0 &&
    (forall i: int | 0 <= i < |handle| :: handle[i] != '/' && handle[i] != '?' && handle[i] != '#') &&
    (forall i: int | 0 <= i < |id| :: Digit(id[i])) &&
    (exists tail: string :: url == "https://x.com/" + handle + "/status/" + id + tail && (|tail| == 0 || !Digit(tail[0])))
  }
  ghost predicate ValidUrl(url: string) { exists handle: string, id: string :: UrlIdentifies(url, handle, id) }
  ghost predicate Requires(req: PostCommentsRequest, before: BrowserState) { before.pageId != "" }
  ghost predicate ValidPos(s: BrowserState, p: Position) { 0 <= p.g < |s.grabs| && 0 <= p.i < |s.grabs[p.g].rows| }
  ghost predicate Before(p: Position, q: Position) { p.g < q.g || (p.g == q.g && p.i < q.i) }
  ghost predicate TargetAt(s: BrowserState, id: string, p: Position) { ValidPos(s, p) && s.grabs[p.g].rows[p.i].ownId == Present(id) }
  ghost predicate FirstTarget(s: BrowserState, id: string, p: Position) {
    TargetAt(s, id, p) && (forall q: Position | TargetAt(s, id, q) :: !Before(q, p))
  }
  ghost predicate Candidate(s: BrowserState, id: string, p: Position) {
    ValidPos(s, p) &&
    (exists j: int :: 0 <= j < p.i && s.grabs[p.g].rows[j].ownId == Present(id)) &&
    s.grabs[p.g].rows[p.i].ownId.Present? &&
    s.grabs[p.g].rows[p.i].ownId.value != id &&
    s.grabs[p.g].rows[p.i].ownHandle.Present? &&
    s.grabs[p.g].rows[p.i].ownText != ""
  }
  ghost predicate FirstCandidate(s: BrowserState, id: string, p: Position) {
    Candidate(s, id, p) &&
    (forall q: Position | Candidate(s, id, q) && Before(q, p) :: s.grabs[q.g].rows[q.i].ownId != s.grabs[p.g].rows[p.i].ownId)
  }
  ghost predicate CommentFrom(s: BrowserState, id: string, p: Position, c: XComment) {
    FirstCandidate(s, id, p) &&
    c == XComment(s.grabs[p.g].rows[p.i].authorName, s.grabs[p.g].rows[p.i].authorHandle,
                  s.grabs[p.g].rows[p.i].ownText, s.grabs[p.g].rows[p.i].publishedAt,
                  s.grabs[p.g].rows[p.i].likes,
                  "https://x.com/" + s.grabs[p.g].rows[p.i].ownHandle.value + "/status/" + s.grabs[p.g].rows[p.i].ownId.value)
  }
  ghost predicate OutputAt(s: BrowserState, id: string, cs: seq<XComment>, k: int, p: Position) {
    0 <= k < |cs| && CommentFrom(s, id, p, cs[k])
  }
  ghost predicate ValidList(s: BrowserState, id: string, cs: seq<XComment>, limit: int) {
    |cs| <= limit &&
    (forall k: int {:trigger cs[k]} | 0 <= k < |cs| :: exists p: Position :: OutputAt(s, id, cs, k, p)) &&
    (forall k: int, j: int {:trigger cs[k], cs[j]} | 0 <= k < j < |cs| ::
       exists p: Position, q: Position :: OutputAt(s, id, cs, k, p) && OutputAt(s, id, cs, j, q) && Before(p, q)) &&
    (forall p: Position | FirstCandidate(s, id, p) ::
       (exists k: int :: OutputAt(s, id, cs, k, p)) || |cs| == limit) &&
    (forall p: Position, q: Position | FirstCandidate(s, id, p) && FirstCandidate(s, id, q) && Before(p, q) &&
                                       (exists k: int :: OutputAt(s, id, cs, k, q)) :: exists k: int :: OutputAt(s, id, cs, k, p))
  }
  ghost predicate HasTarget(s: BrowserState, id: string) { exists p: Position :: TargetAt(s, id, p) }
  ghost predicate HasCandidate(s: BrowserState, id: string) { exists p: Position :: Candidate(s, id, p) }
  ghost predicate TargetCountZero(s: BrowserState, id: string) {
    exists p: Position :: FirstTarget(s, id, p) && s.grabs[p.g].rows[p.i].ownReplyCount == Present(0)
  }
  ghost predicate LoginResult(req: PostCommentsRequest, out: Outcome) {
    out == Returned(PostCommentsResult(req.postUrl, [], true))
  }
  ghost predicate GoodResult(s: BrowserState, req: PostCommentsRequest, id: string, out: Outcome) {
    out.Returned? && out.result.postUrl == req.postUrl && !out.result.loginRequired &&
    ValidList(s, id, out.result.comments, req.maxComments) &&
    (HasCandidate(s, id) || TargetCountZero(s, id))
  }
  ghost predicate ObservedOutcome(s: BrowserState, req: PostCommentsRequest, id: string, out: Outcome) {
    if !s.articleSeen then
      (if s.loggedIn then out == NoTweet(s.currentUrl, id) else LoginResult(req, out))
    else if !s.loggedIn then LoginResult(req, out)
    else if s.longform then out == UnsupportedArticle(s.currentUrl, id)
    else if !HasTarget(s, id) then out == NoTarget(s.currentUrl, id)
    else if !HasCandidate(s, id) && !TargetCountZero(s, id) then out == UnrenderedReplies(s.currentUrl, id)
    else GoodResult(s, req, id, out)
  }
  ghost predicate ReadOnlyEffects(effects: seq<Effect>) {
    (forall i: int | 0 <= i < |effects| :: effects[i].Navigate? || effects[i].Scroll? || effects[i].Wait? || effects[i].ReadDom?) &&
    |set i: int | 0 <= i < |effects| && effects[i].Scroll? :: i| <= 15
  }
  ghost predicate Frame(before: BrowserState, after: BrowserState) {
    before.pageId == after.pageId && before.accountId == after.accountId &&
    before.remotePosts == after.remotePosts && before.liked == after.liked &&
    before.followed == after.followed && before.reposted == after.reposted
  }
  ghost predicate Contract(req: PostCommentsRequest, before: BrowserState, after: BrowserState, out: Outcome, effects: seq<Effect>) {
    Requires(req, before) && Frame(before, after) && ReadOnlyEffects(effects) &&
    (if !ValidUrl(req.postUrl) then out == BadUrl && after == before && |effects| == 0
     else if req.maxComments <= 0 then out == BadLimit && after == before && |effects| == 0
     else (exists handle: string, id: string :: UrlIdentifies(req.postUrl, handle, id) &&
                                                (exists i: int :: 0 <= i < |effects| && effects[i] == Navigate(req.postUrl)) &&
                                                ObservedOutcome(after, req, id, out)))
  }
}
