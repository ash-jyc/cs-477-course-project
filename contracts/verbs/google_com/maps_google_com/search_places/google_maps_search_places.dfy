// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/maps_google_com/search_places/google_maps_search_places.py

module Contract_google_maps_search_places_15b3c9e8 {

  // Cards model displayed Maps data; browser timing and DOM parsing are outside this model.
  datatype Maybe<T> = Absent | Present(value: T)
  datatype SearchRequest = SearchRequest(rawQuery: string, rawNear: string, maxResults: int)
  datatype Place = Place(placeName: string, placeUrl: string, placeAddress: Maybe<string>, placeCategory: Maybe<string>, placeRating: Maybe<real>, placeReviewCount: Maybe<int>, placePrice: Maybe<string>, placeOpenNow: Maybe<bool>, placeHours: Maybe<string>, placeSnippet: Maybe<string>)
  datatype Card = Card(cardName: string, cardUrl: string, cardAddress: Maybe<string>, cardCategory: Maybe<string>, cardRating: Maybe<real>, cardReviewCount: Maybe<int>, cardPrice: Maybe<string>, cardOpenNow: Maybe<bool>, cardHours: Maybe<string>, cardSnippet: Maybe<string>)
  datatype AccountState = AccountState(savedLists: map<string, set<string>>, userRatings: map<string, real>, userReviews: map<string, seq<string>>, userEdits: map<string, string>)
  datatype State = State(profileId: string, account: AccountState, viewport: string)
  datatype Navigation = MapSearch(navProfile: string, endpoint: string, searchTerms: string, contextViewport: string)
  datatype Write = SaveToList(listId: string, savedUrl: string) | RatePlace(ratedUrl: string, stars: real) | ReviewPlace(reviewedUrl: string, reviewText: string) | EditPlace(editedUrl: string)
  datatype Effects = Effects(navigations: seq<Navigation>, writes: set<Write>)
  datatype Observation = Wall | ZeroResults | Rail(rankedCards: seq<Card>) | MissingRail
  datatype Failure = EmptyQuery | RailUnavailable | NoCards
  datatype SearchResult = SearchSuccess(resultQuery: string, places: seq<Place>, totalReturned: int, loginRequired: bool) | SearchFailure(reason: Failure)

  ghost function DefaultRequest(q: string): SearchRequest { SearchRequest(q, "", 10) }
  ghost predicate BlankChar(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate Trimmed(s: string, t: string) {
    exists lo: int, hi: int :: 0 <= lo <= hi <= |s| && t == s[lo..hi] &&
                               (forall i: int | 0 <= i < lo :: BlankChar(s[i])) &&
                               (forall i: int | hi <= i < |s| :: BlankChar(s[i])) &&
                               (|t| == 0 || (!BlankChar(t[0]) && !BlankChar(t[|t|-1])))
  }
  ghost predicate Requires(req: SearchRequest) {
    exists q: string :: Trimmed(req.rawQuery, q) && q != ""
  }
  ghost function Terms(q: string, n: string): string {
    q + (if n == "" then "" else " near " + n)
  }
  ghost function Limit(n: int): int { if n < 1 then 1 else n }
  ghost function ReadCard(c: Card): Place {
    Place(c.cardName, c.cardUrl, c.cardAddress, c.cardCategory, c.cardRating,
          c.cardReviewCount, c.cardPrice, c.cardOpenNow, c.cardHours, c.cardSnippet)
  }
  // The canonical host prefix is an inference from the search endpoint and place anchors.
  ghost predicate FullPlaceUrl(u: string) {
    |u| > |"https://www.google.com/maps/place/"| &&
    u[..|"https://www.google.com/maps/place/"|] == "https://www.google.com/maps/place/"
  }
  ghost predicate RankedPrefix(req: SearchRequest, cards: seq<Card>, ps: seq<Place>) {
    |ps| == (if |cards| < Limit(req.maxResults) then |cards| else Limit(req.maxResults)) &&
    |ps| <= |cards| &&
    (forall i: int | 0 <= i < |ps| && i < |cards| ::
       ps[i] == ReadCard(cards[i]) && FullPlaceUrl(ps[i].placeUrl))
  }
  ghost predicate Outcome(req: SearchRequest, obs: Observation, terms: string, res: SearchResult) {
    match obs
    case Wall => res == SearchSuccess(terms, [], 0, true)
    case ZeroResults => res == SearchSuccess(terms, [], 0, false)
    case MissingRail => res == SearchFailure(RailUnavailable)
    case Rail(cards) =>
      if |cards| == 0 then res == SearchFailure(NoCards)
      else exists ps: seq<Place> :: RankedPrefix(req, cards, ps) &&
                                    res == SearchSuccess(terms, ps, |ps|, false)
  }
  // The invalid-query branch is explicit; the search branch is conditional on Requires.
  ghost predicate Contract(req: SearchRequest, before: State, after: State,
                           res: SearchResult, effects: Effects, obs: Observation) {
    after.profileId == before.profileId && after.account == before.account &&
    effects.writes == {} &&
    (if !Requires(req) then
       res == SearchFailure(EmptyQuery) && effects.navigations == []
     else exists q: string, n: string ::
            Trimmed(req.rawQuery, q) && q != "" && Trimmed(req.rawNear, n) &&
            effects.navigations ==
            [MapSearch(before.profileId, "https://www.google.com/maps/search/",
                       Terms(q, n), before.viewport)] &&
            Outcome(req, obs, Terms(q, n), res))
  }
}
