// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/amazon_com/list_orders/list_orders.py

module Contract_list_orders_4e1e4ec1 {

  // The snapshot models visible cards for the active account in display order.
  // Browser selectors and network behavior remain outside this abstraction.
  datatype OptionalText = NoText | SomeText(value: string)
  datatype Request = Request(timePeriod: string, maxResults: int)
  datatype VisibleCard = VisibleCard(summary: string, number: OptionalText, details: OptionalText, pageIndex: nat)
  datatype AmazonOrder = AmazonOrder(summaryText: string, orderNumber: OptionalText, detailsUrl: OptionalText)
  datatype Outcome = Listed(returnedPeriod: string, orders: seq<AmazonOrder>, totalReturned: int, truncated: bool) | AuthenticationRequired | TimePeriodNotFound
  datatype PageKind = OtherPage | OrdersPage | SignInPage
  datatype State = State(activeAccount: string, history: map<string, map<string, seq<VisibleCard>>>, nativeOptions: seq<string>, signInOnOpen: bool, pageKind: PageKind, selectedPeriod: OptionalText)
  datatype Navigation = OpenOrderHistory | AdvanceOrdersPage | OpenOrderDetails | TrackPackage
  datatype OrderAction = CancelOrder | ReturnItem | BuyAgain | WriteReview | ChangeOrder
  datatype Effects = Effects(navigation: seq<Navigation>, orderActions: seq<OrderAction>)

  ghost predicate HasOption(s: State, period: string) {
    exists i | 0 <= i < |s.nativeOptions| :: s.nativeOptions[i] == period
  }
  ghost predicate HasHistory(s: State, period: string) {
    s.activeAccount in s.history && period in s.history[s.activeAccount]
  }
  ghost function Captured(s: State, period: string): seq<VisibleCard>
    requires HasHistory(s, period)
  { s.history[s.activeAccount][period] }
  ghost predicate NormalizedSummary(t: string) {
    forall i | 0 <= i < |t| ::
      t[i] != '\n' && t[i] != '\r' && t[i] != '\t' &&
      (t[i] != ' ' || (i > 0 && i + 1 < |t| && t[i-1] != ' ' && t[i+1] != ' '))
  }
  ghost predicate AbsoluteUrl(t: OptionalText) {
    t.NoText? || (t.SomeText? &&
                  ((|t.value| >= 7 && t.value[..7] == "http://") ||
                   (|t.value| >= 8 && t.value[..8] == "https://")))
  }
  ghost predicate ValidCards(cards: seq<VisibleCard>) {
    forall i | 0 <= i < |cards| ::
      NormalizedSummary(cards[i].summary) && AbsoluteUrl(cards[i].details) &&
      ((i == 0 && cards[i].pageIndex == 0) ||
       (i > 0 && cards[i-1].pageIndex <= cards[i].pageIndex &&
        cards[i].pageIndex <= cards[i-1].pageIndex + 1))
  }
  ghost function TakeCount(maxResults: int, cards: seq<VisibleCard>): nat
    requires maxResults >= 0
  { if maxResults < |cards| then maxResults else |cards| }
  ghost function Project(cards: seq<VisibleCard>, n: nat): seq<AmazonOrder>
    requires n <= |cards|
  { seq(n, i requires 0 <= i < n => AmazonOrder(cards[i].summary, cards[i].number, cards[i].details)) }
  ghost function NextCount(nav: seq<Navigation>): nat {
    |set i | 0 <= i < |nav| && nav[i].AdvanceOrdersPage? :: i|
  }

  // Nonnegative limits and a complete account-specific snapshot are modeling preconditions.
  ghost predicate Requires(r: Request, b: State) {
    r.maxResults >= 0 &&
    ((!b.signInOnOpen && HasOption(b, r.timePeriod)) ==> HasHistory(b, r.timePeriod))
  }
  ghost predicate ReadOnlyFrame(b: State, a: State, e: Effects) {
    a.activeAccount == b.activeAccount && a.history == b.history &&
    a.nativeOptions == b.nativeOptions && a.signInOnOpen == b.signInOnOpen &&
    e.orderActions == []
  }
  ghost predicate SuccessCase(r: Request, b: State, a: State, e: Effects, o: Outcome)
    requires r.maxResults >= 0 && HasHistory(b, r.timePeriod)
  {
    var cards := Captured(b, r.timePeriod);
    var n := TakeCount(r.maxResults, cards);
    o.Listed? && o.returnedPeriod == r.timePeriod &&
    o.orders == Project(cards, n) && o.totalReturned == n &&
    o.truncated == (n < |cards|) && ValidCards(cards) &&
    a.pageKind.OrdersPage? && a.selectedPeriod == SomeText(r.timePeriod) &&
    (forall i | 0 <= i < n :: cards[i].pageIndex <= NextCount(e.navigation))
  }
  ghost predicate Contract(r: Request, b: State, a: State, e: Effects, o: Outcome) {
    Requires(r, b) && ReadOnlyFrame(b, a, e) &&
    |e.navigation| >= 1 && e.navigation[0].OpenOrderHistory? &&
    (forall i | 1 <= i < |e.navigation| :: e.navigation[i].AdvanceOrdersPage?) &&
    (if b.signInOnOpen then
       o.AuthenticationRequired? && a.pageKind.SignInPage? &&
       a.selectedPeriod == b.selectedPeriod && |e.navigation| == 1
     else if !HasOption(b, r.timePeriod) then
       o.TimePeriodNotFound? && a.pageKind.OrdersPage? &&
       a.selectedPeriod == b.selectedPeriod && |e.navigation| == 1
     else
       HasHistory(b, r.timePeriod) && SuccessCase(r, b, a, e, o))
  }
}
