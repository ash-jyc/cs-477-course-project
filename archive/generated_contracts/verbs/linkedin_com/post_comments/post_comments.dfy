// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/linkedin_com/post_comments/post_comments.py

module Contract_post_comments_945b1f5c {

  // WebUrl and PageView model parsed URLs and observed data, not Playwright or DOM execution.
  datatype Maybe<T> = Missing | Present(optValue: T)
  datatype WebUrl = WebUrl(uRaw: string, uScheme: string, uHost: string, uPath: string)
  datatype Request = Request(rUrl: WebUrl, rMax: nat)
  datatype CommentRow = CommentRow(cId: string, cParent: Maybe<string>, cText: string, cAuthor: Maybe<string>, cHeadline: Maybe<string>, cAge: Maybe<string>, cReactions: Maybe<nat>, cReplies: Maybe<nat>)
  datatype LinkedInComment = LinkedInComment(authorName: Maybe<string>, authorHeadline: Maybe<string>, text: string, postedAgo: Maybe<string>, reactions: Maybe<nat>, replies: Maybe<nat>)
  datatype Result = Result(oUrl: WebUrl, oComments: seq<LinkedInComment>, oLoginRequired: bool)
  datatype ErrorKind = GonePost | PostSelectorRot | CountSelectorRot | ZeroCountConflict | CommentSelectorRot
  datatype Outcome = Returned(oResult: Result) | Raised(oError: ErrorKind, oPage: WebUrl)
  datatype Effect = Navigated(eTarget: WebUrl, eLanding: WebUrl) | Scrolled(eWaitMs: nat, eTopCount: nat) | UserMutation(eAction: string)
  datatype PageView = PageView(vUrl: WebUrl, vPost: string, vAccount: string, vSignedIn: bool, vRendered: bool, vGone: bool, vCountButton: bool, vClaim: Maybe<nat>, vInitial: nat, vMounted: seq<CommentRow>)
  datatype State = State(sAccount: string, sPosts: map<string, seq<CommentRow>>, sResolvedPosts: map<string, string>, sView: PageView)
  ghost function EndsWith(s: string, suffix: string): bool { |s| >= |suffix| && s[|s| - |suffix|..] == suffix }
  ghost predicate LinkedInHost(host: string) { host == "linkedin.com" || EndsWith(host, ".linkedin.com") }
  ghost predicate Requires(req: Request) { req.rUrl.uRaw != "" && (req.rUrl.uScheme == "http" || req.rUrl.uScheme == "https") && (LinkedInHost(req.rUrl.uHost) || req.rUrl.uHost == "lnkd.in") && req.rMax > 0 }
  ghost predicate Top(row: CommentRow) { row.cParent.Missing? }
  ghost predicate Eligible(row: CommentRow) { Top(row) && row.cText != "" }
  ghost function TopCount(view: PageView): nat { |set i | 0 <= i < |view.vMounted| && Top(view.vMounted[i]) :: i| }
  ghost function AsComment(row: CommentRow): LinkedInComment { LinkedInComment(row.cAuthor, row.cHeadline, row.cText, row.cAge, row.cReactions, row.cReplies) }
  ghost predicate MountedFromPost(st: State, view: PageView) {
    view.vUrl.uRaw in st.sResolvedPosts && st.sResolvedPosts[view.vUrl.uRaw] == view.vPost &&
    view.vPost in st.sPosts &&
    (forall i | 0 <= i < |view.vMounted| :: view.vMounted[i] in st.sPosts[view.vPost]) &&
    (forall i, j | 0 <= i < j < |view.vMounted| :: view.vMounted[i].cId != view.vMounted[j].cId)
  }
  // The witness selects the first rMax eligible mounted rows in page order.
  ghost predicate Extracted(req: Request, view: PageView, comments: seq<LinkedInComment>) {
    exists indices: seq<nat> ::
      |indices| == |comments| && |indices| <= req.rMax &&
      (forall j | 0 <= j < |indices| ::
         indices[j] < |view.vMounted| && Eligible(view.vMounted[indices[j]]) &&
         comments[j] == AsComment(view.vMounted[indices[j]]) &&
         (j == 0 || indices[j-1] < indices[j])) &&
      (forall i | 0 <= i < |view.vMounted| && Eligible(view.vMounted[i]) ::
         i in indices || (|indices| == req.rMax && |indices| > 0 && indices[|indices|-1] < i))
  }
  ghost predicate EffectFrame(req: Request, before: State, after: State, effects: seq<Effect>) {
    before.sAccount == after.sAccount && before.sPosts == after.sPosts &&
    before.sResolvedPosts == after.sResolvedPosts && after.sView.vAccount == before.sAccount &&
    |effects| >= 1 && |effects| <= 11 && effects[0].Navigated? &&
    effects[0].eTarget == req.rUrl && effects[0].eLanding == after.sView.vUrl &&
    (forall j | 1 <= j < |effects| :: effects[j].Scrolled? && effects[j].eWaitMs == 1300)
  }
  ghost predicate ScrollUntil(req: Request, view: PageView, effects: seq<Effect>) {
    (view.vInitial >= req.rMax ==> |effects| == 1) &&
    (view.vInitial < req.rMax ==>
       (|effects| == 11 || (|effects| > 1 && effects[|effects|-1].Scrolled? && effects[|effects|-1].eTopCount >= req.rMax))) &&
    view.vInitial <= TopCount(view) &&
    (forall j {:trigger effects[j]} | 1 <= j < |effects| ::
       effects[j].Scrolled? &&
       (j == 1 ==> view.vInitial < req.rMax) &&
       (j > 1 ==> effects[j-1].Scrolled? && effects[j-1].eTopCount < req.rMax && effects[j-1].eTopCount <= effects[j].eTopCount) &&
       (j == |effects|-1 ==> effects[j].eTopCount == TopCount(view)))
  }
  ghost predicate Login(outcome: Outcome, req: Request) { outcome.Returned? && outcome.oResult == Result(req.rUrl, [], true) }
  ghost predicate Error(outcome: Outcome, kind: ErrorKind, view: PageView) { outcome.Raised? && outcome.oError == kind && outcome.oPage == view.vUrl }
  ghost predicate Success(outcome: Outcome, req: Request, before: State, view: PageView, effects: seq<Effect>) {
    outcome.Returned? && !outcome.oResult.oLoginRequired && outcome.oResult.oUrl == req.rUrl &&
    LinkedInHost(view.vUrl.uHost) && MountedFromPost(before, view) &&
    Extracted(req, view, outcome.oResult.oComments) && view.vClaim.Present? &&
    (view.vClaim.optValue == 0 ==> outcome.oResult.oComments == [] && |effects| == 1) &&
    (view.vClaim.optValue > 0 ==> outcome.oResult.oComments != [] && ScrollUntil(req, view, effects))
  }
  // Conditional on Requires; account and post framing also applies to errors.
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, effects: seq<Effect>) {
    Requires(req) && EffectFrame(req, before, after, effects) &&
    (if !after.sView.vRendered then
       if !after.sView.vSignedIn then Login(outcome, req) && |effects| == 1
       else if after.sView.vGone then Error(outcome, GonePost, after.sView) && |effects| == 1
       else Error(outcome, PostSelectorRot, after.sView) && |effects| == 1
     else if !after.sView.vSignedIn then Login(outcome, req) && |effects| == 1
     else if !after.sView.vCountButton || after.sView.vClaim.Missing? then
       Error(outcome, CountSelectorRot, after.sView) && |effects| == 1
     else if after.sView.vClaim.optValue == 0 then
       if TopCount(after.sView) > 0 then
         Error(outcome, ZeroCountConflict, after.sView) && |effects| == 1
       else Success(outcome, req, before, after.sView, effects)
     else if !(exists i | 0 <= i < |after.sView.vMounted| :: Eligible(after.sView.vMounted[i])) then
       Error(outcome, CommentSelectorRot, after.sView) && ScrollUntil(req, after.sView, effects)
     else Success(outcome, req, before, after.sView, effects))
  }
}
