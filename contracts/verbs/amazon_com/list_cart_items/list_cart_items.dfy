// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/amazon_com/list_cart_items/list_cart_items.py

module Contract_list_cart_items_52eeb408 {

  // The snapshot and effect journal model the cart visible to this invocation, not Playwright or DOM mechanics.
  datatype Request = ListCartRequest
  datatype MaybeText = NoText | SomeText(text: string)
  datatype CartRow = CartRow(rowId: string, asin: string, title: string, price: MaybeText, quantity: int, selectedOptions: MaybeText, availability: MaybeText)
  datatype Item = Item(itemAsin: string, itemTitle: string, itemPrice: MaybeText, itemQuantity: int, itemOptions: MaybeText, itemAvailability: MaybeText, productUrl: string)
  datatype CartSnapshot = CartSnapshot(activeRows: seq<CartRow>, savedRows: seq<CartRow>, recommendations: seq<CartRow>, subtotal: MaybeText, checkoutStarted: bool)
  datatype State = State(activeProfile: string, existingProfiles: set<string>, signedInAs: map<string, string>, carts: map<string, CartSnapshot>)
  datatype Result = Listed(items: seq<Item>, totalItems: int, subtotalValue: MaybeText) | Raised(errorText: string)
  datatype ReadKind = ActiveRowRead | SavedRowRead | RecommendationRowRead
  datatype ViewStatus = ActiveCartReady | EmptyCartReady
  datatype Navigation = Navigation(navProfile: string, navUrl: string)
  datatype CartRead = CartRead(readProfile: string, readAccount: string, readKind: ReadKind, readRows: seq<CartRow>, readSubtotal: MaybeText, readStatus: ViewStatus)
  datatype CartMutation = QuantityChanged(quantityAccount: string, quantityRow: string) | ItemDeleted(deleteAccount: string, deleteRow: string) | ItemSaved(saveAccount: string, saveRow: string) | RecommendationAdded(addAccount: string, addAsin: string) | CheckoutStarted(checkoutAccount: string)
  datatype Effect = Effect(navigations: seq<Navigation>, rowReads: seq<CartRead>, mutations: seq<CartMutation>)

  ghost function CartUrl(): string { "https://www.amazon.com/gp/cart/view.html" }
  ghost function ToItem(row: CartRow): Item {
    Item(row.asin, row.title, row.price, row.quantity, row.selectedOptions, row.availability, "https://www.amazon.com/dp/" + row.asin)
  }

  // rowId represents a distinct displayed row, even if two rows have the same ASIN.
  ghost predicate DistinctActiveRows(rows: seq<CartRow>) {
    (forall i | 0 <= i < |rows| :: rows[i].asin != "") &&
    (forall i, j | 0 <= i < |rows| && 0 <= j < |rows| && i != j :: rows[i].rowId != rows[j].rowId)
  }

  ghost predicate Requires(req: Request, before: State) {
    before.activeProfile in before.existingProfiles &&
    before.activeProfile in before.signedInAs &&
    before.signedInAs[before.activeProfile] in before.carts &&
    DistinctActiveRows(before.carts[before.signedInAs[before.activeProfile]].activeRows)
  }

  ghost predicate Frame(before: State, after: State, effect: Effect) {
    before == after && effect.mutations == []
  }

  ghost predicate ReadFaithful(before: State, read: CartRead) {
    read.readAccount in before.carts &&
    read.readRows == before.carts[read.readAccount].activeRows &&
    read.readSubtotal == before.carts[read.readAccount].subtotal &&
    (read.readStatus.EmptyCartReady? ==> |read.readRows| == 0)
  }

  ghost predicate AllReadsScoped(before: State, effect: Effect) {
    before.activeProfile in before.signedInAs &&
    (forall i | 0 <= i < |effect.rowReads| ::
       effect.rowReads[i].readProfile == before.activeProfile &&
       effect.rowReads[i].readAccount == before.signedInAs[before.activeProfile] &&
       effect.rowReads[i].readKind.ActiveRowRead? &&
       ReadFaithful(before, effect.rowReads[i]))
  }

  ghost predicate OpenedCart(before: State, effect: Effect) {
    exists i | 0 <= i < |effect.navigations| ::
      effect.navigations[i].navProfile == before.activeProfile &&
      effect.navigations[i].navUrl == CartUrl()
  }

  ghost predicate MatchesRead(result: Result, read: CartRead) {
    result.Listed? &&
    |result.items| == |read.readRows| &&
    result.totalItems == |read.readRows| &&
    result.subtotalValue == read.readSubtotal &&
    (forall i | 0 <= i < |read.readRows| :: result.items[i] == ToItem(read.readRows[i]))
  }

  ghost predicate SuccessResult(result: Result, effect: Effect) {
    exists i | 0 <= i < |effect.rowReads| :: MatchesRead(result, effect.rowReads[i])
  }

  // Raised abstracts an exception: it has no returned cart data, while the frame still applies.
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effect: Effect) {
    Requires(req, before) &&
    Frame(before, after, effect) &&
    AllReadsScoped(before, effect) &&
    ((result.Listed? && OpenedCart(before, effect) && SuccessResult(result, effect)) || result.Raised?)
  }
}
