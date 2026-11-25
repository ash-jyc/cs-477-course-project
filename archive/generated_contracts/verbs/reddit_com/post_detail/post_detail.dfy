// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/reddit_com/post_detail/post_detail.py

module Contract_post_detail_b68dfa5c {

  // PostRecord contains values read from a rendered element after optional numeric parsing.
  // PageView is an abstract completed browser observation, not a browser implementation.
  datatype Maybe<T> = Missing | Present(value: T)
  datatype Request = Request(postUrl: string)
  datatype PostRecord = PostRecord(recordId: string, recordTitle: string, recordAuthor: Maybe<string>, recordSubreddit: Maybe<string>, recordBody: Maybe<string>, recordScore: Maybe<int>, recordComments: Maybe<int>, recordCreated: Maybe<string>, recordType: Maybe<string>, recordRatio: Maybe<real>, recordPromoted: bool)
  datatype DetailResult = DetailResult(resultUrl: string, resultId: string, resultTitle: string, resultAuthor: Maybe<string>, resultSubreddit: Maybe<string>, resultBody: Maybe<string>, resultScore: Maybe<int>, resultComments: Maybe<int>, resultCreated: Maybe<string>, resultType: Maybe<string>, resultRatio: Maybe<real>, resultPromoted: bool, loginRequired: bool)
  datatype AccountData = AccountData(votes: map<string, int>, comments: seq<string>, joined: set<string>, followed: set<string>)
  datatype State = State(accounts: map<string, AccountData>)
  datatype Interaction = Upvote(target: string) | Downvote(target: string) | CommentOn(target: string) | JoinCommunity(community: string) | FollowUser(userName: string)
  datatype PageView = PageView(pageUrl: string, signedIn: bool, postElementAppeared: bool, pageNotFound: bool, rendered: seq<PostRecord>)
  datatype Effects = Effects(navigationTarget: Maybe<string>, view: PageView, interactions: seq<Interaction>)
  datatype Outcome = Found(detail: DetailResult) | LoginWall(blankDetail: DetailResult) | PostGone(gonePage: string, goneMessage: string) | RenderFailure(renderPage: string, renderMessage: string) | RejectedUrl(invalidMessage: string)

  ghost predicate AlphaNumeric(c: char) { ('0' <= c && c <= '9') || ('A' <= c && c <= 'Z') || ('a' <= c && c <= 'z') }
  ghost predicate UrlTargets(url: string, id: string) {
    exists scheme: string, sub: string, suffix: string ::
      (scheme == "http://" || scheme == "https://") &&
      |sub| > 0 && (forall i | 0 <= i < |sub| :: sub[i] != '/' && sub[i] != '?' && sub[i] != '#') &&
      |id| > 0 && (forall i | 0 <= i < |id| :: AlphaNumeric(id[i])) &&
      (suffix == "" || (|suffix| > 0 && (suffix[0] == '/' || suffix[0] == '?' || suffix[0] == '#'))) &&
      url == scheme + "www.reddit.com/r/" + sub + "/comments/" + id + suffix
  }
  ghost predicate Requires(req: Request) { exists id: string :: UrlTargets(req.postUrl, id) }
  ghost predicate InvalidUrl(req: Request, out: Outcome, fx: Effects) {
    !Requires(req) && out.RejectedUrl? && fx.navigationTarget == Missing
  }
  ghost predicate CaseEqual(a: string, b: string) {
    |a| == |b| && (forall i | 0 <= i < |a| ::
                     a[i] == b[i] ||
                     ('A' <= a[i] && a[i] <= 'Z' && 'a' <= b[i] && b[i] <= 'z' && (a[i] as int) + 32 == (b[i] as int)) ||
                     ('a' <= a[i] && a[i] <= 'z' && 'A' <= b[i] && b[i] <= 'Z' && (b[i] as int) + 32 == (a[i] as int)))
  }
  ghost predicate Contains(haystack: string, needle: string) {
    exists i: int {:trigger haystack[i..i + |needle|]} ::
      0 <= i && i + |needle| <= |haystack| && haystack[i..i + |needle|] == needle
  }
  ghost predicate GoneBody(body: Maybe<string>) {
    body.Present? && (CaseEqual(body.value, "[removed]") || CaseEqual(body.value, "[deleted]"))
  }
  ghost function DisplaySubreddit(name: Maybe<string>): Maybe<string> {
    match name
    case Missing => Missing
    case Present(v) => Present("r/" + v)
  }
  ghost function FullResult(req: Request, p: PostRecord): DetailResult {
    DetailResult(req.postUrl, p.recordId, p.recordTitle, p.recordAuthor, DisplaySubreddit(p.recordSubreddit), p.recordBody, p.recordScore, p.recordComments, p.recordCreated, p.recordType, p.recordRatio, p.recordPromoted, false)
  }
  ghost function BlankResult(req: Request): DetailResult {
    DetailResult(req.postUrl, "", "", Missing, Missing, Missing, Missing, Missing, Missing, Missing, Missing, false, true)
  }
  ghost predicate FirstMatching(v: PageView, id: string, p: PostRecord) {
    exists i: int :: 0 <= i < |v.rendered| && p == v.rendered[i] &&
                     CaseEqual(p.recordId, "t3_" + id) &&
                     (forall j | 0 <= j < i :: !CaseEqual(v.rendered[j].recordId, "t3_" + id))
  }
  ghost predicate HasMatch(v: PageView, id: string) { exists p: PostRecord :: FirstMatching(v, id, p) }
  ghost predicate GoneDiagnostic(req: Request, v: PageView, out: Outcome) {
    out.PostGone? && out.gonePage == v.pageUrl && Contains(out.goneMessage, v.pageUrl) &&
    Contains(out.goneMessage, req.postUrl) && Contains(out.goneMessage, "gone") &&
    Contains(out.goneMessage, "NOT selector rot")
  }
  ghost predicate RenderDiagnostic(req: Request, v: PageView, out: Outcome) {
    out.RenderFailure? && out.renderPage == v.pageUrl && Contains(out.renderMessage, v.pageUrl) &&
    Contains(out.renderMessage, req.postUrl) && Contains(out.renderMessage, "Selectors likely rotted")
  }
  ghost predicate ObservedContract(req: Request, v: PageView, id: string, out: Outcome) {
    if !v.postElementAppeared then
      if !v.signedIn then out.LoginWall? && out.blankDetail == BlankResult(req)
      else if v.pageNotFound then GoneDiagnostic(req, v, out)
      else RenderDiagnostic(req, v, out)
    else if !v.signedIn then out.LoginWall? && out.blankDetail == BlankResult(req)
    else if !HasMatch(v, id) then RenderDiagnostic(req, v, out)
    else exists p: PostRecord :: FirstMatching(v, id, p) &&
                                 (if p.recordTitle == "" then RenderDiagnostic(req, v, out)
                                  else if GoneBody(p.recordBody) then GoneDiagnostic(req, v, out)
                                  else out.Found? && out.detail == FullResult(req, p))
  }
  // State and interaction effects describe this invocation; navigation is permitted.
  ghost predicate Contract(req: Request, before: State, after: State, out: Outcome, fx: Effects) {
    after == before && fx.interactions == [] &&
    (if Requires(req) then
       fx.navigationTarget == Present(req.postUrl) &&
       (exists id: string :: UrlTargets(req.postUrl, id) && ObservedContract(req, fx.view, id, out))
     else InvalidUrl(req, out, fx))
  }
}
