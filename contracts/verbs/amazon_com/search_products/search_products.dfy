// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/amazon_com/search_products/search_products.py

module Contract_search_products_cfed96ed {

  // Abstract view: cards are the result cards reachable through Next links, in display order.
  // Browser rendering and challenge recognition are observations supplied at this boundary.
  datatype OptionalText = Absent | Text(value: string)
  datatype SearchRequest = RequestData(pageId: string, query: string, maxResults: int)
  datatype Card = CardData(asin: string, title: string, price: OptionalText, rating: OptionalText, ratingCount: OptionalText, sponsored: bool)
  datatype Product = ProductData(asin: string, title: string, price: OptionalText, rating: OptionalText, ratingCount: OptionalText, productUrl: string, isSponsored: bool)
  datatype SearchResult = ResultData(query: string, products: seq<Product>, totalReturned: int, truncated: bool)
  datatype Outcome = Succeeded(found: SearchResult) | Challenged | OtherFailure(message: string)
  datatype SearchView = ViewData(cards: seq<Card>, pageEnds: seq<int>, homeChallenge: bool, challengePage: int)
  datatype CommerceState = CommerceData(carts: map<string, set<string>>, lists: map<string, set<string>>, deliveryLocations: map<string, string>)
  datatype Effect = EffectData(pageId: string, openedHome: bool, submittedQuery: string, visitedPages: int, openedResultUrls: seq<string>, cartAdds: seq<string>, listAdds: seq<string>, deliveryChanges: seq<string>)

  ghost function DefaultLimit(): int { 20 }
  ghost function CanonicalUrl(asin: string): string { "https://www.amazon.com/dp/" + asin }

  ghost predicate WellFormedView(v: SearchView) {
    |v.pageEnds| > 0 && -1 <= v.challengePage < |v.pageEnds| &&
    v.pageEnds[|v.pageEnds| - 1] == |v.cards| &&
    (forall i | 0 <= i < |v.pageEnds| ::
       0 <= v.pageEnds[i] <= |v.cards| &&
       (i == 0 || v.pageEnds[i - 1] <= v.pageEnds[i]))
  }

  // Positive limits are an inferred input domain; nonpositive behavior is unresolved.
  ghost predicate Requires(req: SearchRequest, before: CommerceState, view: SearchView) {
    req.maxResults > 0 && WellFormedView(view)
  }

  ghost predicate ProductMatches(product: Product, card: Card) {
    product.asin == card.asin && product.title == card.title &&
    product.price == card.price && product.rating == card.rating &&
    product.ratingCount == card.ratingCount &&
    product.productUrl == CanonicalUrl(card.asin) &&
    product.isSponsored == card.sponsored
  }

  ghost predicate PlannedPages(view: SearchView, limit: int, visited: int) {
    1 <= visited <= |view.pageEnds| &&
    (visited == |view.pageEnds| || view.pageEnds[visited - 1] >= limit) &&
    (forall p | 0 <= p < visited - 1 :: view.pageEnds[p] < limit)
  }

  ghost predicate ChallengeReached(view: SearchView, effect: Effect) {
    view.homeChallenge || 0 <= view.challengePage < effect.visitedPages
  }

  ghost predicate ChallengeVisit(view: SearchView, limit: int, effect: Effect) {
    if view.homeChallenge then effect.visitedPages == 0
    else 0 <= view.challengePage < |view.pageEnds| &&
         effect.visitedPages == view.challengePage + 1 &&
         (forall p | 0 <= p < view.challengePage :: view.pageEnds[p] < limit)
  }

  ghost predicate SearchStarted(req: SearchRequest, effect: Effect) {
    effect.openedHome && effect.submittedQuery == req.query
  }

  ghost predicate SuccessShape(req: SearchRequest, view: SearchView, result: SearchResult) {
    result.query == req.query &&
    |result.products| <= req.maxResults &&
    |result.products| <= |view.cards| &&
    (|result.products| == req.maxResults || |result.products| == |view.cards|) &&
    result.totalReturned == |result.products| &&
    result.truncated == (|view.cards| > |result.products|) &&
    (forall i | 0 <= i < |result.products| ::
       ProductMatches(result.products[i], view.cards[i]))
  }

  // CommerceState covers persistent account data; navigation is recorded in Effect.
  ghost predicate NoCommerceMutation(before: CommerceState, after: CommerceState, effect: Effect) {
    before == after && effect.openedResultUrls == [] &&
    effect.cartAdds == [] && effect.listAdds == [] &&
    effect.deliveryChanges == []
  }

  ghost predicate Contract(req: SearchRequest, before: CommerceState, after: CommerceState, view: SearchView, outcome: Outcome, effect: Effect) {
    Requires(req, before, view) && effect.pageId == req.pageId &&
    0 <= effect.visitedPages <= |view.pageEnds| &&
    NoCommerceMutation(before, after, effect) &&
    (if outcome.Succeeded? then
       SearchStarted(req, effect) &&
       PlannedPages(view, req.maxResults, effect.visitedPages) &&
       !ChallengeReached(view, effect) &&
       SuccessShape(req, view, outcome.found)
     else if outcome.Challenged? then
       effect.openedHome && ChallengeVisit(view, req.maxResults, effect) &&
       ChallengeReached(view, effect)
     else !ChallengeReached(view, effect))
  }
}
