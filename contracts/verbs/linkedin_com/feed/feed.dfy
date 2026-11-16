// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/linkedin_com/feed/feed.py

module Contract_feed_be2d8bf8 {

  // Cards are interpreted feed data; this does not prove that browser selectors find the right DOM nodes.
  datatype Maybe<T> = Absent | Present(value: T)
  datatype CardKind = PostCard | WidgetCard
  datatype BodyOrigin = Content | FollowerChrome | PromotedChrome
  datatype Card = Card(key: string, kind: CardKind, author: Maybe<string>, headline: Maybe<string>, profile: Maybe<string>, body: string, age: Maybe<string>, reactions: Maybe<int>, comments: Maybe<int>, reposts: Maybe<int>, promoted: bool, resharer: Maybe<string>, commentary: Maybe<string>, annotations: set<string>, bodyOrigin: BodyOrigin, urnUrl: Maybe<string>, copyUrl: string)
  datatype LinkedInPost = LinkedInPost(postUrl: Maybe<string>, cardType: string, authorName: Maybe<string>, authorHeadline: Maybe<string>, authorProfileUrl: Maybe<string>, text: string, postedAgo: Maybe<string>, reactionCount: Maybe<int>, commentCount: Maybe<int>, repostCount: Maybe<int>, isPromoted: bool, isReshare: bool, resharedBy: Maybe<string>, reshareCommentary: Maybe<string>)
  datatype Request = Request(maxPosts: int)
  datatype Failure = MissingSelector | EmptyFeed | MissingBodies | MissingAges | LeakedHeaders | MissingUrls
  datatype Result = Returned(posts: seq<LinkedInPost>, loginRequired: bool) | RaisedValueError | RaisedRuntimeError(cause: Failure)
  datatype SocialClick = FollowClick | LikeClick | CommentClick | ConnectClick | SendClick
  datatype State = State(accountId: string, cards: seq<Card>, social: map<string, int>, clipboard: Maybe<string>)
  datatype MenuAttempt = MenuAttempt(cardKey: string, menuOpened: bool, readUrn: bool, copied: bool, escapeAttempted: bool, resolved: Maybe<string>)
  datatype Effect = Effect(navigatedTo: Maybe<string>, workspaceScrolls: nat, rendered: seq<Card>, selected: seq<Card>, keptIndices: seq<nat>, menuIndices: seq<nat>, menus: map<string, MenuAttempt>, forbiddenClicks: seq<SocialClick>, otherClicks: seq<string>, permissionRequested: bool, loginMarker: bool, selectorSeen: bool)

