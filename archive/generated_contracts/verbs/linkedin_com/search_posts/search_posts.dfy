// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/linkedin_com/search_posts/search_posts.py

module Contract_search_posts_b65e6c6f {

  // Cards are abstract observations after extraction; DOM selectors and string parsing are outside this model.
  datatype Maybe<T> = Missing | Present(item: T)
  datatype CardKind = Genuine | Widget
  datatype UrlEvidence = NoUrl | MenuUrl(menuCard: string, menuValue: string) | ClipboardUrl(clipCard: string, clipValue: string)
  datatype Card = Card(cardId: string, slot: int, kind: CardKind, author: Maybe<string>, headline: Maybe<string>, profile: Maybe<string>, body: string, age: Maybe<string>, reactions: Maybe<int>, comments: Maybe<int>, reposts: Maybe<int>, promoted: bool, reshare: bool, resharedBy: Maybe<string>, commentary: Maybe<string>, annotationNames: set<string>, followerText: Maybe<string>, sponsorText: Maybe<string>, link: UrlEvidence)
  datatype Request = Request(keyword: string, maxResults: int)
  datatype LinkedInPost = LinkedInPost(postUrl: Maybe<string>, cardType: CardKind, authorName: Maybe<string>, authorHeadline: Maybe<string>, authorProfileUrl: Maybe<string>, text: string, postedAgo: Maybe<string>, reactionCount: Maybe<int>, commentCount: Maybe<int>, repostCount: Maybe<int>, isPromoted: bool, isReshare: bool, resharer: Maybe<string>, reshareCommentary: Maybe<string>)
  // Provenance is a ghost index into selected cards, absent from the Python result.
  datatype Result = Result(keyword: string, posts: seq<LinkedInPost>, loginRequired: bool, provenance: seq<int>)
  datatype Failure = MissingSelector | NoCandidates | NoBody | NoAge | AllHeaderLeaks | AllUrlsMissing
  datatype Outcome = Returned(result: Result) | InvalidInput | Raised(reason: Failure)
  datatype PageView = PageView(searchTerm: string, selectorSeen: bool, loggedIn: bool, scrollSteps: int, rendered: seq<Card>, selected: seq<Card>)
  datatype State = State(accountId: string, accountData: map<string, string>, page: PageView, clipboard: Maybe<string>)
  // Escape records an attempted key press, not proven menu closure.
  datatype Effect = Navigate(term: string) | Scroll | GrantClipboard | OpenMenu(openCard: string) | CopyLink(copyCard: string, copied: string) | Escape(escapeCard: string) | SocialClick | SignOut
  ghost predicate Requires(r: Request) { r.maxResults > 0 && exists i: int :: 0 <= i < |r.keyword| && r.keyword[i] > ' ' }
  ghost function PostCount(cs: seq<Card>): nat decreases |cs| { if |cs| == 0 then 0 else PostCount(cs[..|cs|-1]) + (if cs[|cs|-1].kind == Genuine then 1 else 0) }
  ghost function ScrollCount(es: seq<Effect>): nat decreases |es| { if |es| == 0 then 0 else ScrollCount(es[..|es|-1]) + (if es[|es|-1].Scroll? then 1 else 0) }
  ghost function Url(c: Card): Maybe<string> { if c.link.MenuUrl? then Present(c.link.menuValue) else if c.link.ClipboardUrl? then Present(c.link.clipValue) else Missing }
  ghost predicate HasBody(c: Card) { c.body != "" }
  // Exact equality approximates Python's whitespace, casefold, and possessive normalization.
  ghost predicate HeaderLeak(c: Card) { HasBody(c) && ((|c.body| <= 80 && ((c.author.Present? && c.body == c.author.item) || (c.resharedBy.Present? && c.body == c.resharedBy.item) || (c.headline.Present? && c.body == c.headline.item) || c.body in c.annotationNames)) || (c.followerText.Present? && c.body == c.followerText.item) || (c.sponsorText.Present? && c.body == c.sponsorText.item)) }
  ghost predicate Eligible(c: Card) { c.kind == Widget || (c.kind == Genuine && HasBody(c) && !HeaderLeak(c)) }
  ghost predicate WidgetShape(c: Card) { c.kind == Widget ==> c.body == "" && c.link.NoUrl? && c.author.Missing? && c.headline.Missing? && c.profile.Missing? && c.age.Missing? && c.reactions.Missing? && c.comments.Missing? && c.reposts.Missing? && !c.promoted && !c.reshare && c.resharedBy.Missing? && c.commentary.Missing? }
  ghost predicate AnyPost(cs: seq<Card>) { exists i: int :: 0 <= i < |cs| && cs[i].kind == Genuine }
  ghost predicate AnyBody(cs: seq<Card>) { exists i: int :: 0 <= i < |cs| && cs[i].kind == Genuine && HasBody(cs[i]) }
  ghost predicate AnyNonPromoted(cs: seq<Card>) { exists i: int :: 0 <= i < |cs| && cs[i].kind == Genuine && HasBody(cs[i]) && !cs[i].promoted }
  ghost predicate AnyAge(cs: seq<Card>) { exists i: int :: 0 <= i < |cs| && cs[i].kind == Genuine && HasBody(cs[i]) && !cs[i].promoted && cs[i].age.Present? }
  ghost predicate AnyCleanPost(cs: seq<Card>) { exists i: int :: 0 <= i < |cs| && cs[i].kind == Genuine && Eligible(cs[i]) }
  ghost predicate AnyUrl(cs: seq<Card>) { exists i: int :: 0 <= i < |cs| && cs[i].kind == Genuine && Eligible(cs[i]) && Url(cs[i]).Present? }
  ghost predicate CandidateBound(r: Request, p: PageView) {
    0 <= p.scrollSteps <= 6 &&
    (exists n: nat :: n <= |p.rendered| && p.selected == p.rendered[..n] && PostCount(p.selected) <= r.maxResults && (n == |p.rendered| || PostCount(p.selected) == r.maxResults)) &&
    (forall i: int | 0 <= i < |p.selected| :: PostCount(p.selected[..i]) < r.maxResults && p.selected[i].slot == i && WidgetShape(p.selected[i])) &&
    (forall i: int, j: int | 0 <= i < j < |p.selected| :: p.selected[i].cardId != p.selected[j].cardId)
  }
  ghost predicate Matches(p: LinkedInPost, c: Card) {
    p.postUrl == Url(c) && p.cardType == c.kind && p.authorName == c.author && p.authorHeadline == c.headline && p.authorProfileUrl == c.profile && p.text == c.body && p.postedAgo == c.age &&
    p.reactionCount == c.reactions && p.commentCount == c.comments && p.repostCount == c.reposts && p.isPromoted == c.promoted && p.isReshare == c.reshare && p.resharer == c.resharedBy && p.reshareCommentary == c.commentary
  }
  ghost predicate OrderedResult(r: Request, p: PageView, z: Result) {
    z.keyword == r.keyword && !z.loginRequired && |z.posts| == |z.provenance| &&
    (forall j: int | 0 <= j < |z.provenance| :: 0 <= z.provenance[j] < |p.selected| && Eligible(p.selected[z.provenance[j]]) && Matches(z.posts[j], p.selected[z.provenance[j]])) &&
    (forall i: int, j: int | 0 <= i < j < |z.provenance| :: z.provenance[i] < z.provenance[j]) &&
    (forall i: int | 0 <= i < |p.selected| :: Eligible(p.selected[i]) ==> i in z.provenance)
  }
  ghost predicate LoginResult(r: Request, z: Result) { z.keyword == r.keyword && z.loginRequired && |z.posts| == 0 && |z.provenance| == 0 }
  ghost predicate ClipboardFrame(b: State, a: State, es: seq<Effect>) {
    ((forall i: int | 0 <= i < |es| :: !es[i].CopyLink?) ==> a.clipboard == b.clipboard) &&
    (forall i: int | 0 <= i < |es| && es[i].CopyLink? && (forall j: int | i < j < |es| :: !es[j].CopyLink?) :: a.clipboard == Present(es[i].copied))
  }
  ghost predicate SafeEffects(r: Request, p: PageView, es: seq<Effect>) {
    ScrollCount(es) == p.scrollSteps && (exists i: int :: 0 <= i < |es| && es[i].Navigate? && es[i].term == r.keyword) &&
    (forall i: int | 0 <= i < |es| :: !es[i].SocialClick? && !es[i].SignOut? && (es[i].Navigate? ==> es[i].term == r.keyword)) &&
    (forall i: int, j: int | 0 <= i < j < |es| && es[i].Navigate? && es[j].Navigate? :: false) &&
    (forall i: int | 0 <= i < |es| && es[i].OpenMenu? :: p.loggedIn && (exists k: int :: 0 <= k < |p.selected| && p.selected[k].kind == Genuine && Eligible(p.selected[k]) && es[i].openCard == p.selected[k].cardId) && (exists j: int :: i < j < |es| && es[j].Escape? && es[j].escapeCard == es[i].openCard)) &&
    (forall i: int, j: int | 0 <= i < j < |es| && es[i].OpenMenu? && es[j].OpenMenu? :: es[i].openCard != es[j].openCard) &&
    (forall i: int | 0 <= i < |es| && es[i].CopyLink? :: exists j: int :: 0 <= j < i && es[j].OpenMenu? && es[j].openCard == es[i].copyCard) &&
    (forall i: int, j: int | 0 <= i < j < |es| && es[i].CopyLink? && es[j].CopyLink? :: es[i].copyCard != es[j].copyCard)
  }
  ghost predicate EvidenceLinked(p: PageView, es: seq<Effect>) {
    forall i: int | 0 <= i < |p.selected| && p.selected[i].kind == Genuine && Eligible(p.selected[i]) && Url(p.selected[i]).Present? ::
      (exists j: int :: 0 <= j < |es| && es[j].OpenMenu? && es[j].openCard == p.selected[i].cardId) &&
      ((p.selected[i].link.MenuUrl? && p.selected[i].link.menuCard == p.selected[i].cardId) ||
       (p.selected[i].link.ClipboardUrl? && p.selected[i].link.clipCard == p.selected[i].cardId &&
        (exists j: int :: 0 <= j < |es| && es[j].CopyLink? && es[j].copyCard == p.selected[i].cardId && es[j].copied == p.selected[i].link.clipValue)))
  }
  ghost predicate Expected(r: Request, p: PageView, o: Outcome) {
    if !p.selectorSeen then (if !p.loggedIn then o.Returned? && LoginResult(r, o.result) else o.Raised? && o.reason == MissingSelector)
    else if !p.loggedIn then o.Returned? && LoginResult(r, o.result)
    else if |p.selected| == 0 then o.Raised? && o.reason == NoCandidates
    else if AnyPost(p.selected) && !AnyBody(p.selected) then o.Raised? && o.reason == NoBody
    else if AnyNonPromoted(p.selected) && !AnyAge(p.selected) then o.Raised? && o.reason == NoAge
    else if AnyBody(p.selected) && !AnyCleanPost(p.selected) then o.Raised? && o.reason == AllHeaderLeaks
    else if AnyCleanPost(p.selected) && !AnyUrl(p.selected) then o.Raised? && o.reason == AllUrlsMissing
    else o.Returned? && OrderedResult(r, p, o.result)
  }
  ghost predicate Contract(r: Request, before: State, after: State, o: Outcome, effects: seq<Effect>) {
    if !Requires(r) then o.InvalidInput? && before == after && |effects| == 0
    else before.accountId == after.accountId && before.accountData == after.accountData && ClipboardFrame(before, after, effects) &&
         after.page.searchTerm == r.keyword && SafeEffects(r, after.page, effects) &&
         (if after.page.selectorSeen && after.page.loggedIn then CandidateBound(r, after.page) else after.page.scrollSteps == 0) &&
         EvidenceLinked(after.page, effects) && Expected(r, after.page, o)
  }
}
