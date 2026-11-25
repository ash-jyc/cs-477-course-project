// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/linkedin_com/post_detail/post_detail.py

module Contract_post_detail_da2c8a52 {

  // Abstract page data describes the resolved post; DOM selection and text parsing remain implementation details.
  datatype Option<T> = Absent | Present(value: T)
  datatype Url = Url(scheme: string, host: string, rest: string, raw: string)
  datatype Request = Request(url: Url)
  datatype CountButton = ButtonMissing | ButtonCount(amount: nat)
  datatype Post = Post(pAuthor: Option<string>, pHeadline: Option<string>, pProfile: Option<string>, pBody: string, pAge: Option<string>, pReactions: CountButton, pComments: CountButton, pReposts: CountButton, pPromoted: bool, pReshare: bool, pResharer: Option<string>, pCommentary: Option<string>, pHeaderTexts: set<string>)
  datatype Detail = Detail(dUrl: string, dCardType: string, dAuthor: Option<string>, dHeadline: Option<string>, dProfile: Option<string>, dText: string, dAge: Option<string>, dReactions: Option<nat>, dComments: Option<nat>, dReposts: Option<nat>, dPromoted: bool, dLoginRequired: bool, dReshare: bool, dResharer: Option<string>, dCommentary: Option<string>)
  datatype ErrorKind = InvalidUrl | GonePost | SelectorRot | NoBody | HeaderLeakError
  datatype Result = Returned(detail: Detail) | Raised(error: ErrorKind, atUrl: string)
  datatype Effect = Navigate(target: string) | ReadPage(readTarget: string) | Click(action: string)
  datatype State = State(accountId: string, resolved: map<string, string>, entries: map<string, Post>, visible: set<string>, gone: set<string>, signedIn: bool, pageUrl: string)

  ghost predicate LinkedInHost(h: string) {
    h == "linkedin.com" ||
    (|h| > |".linkedin.com"| && h[|h| - |".linkedin.com"|..] == ".linkedin.com")
  }

  ghost predicate ValidUrl(u: Url) {
    u.raw == u.scheme + "://" + u.host + u.rest &&
    (u.scheme == "http" || u.scheme == "https") &&
    (LinkedInHost(u.host) || u.host == "lnkd.in")
  }

  ghost predicate Requires(r: Request, before: State) {
    (forall key | key in before.visible :: key in before.entries) &&
    (ValidUrl(r.url) ==> r.url.raw in before.resolved)
  }

  ghost function CountValue(button: CountButton): Option<nat> {
    if button.ButtonMissing? then Absent else Present(button.amount)
  }

  ghost function BlankDetail(r: Request): Detail {
    Detail(r.url.raw, "", Absent, Absent, Absent, "", Absent, Absent, Absent, Absent, false, true, false, Absent, Absent)
  }

  ghost function PostDetail(r: Request, post: Post): Detail {
    Detail(r.url.raw, "post", post.pAuthor, post.pHeadline, post.pProfile, post.pBody, post.pAge, CountValue(post.pReactions), CountValue(post.pComments), CountValue(post.pReposts), post.pPromoted, false, post.pReshare, post.pResharer, post.pCommentary)
  }

  // Header texts are observed candidate header fragments. Exact matching is modeled; normalization is unresolved.
  ghost predicate LeakedHeader(post: Post) { post.pBody in post.pHeaderTexts }

  ghost predicate OutcomeRule(r: Request, before: State, key: string, outcome: Result) {
    if key !in before.visible then
      if !before.signedIn then outcome == Returned(BlankDetail(r))
      else if key in before.gone then outcome == Raised(GonePost, key)
      else outcome == Raised(SelectorRot, key)
    else if !before.signedIn then outcome == Returned(BlankDetail(r))
    else if key !in before.entries then false
    else if before.entries[key].pBody == "" then outcome == Raised(NoBody, key)
    else if LeakedHeader(before.entries[key]) then outcome == Raised(HeaderLeakError, key)
    else outcome == Returned(PostDetail(r, before.entries[key]))
  }

  ghost predicate ValidRun(r: Request, before: State, after: State, outcome: Result, effects: seq<Effect>) {
    r.url.raw in before.resolved &&
    after.accountId == before.accountId &&
    after.resolved == before.resolved &&
    after.entries == before.entries &&
    after.visible == before.visible &&
    after.gone == before.gone &&
    after.signedIn == before.signedIn &&
    after.pageUrl == before.resolved[r.url.raw] &&
    effects == [Navigate(r.url.raw), ReadPage(before.resolved[r.url.raw])] &&
    OutcomeRule(r, before, before.resolved[r.url.raw], outcome)
  }

  ghost predicate Contract(r: Request, before: State, after: State, outcome: Result, effects: seq<Effect>) {
    Requires(r, before) &&
    (if !ValidUrl(r.url) then
       after == before && effects == [] && outcome == Raised(InvalidUrl, r.url.raw)
     else ValidRun(r, before, after, outcome, effects))
  }
}