  ghost predicate Requires(r: Request, b: State) {
    forall i: int, j: int ::
      0 <= i && i < |b.cards| && 0 <= j && j < |b.cards| && i < j ==> b.cards[i].key != b.cards[j].key
  }
  ghost function PostCount(cs: seq<Card>): nat
    decreases |cs|
  {
    if |cs| == 0 then 0 else PostCount(cs[..|cs|-1]) + (if cs[|cs|-1].kind == PostCard then 1 else 0)
  }
  ghost predicate SelectedPrefix(cs: seq<Card>, target: int, chosen: seq<Card>) {
    target > 0 && |chosen| <= |cs| && chosen == cs[..|chosen|] &&
    (if PostCount(cs) < target then chosen == cs
     else |chosen| > 0 && PostCount(chosen) == target && PostCount(chosen[..|chosen|-1]) < target)
  }
  ghost predicate Leaks(c: Card) {
    c.bodyOrigin != Content || c.body in c.annotations ||
    (c.author.Present? && c.body == c.author.value) ||
    (c.resharer.Present? && c.body == c.resharer.value) ||
    (c.headline.Present? && c.body == c.headline.value)
  }
  ghost predicate Usable(c: Card) { c.kind == WidgetCard || (c.body != "" && !Leaks(c)) }
  ghost predicate ValidKept(e: Effect) {
    (forall i: int :: 0 <= i && i < |e.keptIndices| ==>
                        e.keptIndices[i] < |e.selected| && Usable(e.selected[e.keptIndices[i]]) &&
                        (i == 0 || e.keptIndices[i-1] < e.keptIndices[i])) &&
    (forall j: int :: 0 <= j && j < |e.selected| && Usable(e.selected[j]) ==> j in e.keptIndices)
  }
  ghost predicate MenuValid(c: Card, m: MenuAttempt) {
    c.kind == PostCard && m.cardKey == c.key && m.escapeAttempted &&
    (m.copied ==> m.menuOpened && m.readUrn && c.urnUrl.Absent?) &&
    (m.resolved.Present? ==> m.menuOpened &&
                             ((m.readUrn && c.urnUrl.Present? && m.resolved == c.urnUrl) ||
                              (m.copied && |c.copyUrl| >= 4 && c.copyUrl[..4] == "http" && m.resolved == Present(c.copyUrl))))
  }
  ghost predicate ValidMenus(e: Effect) {
    (forall i: int :: 0 <= i && i < |e.menuIndices| ==>
                        e.menuIndices[i] < |e.selected| && Usable(e.selected[e.menuIndices[i]]) &&
                        e.selected[e.menuIndices[i]].kind == PostCard &&
                        (i == 0 || e.menuIndices[i-1] < e.menuIndices[i]) &&
                        e.selected[e.menuIndices[i]].key in e.menus &&
                        MenuValid(e.selected[e.menuIndices[i]], e.menus[e.selected[e.menuIndices[i]].key])) &&
    (forall j: int :: 0 <= j && j < |e.selected| ==>
                        ((Usable(e.selected[j]) && e.selected[j].kind == PostCard) <==> j in e.menuIndices)) &&
    (forall k: string :: k in e.menus ==>
                           exists i: int :: 0 <= i && i < |e.menuIndices| && e.menuIndices[i] < |e.selected| &&
                                            e.selected[e.menuIndices[i]].key == k)
  }
  ghost function UrlFor(c: Card, e: Effect): Maybe<string> {
    if c.kind == PostCard && c.key in e.menus then e.menus[c.key].resolved else Absent
  }
  ghost function PostOf(c: Card, url: Maybe<string>): LinkedInPost {
    if c.kind == WidgetCard then
      LinkedInPost(Absent, "widget", Absent, Absent, Absent, "", Absent, Absent, Absent, Absent, false, false, Absent, Absent)
    else
      LinkedInPost(url, "post", c.author, c.headline, c.profile, c.body, c.age, c.reactions, c.comments, c.reposts, c.promoted, c.resharer.Present?, c.resharer, if c.resharer.Present? then c.commentary else Absent)
  }
  ghost predicate CopyAt(e: Effect, i: int) {
    0 <= i && i < |e.menuIndices| && e.menuIndices[i] < |e.selected| &&
    e.selected[e.menuIndices[i]].key in e.menus && e.menus[e.selected[e.menuIndices[i]].key].copied
  }
  ghost predicate ClipboardFrame(b: State, a: State, e: Effect) {
    if (forall i: int :: 0 <= i && i < |e.menuIndices| ==> !CopyAt(e, i)) then a.clipboard == b.clipboard
    else (exists i: int :: 0 <= i && i < |e.menuIndices| && CopyAt(e, i) &&
                           (forall j: int :: 0 <= j && j < |e.menuIndices| && i < j ==> !CopyAt(e, j)) &&
                           a.clipboard == Present(e.selected[e.menuIndices[i]].copyUrl))
  }
  ghost predicate Frame(b: State, a: State, e: Effect) {
    a.accountId == b.accountId && a.cards == b.cards && a.social == b.social &&
    e.forbiddenClicks == [] && e.otherClicks == [] && ClipboardFrame(b, a, e)
  }
  ghost predicate NoHarvest(e: Effect) {
    e.workspaceScrolls == 0 && e.rendered == [] && e.selected == [] &&
    e.keptIndices == [] && e.menuIndices == [] && e.menus == map[]
  }
  ghost predicate NoMenus(e: Effect) { e.menuIndices == [] && e.menus == map[] }
  ghost predicate ValidHarvest(r: Request, b: State, e: Effect) {
    |e.rendered| <= |b.cards| && e.rendered == b.cards[..|e.rendered|] &&
    e.workspaceScrolls <= 6 && (PostCount(e.rendered) >= r.maxPosts || e.workspaceScrolls == 6) &&
    SelectedPrefix(e.rendered, r.maxPosts, e.selected)
  }
  ghost predicate NoBodies(e: Effect) {
    (exists i: int :: 0 <= i && i < |e.selected| && e.selected[i].kind == PostCard) &&
    (forall i: int :: 0 <= i && i < |e.selected| && e.selected[i].kind == PostCard ==> e.selected[i].body == "")
  }
  ghost predicate NoAges(e: Effect) {
    (exists i: int :: 0 <= i && i < |e.selected| && e.selected[i].kind == PostCard && e.selected[i].body != "" && !e.selected[i].promoted) &&
    (forall i: int :: 0 <= i && i < |e.selected| && e.selected[i].kind == PostCard && e.selected[i].body != "" && !e.selected[i].promoted ==> e.selected[i].age.Absent?)
  }
  ghost predicate AllLeaked(e: Effect) {
    (exists i: int :: 0 <= i && i < |e.selected| && e.selected[i].kind == PostCard && e.selected[i].body != "") &&
    (forall i: int :: 0 <= i && i < |e.selected| && e.selected[i].kind == PostCard && e.selected[i].body != "" ==> Leaks(e.selected[i]))
  }
  ghost predicate AnyResolved(e: Effect) {
    exists i: int :: 0 <= i && i < |e.menuIndices| && e.menuIndices[i] < |e.selected| &&
                     UrlFor(e.selected[e.menuIndices[i]], e).Present?
  }
  ghost predicate SuccessPosts(e: Effect, out: Result) {
    out.Returned? && !out.loginRequired && |out.posts| == |e.keptIndices| &&
    (forall i: int :: 0 <= i && i < |e.keptIndices| && e.keptIndices[i] < |e.selected| ==>
                        out.posts[i] == PostOf(e.selected[e.keptIndices[i]], UrlFor(e.selected[e.keptIndices[i]], e)))
  }
  ghost predicate Contract(r: Request, b: State, a: State, e: Effect, out: Result) {
    Requires(r, b) && Frame(b, a, e) &&
    (if r.maxPosts <= 0 then
       out == RaisedValueError && e.navigatedTo == Absent && !e.permissionRequested && NoHarvest(e)
     else e.navigatedTo == Present("https://www.linkedin.com/feed/") && e.permissionRequested &&
          (if !e.loginMarker then out == Returned([], true) && NoHarvest(e)
           else if !e.selectorSeen then out == RaisedRuntimeError(MissingSelector) && NoHarvest(e)
           else ValidHarvest(r, b, e) &&
                (if |e.selected| == 0 then out == RaisedRuntimeError(EmptyFeed) && NoMenus(e)
                 else if NoBodies(e) then out == RaisedRuntimeError(MissingBodies) && NoMenus(e)
                 else if NoAges(e) then out == RaisedRuntimeError(MissingAges) && NoMenus(e)
                 else if AllLeaked(e) then out == RaisedRuntimeError(LeakedHeaders) && NoMenus(e)
                 else ValidKept(e) && ValidMenus(e) &&
                      (if |e.menuIndices| > 0 && !AnyResolved(e) then out == RaisedRuntimeError(MissingUrls)
                       else SuccessPosts(e, out))))
    )
  }
}
