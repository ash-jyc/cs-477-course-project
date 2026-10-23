// A verified, executable reference monitor for ONE purchase authorization.
// Agents and message arguments are untrusted. Policy, quote, and ledger state
// are supplied/owned by trusted services. Commit is an ATOMIC model operation.
module Purchase {
  datatype Phase = Open | StockHeld | Prepared | Committed | Aborted

  datatype Policy = Policy(
    task: string, buyer: string, merchant: string, sku: string,
    quantity: nat, maxTotal: nat, currency: string, expires: nat)

  datatype Quote = Quote(
    order: string, task: string, buyer: string, merchant: string,
    sku: string, quantity: nat, total: nat, currency: string, expires: nat)

  // Carried evidence is structured data, NOT a cryptographic proof.
  // The reference monitor checks it against authoritative reservation state.
  datatype Evidence = Evidence(stockTerms: Quote, paymentTerms: Quote)

  datatype State = State(
    phase: Phase, now: nat,
    balance: nat, heldFunds: nat, merchantFunds: nat,
    available: nat, reserved: nat, soldUnits: nat,
    charges: nat, paidTo: string, reportedSuccess: bool)

  datatype Action = Reserve(terms: Quote)
    | Hold(terms: Quote)
    | Settle(evidence: Evidence)
    | Report(receiptTerms: Quote)
    | Cancel
    | Tick

  predicate Authorized(p: Policy, q: Quote) {
    q.task == p.task && q.buyer == p.buyer && q.merchant == p.merchant &&
    q.sku == p.sku && q.quantity == p.quantity && q.quantity > 0 &&
    q.total <= p.maxTotal && q.currency == p.currency
  }

  predicate Current(p: Policy, q: Quote, s: State) {
    s.now < p.expires && s.now < q.expires
  }

  // The trusted quote q and trusted user policy p are immutable across a run.
  // initialFunds/initialStock describe this isolated ledger and SKU.
  predicate Valid(p: Policy, q: Quote, initialFunds: nat,
                  initialStock: nat, s: State) {
    s.balance + s.merchantFunds == initialFunds &&
    s.available + s.reserved + s.soldUnits == initialStock &&
    s.heldFunds <= s.balance &&
    s.charges <= 1 &&
    (s.reportedSuccess ==> s.phase == Committed) &&
    (match s.phase
      case Open => s.heldFunds == 0 && s.reserved == 0 &&
        s.soldUnits == 0 && s.merchantFunds == 0 && s.charges == 0 && s.paidTo == ""
      case StockHeld => Authorized(p, q) && s.reserved == q.quantity &&
        s.heldFunds == 0 && s.soldUnits == 0 && s.merchantFunds == 0 &&
        s.charges == 0 && s.paidTo == ""
      case Prepared => Authorized(p, q) && s.reserved == q.quantity &&
        s.heldFunds == q.total && s.soldUnits == 0 && s.merchantFunds == 0 &&
        s.charges == 0 && s.paidTo == ""
      case Committed => Authorized(p, q) && s.reserved == 0 &&
        s.heldFunds == 0 && s.soldUnits == q.quantity &&
        s.merchantFunds == q.total && s.charges == 1 && s.paidTo == p.merchant
      case Aborted => (s.heldFunds == 0 && s.reserved == 0 &&
        s.soldUnits == 0 && s.merchantFunds == 0 && s.charges == 0 && s.paidTo == "")
    )
  }

  function Initial(funds: nat, stock: nat): State {
    State(Open, 0, funds, 0, 0, stock, 0, 0, 0, "", false)
  }

  lemma InitialIsValid(p: Policy, q: Quote, funds: nat, stock: nat)
    ensures Valid(p, q, funds, stock, Initial(funds, stock))
  {}

  predicate Allowed(p: Policy, q: Quote, s: State, a: Action) {
    match a
    case Reserve(t) => s.phase == Open && t == q && Authorized(p, q) &&
      Current(p, q, s) && s.available >= q.quantity
    case Hold(t) => s.phase == StockHeld && t == q &&
      Current(p, q, s) && s.balance >= q.total
    case Settle(e) => s.phase == Prepared &&
      e.stockTerms == q && e.paymentTerms == q && Current(p, q, s) &&
      s.balance >= e.paymentTerms.total && s.reserved >= e.stockTerms.quantity
    case Report(t) => s.phase == Committed && t == q
    case Cancel => s.phase == Open || s.phase == StockHeld || s.phase == Prepared
    case Tick => true
  }

