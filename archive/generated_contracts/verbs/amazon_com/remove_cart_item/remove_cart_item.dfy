// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/amazon_com/remove_cart_item/remove_cart_item.py

module Contract_remove_cart_item_5c543b11 {

  // Abstract cart state and observations for the account bound to the signed-in page.
  // Browser selectors and timing are implementation details, not cart semantics.
  datatype CartRow = CartRow(rowId: string, asin: string, visibleTitle: string)
  datatype AccountCart = AccountCart(active: seq<CartRow>, saved: seq<CartRow>, recommendations: seq<string>, checkoutVisits: nat)
  datatype State = State(accounts: map<string, AccountCart>)
  datatype Request = Request(requestedTitle: string)
  datatype Result = Result(reportedTitle: string, removed: bool)
  datatype Outcome = Completed(value: Result) | CartItemAmbiguous | RuntimeFailure
  datatype Action = CartOpened(openAccount: string, openUrl: string)
                  | ActiveRowsObserved(rowsAccount: string)
                  | DeleteClicked(deleteAccount: string, deleteIndex: nat, deleteAsin: string)
                  | DialogObserved(dialogAccount: string, dialogTitle: string)
                  | DialogConfirmed(confirmAccount: string, confirmedTitle: string)
                  | CartUpdateObserved(updateAccount: string)
                  | CheckoutStarted(checkoutAccount: string)
                  | RecommendationAdded(recAccount: string)
                  | SavedChanged(savedAccount: string)

  ghost function CartUrl(): string { "https://www.amazon.com/gp/cart/view.html" }

  ghost predicate Requires(req: Request, before: State, acct: string) {
    acct in before.accounts
  }

  ghost predicate MatchAt(xs: seq<CartRow>, title: string, i: int) {
    0 <= i < |xs| && xs[i].visibleTitle == title
  }

  ghost predicate NoMatch(xs: seq<CartRow>, title: string) {
    forall i | 0 <= i < |xs| :: xs[i].visibleTitle != title
  }

  ghost predicate UniqueMatch(xs: seq<CartRow>, title: string, i: int) {
    MatchAt(xs, title, i) &&
    (forall j | 0 <= j < |xs| && j != i :: xs[j].visibleTitle != title)
  }

  ghost predicate AmbiguousMatch(xs: seq<CartRow>, title: string) {
    exists i: int, j: int | 0 <= i < |xs| && 0 <= j < |xs| && i != j ::
      xs[i].visibleTitle == title && xs[j].visibleTitle == title
  }

  ghost predicate Frame(before: State, after: State, acct: string)
    requires acct in before.accounts && acct in after.accounts
  {
    (forall other | other in before.accounts && other != acct ::
       other in after.accounts && after.accounts[other] == before.accounts[other]) &&
    (forall other | other in after.accounts :: other in before.accounts) &&
    after.accounts[acct].saved == before.accounts[acct].saved &&
    after.accounts[acct].recommendations == before.accounts[acct].recommendations &&
    after.accounts[acct].checkoutVisits == before.accounts[acct].checkoutVisits
  }

  ghost predicate AllowedCart(req: Request, before: State, after: State, acct: string)
    requires acct in before.accounts && acct in after.accounts
  {
    after.accounts[acct].active == before.accounts[acct].active ||
    (exists i: int | 0 <= i < |before.accounts[acct].active| &&
                     UniqueMatch(before.accounts[acct].active, req.requestedTitle, i) ::
       after.accounts[acct].active ==
       before.accounts[acct].active[..i] + before.accounts[acct].active[i+1..])
  }

  ghost predicate AllowedEffects(req: Request, before: State, acct: string, events: seq<Action>)
    requires acct in before.accounts
  {
    forall k | 0 <= k < |events| ::
      (events[k].CartOpened? && events[k] == CartOpened(acct, CartUrl())) ||
      (events[k].ActiveRowsObserved? && events[k] == ActiveRowsObserved(acct)) ||
      (events[k].DeleteClicked? && events[k].deleteAccount == acct &&
       0 <= events[k].deleteIndex < |before.accounts[acct].active| &&
       UniqueMatch(before.accounts[acct].active, req.requestedTitle, events[k].deleteIndex) &&
       events[k].deleteAsin == before.accounts[acct].active[events[k].deleteIndex].asin) ||
      (events[k].DialogObserved? && events[k].dialogAccount == acct &&
       (exists j | 0 <= j < k :: events[j].DeleteClicked?)) ||
      (events[k].DialogConfirmed? && events[k].confirmAccount == acct &&
       events[k].confirmedTitle == req.requestedTitle &&
       (exists j | 0 <= j < k :: events[j] == DialogObserved(acct, req.requestedTitle))) ||
      (events[k].CartUpdateObserved? && events[k] == CartUpdateObserved(acct) &&
       (exists j | 0 <= j < k :: events[j].DeleteClicked?))
  }

  ghost predicate TraceStart(acct: string, events: seq<Action>) {
    |events| >= 2 && events[0] == CartOpened(acct, CartUrl()) &&
    events[1] == ActiveRowsObserved(acct)
  }

  ghost predicate SuccessfulRemoval(req: Request, before: State, after: State, acct: string, events: seq<Action>)
    requires acct in before.accounts && acct in after.accounts
  {
    exists i: int, k: int, j: int |
      0 <= i < |before.accounts[acct].active| && 2 <= k < j < |events| &&
      UniqueMatch(before.accounts[acct].active, req.requestedTitle, i) ::
      events[k] == DeleteClicked(acct, i, before.accounts[acct].active[i].asin) &&
      events[j] == CartUpdateObserved(acct) &&
      after.accounts[acct].active ==
      before.accounts[acct].active[..i] + before.accounts[acct].active[i+1..] &&
      NoMatch(after.accounts[acct].active, req.requestedTitle)
  }

  ghost predicate Contract(req: Request, before: State, after: State, acct: string, outcome: Outcome, events: seq<Action>) {
    Requires(req, before, acct) && acct in after.accounts &&
    Frame(before, after, acct) && AllowedCart(req, before, after, acct) &&
    AllowedEffects(req, before, acct, events) &&
    (outcome.RuntimeFailure? || TraceStart(acct, events)) &&
    (outcome.Completed? ==> outcome.value.reportedTitle == req.requestedTitle) &&
    (NoMatch(before.accounts[acct].active, req.requestedTitle) ==>
       outcome.Completed? && !outcome.value.removed) &&
    (AmbiguousMatch(before.accounts[acct].active, req.requestedTitle) ==>
       outcome.CartItemAmbiguous?) &&
    ((exists i: int | 0 <= i < |before.accounts[acct].active| ::
        UniqueMatch(before.accounts[acct].active, req.requestedTitle, i)) ==>
       ((outcome.Completed? && outcome.value.removed &&
         SuccessfulRemoval(req, before, after, acct, events)) || outcome.RuntimeFailure?))
  }
}
