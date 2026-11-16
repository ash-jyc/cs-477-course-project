// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/x_com/post_detail/post_detail.py

module Contract_post_detail_6417622f {

  // Rows represent extracted own fields. Nested quote data is separate; DOM selector correctness is outside this model.
  datatype Maybe<T> = Missing | Present(value: T)
  datatype Metric = NoElement | LabelCount(count: nat)
  datatype QuotedPost = Quote(quoteId: string, quoteText: string, quoteAuthor: Maybe<string>)
  datatype PostRow = Row(ownId: Maybe<string>, ownHandle: Maybe<string>, ownText: string, ownAuthorName: Maybe<string>, ownAuthorHandle: Maybe<string>, ownPublishedAt: Maybe<string>, replyMetric: Metric, repostMetric: Metric, likeMetric: Metric, viewMetric: Metric, ownImageCount: nat, ownVideo: bool, quotes: seq<QuotedPost>)
  datatype PostDetailRequest = Request(postUrl: string)
  datatype PostDetailResult = Detail(postUrl: string, authorName: Maybe<string>, authorHandle: Maybe<string>, text: string, publishedAt: Maybe<string>, replies: Maybe<nat>, reposts: Maybe<nat>, likes: Maybe<nat>, views: Maybe<nat>, imageCount: Maybe<nat>, loginRequired: bool)
  datatype ErrorKind = BadUrl | NoTweetArticle | UnsupportedArticle | TargetAbsent | NoTextOrMedia
  datatype Result = Success(detail: PostDetailResult) | Failure(errorKind: ErrorKind, observedUrl: string, targetId: string)
  datatype Effect = Go(toUrl: string) | Inspect | Click | Like | Follow | Repost | OpenMenu
  datatype State = PageState(accountId: string, currentUrl: string, actionHistory: seq<Effect>, rows: seq<PostRow>, articleRendered: bool, signedIn: bool, longForm: bool)

  ghost predicate Digits(s: string) { |s| > 0 && forall i | 0 <= i < |s| :: '0' <= s[i] <= '9' }
  ghost predicate HandlePart(s: string) { |s| > 0 && forall i | 0 <= i < |s| :: s[i] != '/' && s[i] != '?' && s[i] != '#' }
  // A trailing suffix is accepted by the source's prefix regex; the digit run is maximal.
  ghost predicate PostUrlParts(url: string, handle: string, id: string) {
    HandlePart(handle) && Digits(id) &&
    exists suffix: string :: url == "https://x.com/" + handle + "/status/" + id + suffix &&
                             (|suffix| == 0 || !(('0' <= suffix[0]) && (suffix[0] <= '9')))
  }
  ghost predicate ValidUrl(url: string) { exists handle: string, id: string :: PostUrlParts(url, handle, id) }
  ghost predicate OwnId(row: PostRow, id: string) { row.ownId.Present? && row.ownId.value == id }
  ghost predicate FirstTarget(rows: seq<PostRow>, id: string, i: int) {
    0 <= i < |rows| && OwnId(rows[i], id) &&
    forall j | 0 <= j < i :: !OwnId(rows[j], id)
  }
  ghost predicate TargetExists(rows: seq<PostRow>, id: string) {
    exists i | 0 <= i < |rows| :: OwnId(rows[i], id)
  }
  ghost function MetricValue(m: Metric): Maybe<nat> {
    if m.NoElement? then Missing else Present(m.count)
  }
  ghost function Blank(url: string): PostDetailResult {
    Detail(url, Missing, Missing, "", Missing, Missing, Missing, Missing, Missing, Missing, true)
  }
  ghost function FromRow(url: string, row: PostRow): PostDetailResult {
    Detail(url, row.ownAuthorName, row.ownAuthorHandle, row.ownText, row.ownPublishedAt,
           MetricValue(row.replyMetric), MetricValue(row.repostMetric),
           MetricValue(row.likeMetric), MetricValue(row.viewMetric),
           Present(row.ownImageCount), false)
  }
  ghost predicate ReadOnly(req: PostDetailRequest, before: State, after: State, effects: seq<Effect>) {
    after.accountId == before.accountId && after.actionHistory == before.actionHistory &&
    (forall i | 0 <= i < |effects| :: effects[i].Go? || effects[i].Inspect?) &&
    (exists i | 0 <= i < |effects| :: effects[i].Go? && effects[i].toUrl == req.postUrl)
  }
  ghost predicate Requires(req: PostDetailRequest, before: State) { true }
  ghost predicate Contract(req: PostDetailRequest, before: State, after: State, result: Result, effects: seq<Effect>) {
    Requires(req, before) &&
    (if !ValidUrl(req.postUrl) then
       result == Failure(BadUrl, before.currentUrl, "") && after == before && |effects| == 0
     else
       ReadOnly(req, before, after, effects) &&
       (forall handle: string, id: string | PostUrlParts(req.postUrl, handle, id) ::
          if !after.articleRendered then
            (if !after.signedIn then result == Success(Blank(req.postUrl))
             else result == Failure(NoTweetArticle, after.currentUrl, id))
          else if !after.signedIn then result == Success(Blank(req.postUrl))
          else if after.longForm then result == Failure(UnsupportedArticle, after.currentUrl, id)
          else if !TargetExists(after.rows, id) then result == Failure(TargetAbsent, after.currentUrl, id)
          else forall i | FirstTarget(after.rows, id, i) ::
                 if after.rows[i].ownText == "" && after.rows[i].ownImageCount == 0 && !after.rows[i].ownVideo then
                   result == Failure(NoTextOrMedia, after.currentUrl, id)
                 else result == Success(FromRow(req.postUrl, after.rows[i]))))
  }
}
