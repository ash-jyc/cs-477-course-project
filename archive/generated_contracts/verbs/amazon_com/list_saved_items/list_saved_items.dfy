// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/amazon_com/list_saved_items/list_saved_items.py

module Contract_list_saved_items_4dd2b929 {

  // State tracks changes induced by this invocation; rows are an abstract display-order snapshot.
  // Browser timing and DOM extraction are outside this model.
  datatype MaybeText = Missing | Present(textValue: string)
  datatype SavedItem = SavedItem(title: string, price: MaybeText, availability: MaybeText, productUrl: string, asin: MaybeText)
  datatype Row = SavedProduct(savedProduct: SavedItem) | NonProduct
  datatype SavedList = SavedList(ownerId: string, rows: seq<Row>, settings: map<string, string>)
  datatype State = State(accountId: string, lists: map<string, SavedList>, cart: seq<string>, orders: seq<string>)
  datatype Request = Request(maxResults: int)
  datatype Result = Result(items: seq<SavedItem>, totalReturned: nat, truncated: bool)
  datatype Outcome = Listed(listedResult: Result) | AuthenticationRequired | OtherFailure
  datatype ReadSurface = AuthSignals | SavedRows | ListOverviewLinks | OtherNavigationLinks | Recommendations | CartItems
  datatype Mutation = DeleteItem | MoveItem | Purchase | AddToCart | ChangeListSetting
  datatype Effects = Effects(authChallenge: bool, introHasRows: bool, introListId: MaybeText, overviewIds: seq<string>, defaultList: MaybeText, usedOverview: bool, selectedList: MaybeText, loadedRows: seq<Row>, origin: string, readSurfaces: set<ReadSurface>, mutations: set<Mutation>)

  ghost function DefaultRequest(): Request { Request(100) }
  ghost function Limit(r: Request): nat { if r.maxResults < 0 then 0 else r.maxResults }
  ghost function ProductCount(rows: seq<Row>, n: nat): nat
    requires n <= |rows|
    decreases n
  { if n == 0 then 0 else ProductCount(rows, n - 1) + (if rows[n - 1].SavedProduct? then 1 else 0) }
  ghost function PickOverview(e: Effects): MaybeText {
    if e.defaultList.Present? && e.defaultList.textValue in e.overviewIds then e.defaultList
    else if |e.overviewIds| > 0 then Present(e.overviewIds[0]) else Missing
  }
  ghost predicate Requires(r: Request, before: State) { true }
  ghost predicate NavigationChoice(e: Effects) {
    if e.introHasRows then
      !e.usedOverview && e.introListId.Present? && e.selectedList == e.introListId
    else e.usedOverview && e.selectedList == PickOverview(e)
  }
  ghost predicate LoadedFromAccount(before: State, e: Effects) {
    if e.selectedList.Present? then
      e.selectedList.textValue in before.lists &&
      before.lists[e.selectedList.textValue].ownerId == before.accountId &&
      |e.loadedRows| <= |before.lists[e.selectedList.textValue].rows| &&
      e.loadedRows == before.lists[e.selectedList.textValue].rows[..|e.loadedRows|]
    else e.loadedRows == []
  }
  ghost predicate AbsoluteUrl(url: string) { |url| >= 8 && url[..8] == "https://" }
  ghost predicate ResultMatches(r: Request, e: Effects, result: Result) {
    result.totalReturned == |result.items| &&
    |result.items| == (if ProductCount(e.loadedRows, |e.loadedRows|) < Limit(r)
                       then ProductCount(e.loadedRows, |e.loadedRows|) else Limit(r)) &&
    result.truncated == (ProductCount(e.loadedRows, |e.loadedRows|) > |result.items|) &&
    AbsoluteUrl(e.origin) &&
    (forall i | 0 <= i < |result.items| ::
       (exists j | 0 <= j < |e.loadedRows| && e.loadedRows[j].SavedProduct? ::
          ProductCount(e.loadedRows, j) == i &&
          result.items[i] == e.loadedRows[j].savedProduct) &&
       AbsoluteUrl(result.items[i].productUrl) &&
       (result.items[i].asin.Present? ==>
          result.items[i].productUrl == e.origin + "/dp/" + result.items[i].asin.textValue))
  }
  ghost predicate Contract(r: Request, before: State, after: State, outcome: Outcome, e: Effects) {
    Requires(r, before) &&
    after == before && e.mutations == {} &&
    e.readSurfaces <= {AuthSignals, SavedRows, ListOverviewLinks} &&
    (if e.authChallenge then outcome.AuthenticationRequired?
     else if outcome.Listed? then
       NavigationChoice(e) && LoadedFromAccount(before, e) &&
       ResultMatches(r, e, outcome.listedResult)
     else outcome.OtherFailure?)
  }
}
