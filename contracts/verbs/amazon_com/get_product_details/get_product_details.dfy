// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/amazon_com/get_product_details/get_product_details.py

module Contract_get_product_details_80e5e38b {

  // PageObservation abstracts the rendered page; it does not simulate browser selectors or timing.
  datatype OptionalText = Missing | Present(textValue: string)
  datatype Request = Request(productUrl: string)
  datatype ProductDetails = Details(asin: string, title: string, price: OptionalText, rating: OptionalText, ratingCount: OptionalText, availability: OptionalText, selectedOptions: map<string, string>, productUrl: string)
  datatype PageObservation = ProductShown(shownAsin: string, shownTitle: string, shownPrice: OptionalText, shownRating: OptionalText, shownRatingCount: OptionalText, shownAvailability: OptionalText, shownOptions: map<string, string>) | PageUnavailable | PageChallenge | NoProductTitle | PageOther
  datatype Result = Success(details: ProductDetails) | ProductNotFound | AmazonChallenge | OtherFailure

  // State is controlled product and account data; navigation is recorded in Effects.
  datatype State = SiteData(selectedByAsin: map<string, map<string, string>>, cart: map<string, nat>, lists: map<string, set<string>>, orders: seq<string>, subscriptions: set<string>, deliveryLocation: string)
  datatype Mutation = OptionChanged(optionAsin: string) | CartAdded(cartAsin: string) | ListAdded(listAsin: string) | Purchased(purchasedAsin: string) | Subscribed(subscribedAsin: string) | DeliveryChanged(destination: string)
  datatype Effects = InvocationEffects(openedUrl: string, renderedUrl: string, observed: PageObservation, mutations: set<Mutation>)

  ghost predicate Requires(req: Request, before: State) { req.productUrl != "" }
  ghost predicate OpenedRequestedUrl(req: Request, effects: Effects) { effects.openedUrl == req.productUrl }
  ghost predicate ReadOnly(before: State, after: State, effects: Effects) { before == after && effects.mutations == {} }

  ghost predicate SelectedConfiguration(d: ProductDetails, obs: PageObservation, renderedUrl: string) {
    obs.ProductShown? &&
    d.asin == obs.shownAsin && d.title == obs.shownTitle &&
    d.price == obs.shownPrice && d.rating == obs.shownRating &&
    d.ratingCount == obs.shownRatingCount &&
    d.availability == obs.shownAvailability &&
    d.selectedOptions == obs.shownOptions &&
    d.productUrl == (if obs.shownAsin != "" then "https://www.amazon.com/dp/" + obs.shownAsin else renderedUrl)
  }

  ghost predicate ClassifiesOutcome(result: Result, effects: Effects) {
    (effects.observed.ProductShown? ==>
       result.Success? && SelectedConfiguration(result.details, effects.observed, effects.renderedUrl)) &&
    (effects.observed.PageUnavailable? ==> result.ProductNotFound?) &&
    (effects.observed.PageChallenge? ==> result.AmazonChallenge?) &&
    (effects.observed.NoProductTitle? ==> result.ProductNotFound?) &&
    (effects.observed.PageOther? ==> result.OtherFailure?)
  }

  // Contract includes Requires; read-only holds on every success and error branch.
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effects: Effects) {
    Requires(req, before) && OpenedRequestedUrl(req, effects) &&
    ReadOnly(before, after, effects) && ClassifiesOutcome(result, effects)
  }
}