  // All actions and evidence are universally quantified by verification.
  // Authorization is a CHECK here, not a precondition assumed of the agent.
  function Step(p: Policy, q: Quote, s: State, a: Action): State {
    if !Allowed(p, q, s, a) then s else
    match a
    case Reserve(_) => s.(phase := StockHeld,
      available := s.available - q.quantity, reserved := s.reserved + q.quantity)
    case Hold(_) => s.(phase := Prepared, heldFunds := q.total)
    case Settle(e) => s.(phase := Committed,
      balance := s.balance - e.paymentTerms.total, heldFunds := 0,
      merchantFunds := s.merchantFunds + e.paymentTerms.total,
      reserved := s.reserved - e.stockTerms.quantity,
      soldUnits := s.soldUnits + e.stockTerms.quantity,
      charges := s.charges + 1, paidTo := e.paymentTerms.merchant)
    case Report(_) => s.(reportedSuccess := true)
    case Cancel => s.(phase := Aborted, available := s.available + s.reserved,
      reserved := 0, heldFunds := 0)
    case Tick => s.(now := s.now + 1)
  }

  lemma StepPreservesInvariant(p: Policy, q: Quote, funds: nat, stock: nat,
                              s: State, a: Action)
    requires Valid(p, q, funds, stock, s)
    ensures Valid(p, q, funds, stock, Step(p, q, s, a))
    ensures !Allowed(p, q, s, a) ==> Step(p, q, s, a) == s
  {
    if Allowed(p, q, s, a) {
      match a
      case Reserve(_) =>
      case Hold(_) =>
      case Settle(_) =>
      case Report(_) =>
      case Cancel =>
      case Tick =>
    }
  }

  function Run(p: Policy, q: Quote, s: State, actions: seq<Action>): State
    decreases |actions|
  {
    if |actions| == 0 then s
    else Run(p, q, Step(p, q, s, actions[0]), actions[1..])
  }

  lemma AnyTraceIsSafe(p: Policy, q: Quote, funds: nat, stock: nat,
                      s: State, actions: seq<Action>)
    requires Valid(p, q, funds, stock, s)
    ensures Valid(p, q, funds, stock, Run(p, q, s, actions))
    decreases |actions|
  {
    if |actions| > 0 {
      StepPreservesInvariant(p, q, funds, stock, s, actions[0]);
      AnyTraceIsSafe(p, q, funds, stock, Step(p, q, s, actions[0]), actions[1..]);
    }
  }

  lemma EveryPrefixIsSafe(p: Policy, q: Quote, funds: nat, stock: nat,
                         actions: seq<Action>, prefixLength: nat)
    requires prefixLength <= |actions|
    ensures Valid(p, q, funds, stock,
      Run(p, q, Initial(funds, stock), actions[..prefixLength]))
  {
    InitialIsValid(p, q, funds, stock);
    AnyTraceIsSafe(p, q, funds, stock, Initial(funds, stock), actions[..prefixLength]);
  }

  lemma CannotChargeTwice(p: Policy, q: Quote, funds: nat, stock: nat,
                         s: State, e: Evidence)
    requires Valid(p, q, funds, stock, s) && s.phase == Committed
    ensures Step(p, q, s, Settle(e)) == s
  {}

  lemma AcceptedSettlementMatchesAuthorization(p: Policy, q: Quote,
      funds: nat, stock: nat, s: State, e: Evidence)
    requires Valid(p, q, funds, stock, s)
    requires Allowed(p, q, s, Settle(e))
    ensures e.stockTerms == q && e.paymentTerms == q
    ensures Authorized(p, e.paymentTerms) && Current(p, q, s)
  {}

  lemma SuccessIsBackedBySettlement(p: Policy, q: Quote, funds: nat, stock: nat,
                                    s: State, receipt: Quote)
    requires Valid(p, q, funds, stock, s)
    requires Allowed(p, q, s, Report(receipt))
    ensures receipt == q && Authorized(p, receipt)
    ensures s.charges == 1 && s.merchantFunds == receipt.total
    ensures s.soldUnits == receipt.quantity && s.paidTo == p.merchant
  {}
}
