// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/amazon_com/add_product_to_cart/add_product_to_cart.py

module Contract_add_product_to_cart_d9358e1a {

  datatype Request = Request(productUrl: string, quantity: int)
  datatype PageStatus = Available | Unavailable | OptionsRequired | ChallengePage
  datatype PageData = PageData(pageAsin: string, pageTitle: string, pageStatus: PageStatus, addControl: bool, quantityControl: bool)
  datatype State = State(accountId: string, amazonProductUrls: set<string>, pages: map<string, PageData>, activeCart: map<(string, string), nat>, deliveryLocations: map<string, string>, subscriptions: set<(string, string)>, warranties: set<(string, string)>, services: set<(string, string)>, checkoutStarted: set<string>)
  datatype Result = Success(resultAsin: string, resultTitle: string, quantityAdded: int, cartQuantity: nat, added: bool) | ProductNotFoundError | ProductConfigurationRequiredError | AmazonChallengeError
  datatype Step = ViewedProduct(viewUrl: string, viewAsin: string, viewTitle: string) | ReadActiveCart(readAccount: string, readAsin: string, readQty: nat) | SelectedQuantity(selectedQty: int) | ClickedAddToCart(clickedAsin: string) | ClickedBuyNow | EnteredCheckout | EnrolledSubscription | AddedWarranty | AddedService | ChangedDeliveryLocation
  /* State and Step describe observable domain facts and effects, not browser selectors or a browser implementation. */
  ghost predicate Requires(req: Request, s: State) {
    req.quantity >= 1 && req.productUrl in s.amazonProductUrls && s.accountId != ""
  }
  ghost function CartQty(s: State, account: string, asin: string): nat {
    if (account, asin) in s.activeCart then s.activeCart[(account, asin)] else 0
  }
  ghost predicate NoForbidden(steps: seq<Step>) {
    forall i | 0 <= i < |steps| ::
      !steps[i].ClickedBuyNow? && !steps[i].EnteredCheckout? &&
      !steps[i].EnrolledSubscription? && !steps[i].AddedWarranty? &&
      !steps[i].AddedService? && !steps[i].ChangedDeliveryLocation?
  }
  ghost predicate ProtectedFrame(s: State, t: State) {
    s.deliveryLocations == t.deliveryLocations && s.subscriptions == t.subscriptions &&
    s.warranties == t.warranties && s.services == t.services &&
    s.checkoutStarted == t.checkoutStarted
  }
  ghost predicate CartFrameExcept(s: State, t: State, asin: string) {
    forall account: string, item: string | account != s.accountId || item != asin ::
      CartQty(s, account, item) == CartQty(t, account, item)
  }
  ghost predicate OrderedFlow(url: string, account: string, asin: string, title: string, baseline: nat, finalQty: nat, amount: int, hasQuantityControl: bool, steps: seq<Step>) {
    exists i, j, k, l, m | 0 <= i < j < k < l < m < |steps| ::
      steps[i] == ViewedProduct(url, asin, title) &&
      steps[j] == ReadActiveCart(account, asin, baseline) &&
      steps[k] == ViewedProduct(url, asin, title) &&
      steps[l] == ClickedAddToCart(asin) &&
      steps[m] == ReadActiveCart(account, asin, finalQty) &&
      (!hasQuantityControl ||
       (exists q | 0 <= q < |steps| && k < q < l :: steps[q] == SelectedQuantity(amount)))
  }
  ghost predicate SuccessCase(req: Request, s: State, t: State, out: Result, steps: seq<Step>, p: PageData) {
    out.Success? && p.pageStatus == Available && p.addControl &&
    p.pageAsin != "" && p.pageTitle != "" &&
    out.resultAsin == p.pageAsin && out.resultTitle == p.pageTitle &&
    out.quantityAdded == req.quantity && out.added &&
    out.cartQuantity == CartQty(t, s.accountId, p.pageAsin) &&
    CartQty(t, s.accountId, p.pageAsin) == CartQty(s, s.accountId, p.pageAsin) + req.quantity &&
    CartFrameExcept(s, t, p.pageAsin) &&
    OrderedFlow(req.productUrl, s.accountId, p.pageAsin, p.pageTitle,
                CartQty(s, s.accountId, p.pageAsin), out.cartQuantity, req.quantity, p.quantityControl, steps)
  }
  ghost predicate ErrorBase(s: State, t: State, steps: seq<Step>) {
    s.activeCart == t.activeCart &&
    (forall i | 0 <= i < |steps| :: !steps[i].ClickedAddToCart?)
  }
  ghost predicate Contract(req: Request, before: State, after: State, out: Result, steps: seq<Step>) {
    Requires(req, before) && before.accountId == after.accountId &&
    ProtectedFrame(before, after) && NoForbidden(steps) &&
    (if out.Success? then
       req.productUrl in before.pages &&
       SuccessCase(req, before, after, out, steps, before.pages[req.productUrl])
     else if out.ProductNotFoundError? then
       ErrorBase(before, after, steps) &&
       (!(req.productUrl in before.pages) ||
        (req.productUrl in before.pages &&
         (before.pages[req.productUrl].pageStatus == Unavailable ||
          (before.pages[req.productUrl].pageStatus == Available &&
           !before.pages[req.productUrl].addControl))))
     else if out.ProductConfigurationRequiredError? then
       ErrorBase(before, after, steps) && req.productUrl in before.pages &&
       before.pages[req.productUrl].pageStatus == OptionsRequired
     else
       ErrorBase(before, after, steps) && req.productUrl in before.pages &&
       before.pages[req.productUrl].pageStatus == ChallengePage)
  }
}
