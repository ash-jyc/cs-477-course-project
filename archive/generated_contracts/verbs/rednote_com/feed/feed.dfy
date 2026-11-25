// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/rednote_com/feed/feed.py

module Contract_feed_35454dea {

  // Persisted account data is framed; browser navigation and observation are abstract effects.
  // Cards model extractable, first-seen feed cards; token validity is not inferred.
  datatype Maybe<T> = Absent | Given(item: T)
  datatype FeedRequest = FeedRequest(maxNotes: int)
  datatype Card = Card(cardHref: string, cardTitle: string, cardAuthor: Maybe<string>, cardLikes: Maybe<int>, cardCover: Maybe<string>)
  datatype FeedNote = FeedNote(noteTitle: string, noteAuthor: Maybe<string>, noteUrl: string, noteLikes: Maybe<int>, noteCover: Maybe<string>)
  datatype FeedResult = FeedResult(notes: seq<FeedNote>, loginRequired: bool)
  datatype FeedOutcome = Returned(feed: FeedResult) | InvalidRequest | NavigationFailure | FeedUnavailable | ExtractionFailure | UntokenedLink
  datatype State = State(accountId: string, storedContent: map<string, set<string>>)
  datatype Effect = Effect(visitedUrl: string, viewedAccount: string, navigated: bool, loginWall: bool, cardsPresent: bool, initialCount: nat, scrollCount: nat, candidates: seq<Card>, writes: set<string>)

  ghost function Prefix(s: string, p: string): bool { |s| >= |p| && s[0..|p|] == p }
  ghost predicate ContainsPart(s: string, part: string) {
    exists i: int {:trigger s[i..i + |part|]} ::
      0 <= i && i + |part| <= |s| && s[i..i + |part|] == part
  }
  ghost predicate NoteRoute(href: string) {
    ContainsPart(href, "/discovery/item/") || Prefix(href, "/explore/")
  }
  ghost predicate HasToken(href: string) { ContainsPart(href, "xsec_token=") }
  ghost function ResolveHref(href: string): string {
    if Prefix(href, "https://") || Prefix(href, "http://") then href
    else if Prefix(href, "//") then "https:" + href
    else if Prefix(href, "/") then "https://www.rednote.com" + href
    else "https://www.rednote.com/" + href
  }
  ghost function AsNote(c: Card): FeedNote {
    FeedNote(c.cardTitle, c.cardAuthor, ResolveHref(c.cardHref), c.cardLikes, c.cardCover)
  }
  ghost function Top(cards: seq<Card>, count: int): seq<Card> {
    if count <= 0 then [] else if count >= |cards| then cards else cards[0..count]
  }
  ghost predicate CandidateShape(cards: seq<Card>) {
    (forall i | 0 <= i < |cards| :: cards[i].cardTitle != "" && NoteRoute(cards[i].cardHref)) &&
    (forall i, j | 0 <= i < j < |cards| :: cards[i].cardHref != cards[j].cardHref)
  }
  ghost predicate AllTokened(cards: seq<Card>) {
    forall i | 0 <= i < |cards| :: HasToken(cards[i].cardHref)
  }
  ghost predicate NotesMatch(req: FeedRequest, eff: Effect, result: FeedResult) {
    |result.notes| == |Top(eff.candidates, req.maxNotes)| &&
    (forall i | 0 <= i < |result.notes| && i < |Top(eff.candidates, req.maxNotes)| ::
       result.notes[i] == AsNote(Top(eff.candidates, req.maxNotes)[i]))
  }
  ghost predicate Requires(req: FeedRequest, before: State) { req.maxNotes > 0 }
  ghost predicate Frame(before: State, after: State, eff: Effect) {
    before.accountId == after.accountId &&
    before.storedContent == after.storedContent && eff.writes == {}
  }
  ghost predicate EffectShape(req: FeedRequest, before: State, eff: Effect) {
    eff.visitedUrl == "https://www.rednote.com/" &&
    eff.viewedAccount == before.accountId &&
    eff.initialCount <= |eff.candidates| && CandidateShape(eff.candidates) &&
    ((!eff.navigated || eff.loginWall || !eff.cardsPresent) ==>
       eff.candidates == [] && eff.scrollCount == 0) &&
    ((eff.navigated && eff.cardsPresent && !eff.loginWall &&
      eff.initialCount < req.maxNotes) ==> eff.scrollCount > 0)
  }
  ghost predicate Contract(req: FeedRequest, before: State, after: State, out: FeedOutcome, eff: Effect) {
    Frame(before, after, eff) &&
    (if !Requires(req, before) then
       out.InvalidRequest? && eff.visitedUrl == "" && eff.scrollCount == 0
     else
       EffectShape(req, before, eff) &&
       (if !eff.navigated then out.NavigationFailure?
        else if eff.loginWall then
          out.Returned? && out.feed.loginRequired && out.feed.notes == []
        else if !eff.cardsPresent then out.FeedUnavailable?
        else if |eff.candidates| == 0 then out.ExtractionFailure?
        else if !AllTokened(Top(eff.candidates, req.maxNotes)) then out.UntokenedLink?
        else out.Returned? && !out.feed.loginRequired && NotesMatch(req, eff, out.feed)))
  }
}
