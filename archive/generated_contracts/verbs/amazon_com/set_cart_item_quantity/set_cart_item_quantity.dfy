// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/amazon_com/set_cart_item_quantity/set_cart_item_quantity.py

module Contract_set_cart_item_quantity_4eeda474 {

  // Cart rows are keyed by active-row identity. Browser waits and Ajax timing are abstracted.
  datatype Request = Request(productTitle: string, asin: string, quantity: int)
  datatype Result = Result(productTitle: string, oldQuantity: int, newQuantity: int, changed: bool)
  datatype Outcome = Returned(value: Result) | NotFound | Ambiguous | BadQuantity | UpdateFailure
  datatype CartRow = CartRow(asinValue: string, visibleTitle: string, qty: int)
  datatype State = State(activeAccount: string, carts: map<string, map<string, CartRow>>, saved: map<string, set<string>>, recommendations: map<string, set<string>>, checkoutAccounts: set<string>)
  datatype Effect = OpenCart | QuantityStep(stepRowId: string, stepDelta: int) | DeleteRow | SaveItem | AddRecommendation | Checkout

  ghost predicate Requires(r: Request, b: State) { b.activeAccount in b.carts }
  ghost function StartsWith(text: string, prefix: string): bool { |prefix| <= |text| && text[..|prefix|] == prefix }
  ghost function StripEllipsis(text: string): string {
    if |text| >= 3 && text[|text|-3..] == "..." then text[..|text|-3]
    else if |text| >= 1 && text[|text|-1..] == "…" then text[..|text|-1]
    else text
  }
  ghost function ExactIds(r: Request, b: State): set<string>
    requires Requires(r, b)
  { set id | id in b.carts[b.activeAccount] && b.carts[b.activeAccount][id].visibleTitle == r.productTitle :: id }
  ghost function PrefixIds(r: Request, b: State): set<string>
    requires Requires(r, b)
  { set id | id in b.carts[b.activeAccount] && StripEllipsis(r.productTitle) != "" &&
             (StartsWith(b.carts[b.activeAccount][id].visibleTitle, StripEllipsis(r.productTitle)) ||
              StartsWith(StripEllipsis(r.productTitle), b.carts[b.activeAccount][id].visibleTitle)) :: id }
  ghost function CandidateIds(r: Request, b: State): set<string>
    requires Requires(r, b)
  { if r.asin != "" then
      set id | id in b.carts[b.activeAccount] && b.carts[b.activeAccount][id].asinValue == r.asin :: id
    else if |ExactIds(r, b)| > 0 then ExactIds(r, b) else PrefixIds(r, b) }

  ghost predicate Frame(b: State, a: State) {
    a.activeAccount == b.activeAccount && a.carts.Keys == b.carts.Keys &&
    a.saved == b.saved && a.recommendations == b.recommendations &&
    a.checkoutAccounts == b.checkoutAccounts &&
    (forall account | account in b.carts && account != b.activeAccount :: a.carts[account] == b.carts[account])
  }
  ghost predicate ScopedRow(b: State, a: State, id: string)
    requires b.activeAccount in b.carts && b.activeAccount in a.carts && id in b.carts[b.activeAccount]
  {
    (forall other | other in b.carts[b.activeAccount] && other != id ::
       other in a.carts[b.activeAccount] && a.carts[b.activeAccount][other] == b.carts[b.activeAccount][other]) &&
    (forall other | other in a.carts[b.activeAccount] && other != id :: other in b.carts[b.activeAccount]) &&
    (id in a.carts[b.activeAccount] ==>
       a.carts[b.activeAccount][id].asinValue == b.carts[b.activeAccount][id].asinValue &&
       a.carts[b.activeAccount][id].visibleTitle == b.carts[b.activeAccount][id].visibleTitle)
  }
  ghost predicate ScopedEffects(r: Request, b: State, effects: seq<Effect>)
    requires Requires(r, b)
  { forall k | 0 <= k < |effects| :: effects[k].OpenCart? ||
                                     (effects[k].QuantityStep? && |CandidateIds(r, b)| == 1 &&
                                      (effects[k].stepDelta == 1 || effects[k].stepDelta == -1) &&
                                      (exists id | id in CandidateIds(r, b) :: effects[k].stepRowId == id)) }
  ghost predicate NoSteps(effects: seq<Effect>) { forall k | 0 <= k < |effects| :: !effects[k].QuantityStep? }
  ghost predicate HasStep(effects: seq<Effect>) { exists k | 0 <= k < |effects| :: effects[k].QuantityStep? }
  ghost predicate ReturnedValues(r: Request, prior: int, outcome: Outcome) {
    outcome.Returned? && outcome.value.productTitle == r.productTitle &&
    outcome.value.oldQuantity == prior && outcome.value.newQuantity == r.quantity &&
    outcome.value.changed == (prior != r.quantity)
  }

  ghost predicate Contract(r: Request, b: State, a: State, outcome: Outcome, effects: seq<Effect>) {
    Requires(r, b) && Frame(b, a) && ScopedEffects(r, b, effects) &&
    (if r.quantity < 1 then outcome.BadQuantity? && a == b && |effects| == 0
     else |effects| > 0 && effects[0].OpenCart? &&
          (if |CandidateIds(r, b)| == 0 then outcome.NotFound? && a == b && NoSteps(effects)
           else if |CandidateIds(r, b)| > 1 then outcome.Ambiguous? && a == b && NoSteps(effects)
           else exists id | id in CandidateIds(r, b) ::
                  ScopedRow(b, a, id) &&
                  (if b.carts[b.activeAccount][id].qty == r.quantity then
                     ReturnedValues(r, b.carts[b.activeAccount][id].qty, outcome) && a == b && NoSteps(effects)
                   else
                     (outcome.Returned? && ReturnedValues(r, b.carts[b.activeAccount][id].qty, outcome) &&
                      id in a.carts[b.activeAccount] && a.carts[b.activeAccount][id].qty == r.quantity && HasStep(effects)) ||
                     (outcome.UpdateFailure? && id in a.carts[b.activeAccount] && a.carts[b.activeAccount][id].qty != r.quantity) ||
                     (outcome.NotFound? && id !in a.carts[b.activeAccount]))))
  }
}
