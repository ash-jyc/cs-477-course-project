// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/reddit_com/post_comments/post_comments.py

module Contract_post_comments_7b0d13bf {

  // Request.target and Comment.post are ghost identities resolved from the URL and page.
  // Observation is an abstract account of DOM reads; it does not implement Playwright.
  datatype Maybe<T> = Missing | Present(item: T)
  datatype PostKey = PostKey(subreddit: string, postId: string)
  datatype Request = Request(postUrl: string, target: PostKey, maxComments: int, accountId: string)
  datatype Comment = Comment(post: PostKey, commentId: string, author: Maybe<string>, bodyText: string, score: Maybe<int>, createdAt: Maybe<string>, depth: int, permalink: Maybe<string>, parentId: Maybe<string>)
  datatype Reply = Reply(postUrl: string, comments: seq<Comment>, loginRequired: bool)
  datatype Result = Returned(reply: Reply) | BadRequest | PostGone(pageUrl: string, requestedUrl: string) | SelectorFailure(pageUrl: string, requestedUrl: string)
  datatype AccountView = SignedIn | LoginWall
  datatype Render = NoPostSelector | WrongPost | RequestedPost
  datatype PostBody = NoBody | BodyText(body: string) | RemovedPost | DeletedPost
  datatype Observation = Observation(target: PostKey, accountId: string, finalUrl: string, account: AccountView, render: Render, pageNotFound: bool, postBody: PostBody, ownCount: Maybe<int>, rowsAtZero: nat, discovered: seq<Comment>)
  datatype PageAction = Scroll(pixels: int) | Click(control: string) | VoteAction | SubmitAction | JoinAction | FollowAction
  datatype Effects = Effects(navigateTo: Maybe<string>, actions: seq<PageAction>, paceMs: seq<int>)
  datatype Authored = Authored(accountId: string, post: PostKey, body: string)
  datatype State = State(posts: map<PostKey, seq<Comment>>, votes: map<(string, PostKey), int>, authored: seq<Authored>, joined: set<(string, string)>, followed: set<(string, string)>)
  ghost predicate LetterOrDigit(c: char) { ('a' <= c <= 'z') || ('A' <= c <= 'Z') || ('0' <= c <= '9') }
  ghost predicate ValidKey(k: PostKey) {
    k.subreddit != "" && k.postId != "" &&
    (forall c | c in k.subreddit :: c != '/' && c != '?' && c != '#') &&
    (forall c | c in k.postId :: LetterOrDigit(c))
  }
  ghost function Base(scheme: string, k: PostKey): string { scheme + "://www.reddit.com/r/" + k.subreddit + "/comments/" + k.postId }
  ghost predicate HasBase(url: string, base: string) {
    url == base || (|url| > |base| && url[..|base|] == base &&
                    (url[|base|] == '/' || url[|base|] == '?' || url[|base|] == '#'))
  }
  ghost predicate Requires(req: Request) {
    req.maxComments > 0 && ValidKey(req.target) &&
    (HasBase(req.postUrl, Base("http", req.target)) || HasBase(req.postUrl, Base("https", req.target)))
  }
  ghost function Take(xs: seq<Comment>, n: int): seq<Comment> {
    if n <= 0 then [] else if n < |xs| then xs[..n] else xs
  }
  ghost predicate FilteredText(xs: seq<Comment>, got: seq<Comment>) {
    exists selected: seq<nat> ::
      |selected| == |got| &&
      (forall j | 0 <= j < |selected| ::
         selected[j] < |xs| && xs[selected[j]].bodyText != "" && got[j] == xs[selected[j]] &&
         (j == 0 || selected[j-1] < selected[j])) &&
      (forall i | 0 <= i < |xs| && xs[i].bodyText != "" :: i in selected)
  }
  ghost predicate HasText(xs: seq<Comment>) { exists i | 0 <= i < |xs| :: xs[i].bodyText != "" }
  ghost predicate HarvestShape(req: Request, before: State, obs: Observation) {
    req.target in before.posts &&
    (forall i | 0 <= i < |obs.discovered| ::
       obs.discovered[i].post == req.target && obs.discovered[i].commentId != "" &&
       obs.discovered[i].depth >= 0 && obs.discovered[i] in before.posts[req.target] &&
       (obs.discovered[i].depth == 0 ==> obs.discovered[i].parentId.Missing?)) &&
    (forall i, j | 0 <= i < j < |obs.discovered| ::
       obs.discovered[i].commentId != obs.discovered[j].commentId)
  }
  ghost predicate ReadOnly(before: State, after: State, eff: Effects) {
    before == after && |eff.actions| == |eff.paceMs| && |eff.actions| <= 20 &&
    (forall i | 0 <= i < |eff.actions| ::
       eff.actions[i].Scroll? && eff.actions[i].pixels > 0 && eff.paceMs[i] > 0)
  }
  ghost predicate LoginReturn(req: Request, outcome: Result) {
    outcome.Returned? && outcome.reply == Reply(req.postUrl, [], true)
  }
  ghost predicate EmptyReturn(req: Request, outcome: Result) {
    outcome.Returned? && outcome.reply == Reply(req.postUrl, [], false)
  }
  ghost predicate NormalReturn(req: Request, obs: Observation, outcome: Result) {
    outcome.Returned? && outcome.reply.postUrl == req.postUrl && !outcome.reply.loginRequired &&
    FilteredText(Take(obs.discovered, req.maxComments), outcome.reply.comments)
  }
  ghost predicate GoneBody(body: PostBody) { body.RemovedPost? || body.DeletedPost? }
  ghost predicate Contract(req: Request, before: State, after: State, obs: Observation, eff: Effects, outcome: Result) {
    ReadOnly(before, after, eff) &&
    (if !Requires(req) then
       outcome.BadRequest? && eff.navigateTo.Missing? && |eff.actions| == 0
     else
       obs.target == req.target && obs.accountId == req.accountId &&
       eff.navigateTo.Present? && eff.navigateTo.item == req.postUrl &&
       (if obs.account.LoginWall? then
          LoginReturn(req, outcome) && |eff.actions| == 0
        else if obs.render.NoPostSelector? && obs.pageNotFound then
          outcome == PostGone(obs.finalUrl, req.postUrl) && |eff.actions| == 0
        else if obs.render.RequestedPost? && GoneBody(obs.postBody) then
          outcome == PostGone(obs.finalUrl, req.postUrl) && |eff.actions| == 0
        else if !obs.render.RequestedPost? then
          outcome == SelectorFailure(obs.finalUrl, req.postUrl) && |eff.actions| == 0
        else if obs.ownCount.Present? && obs.ownCount.item == 0 then
          |eff.actions| == 0 &&
          (if obs.rowsAtZero == 0 then EmptyReturn(req, outcome)
           else outcome == SelectorFailure(obs.finalUrl, req.postUrl))
        else
          HarvestShape(req, before, obs) &&
          (if HasText(Take(obs.discovered, req.maxComments)) then NormalReturn(req, obs, outcome)
           else outcome == SelectorFailure(obs.finalUrl, req.postUrl))))
  }
}
