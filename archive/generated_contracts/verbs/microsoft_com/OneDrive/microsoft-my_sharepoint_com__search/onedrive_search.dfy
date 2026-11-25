// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/OneDrive/microsoft-my_sharepoint_com__search/onedrive_search.py

module Contract_onedrive_search_bfe0fd34 {

  // Rows model populated grid entries in document order. Metadata constructors model parsed title-attribute content; they do not implement DOM selection or string parsing.
  datatype Request = Request(query: string, maxResults: int)
  datatype Metadata = NoMetadata | LocationOnly(locationText: string) | UpdatedOnly(personText: string, dateText: string) | LocationUpdated(locationWithUpdate: string, personWithLocation: string, dateWithLocation: string)
  datatype Row = Row(nameTitle: string, iconAlt: string, metadata: Metadata)
  datatype Item = Item(name: string, fileType: string, modifiedAt: string, modifiedBy: string, location: string)
  datatype SearchResult = SearchResult(query: string, maxResults: int, items: seq<Item>, totalReturned: int)
  datatype Outcome = Found(payload: SearchResult) | InvalidLimit | BlankQuery | Unavailable(reason: string)
  datatype FileData = FileData(path: string, contentDigest: string)
  datatype GridSnapshot = GridSnapshot(accountId: string, searchedQuery: string, scope: string, rows: seq<Row>, firstPage: bool, hydrated: bool)
  datatype State = State(accountId: string, signedIn: bool, browserOpen: bool, stored: map<string, FileData>, grid: GridSnapshot)
  // Effects record the audited navigation, search, result-interaction, and mutation boundaries.
  datatype Effect = HomeNavigation | SearchBoxFocused | SearchBoxCleared | SearchBoxFilled(enteredText: string) | SearchSubmitted(submittedQuery: string, submittedScope: string) | GridObserved | ResultOpened | FilePreviewed | ResultNavigated | ScopeChanged | FilterChanged | ViewChanged | PastFirstPageScrolled | OneDriveChanged | LoggedIn | BrowserClosed

  ghost predicate HasText(s: string) {
    exists i | 0 <= i < |s| :: s[i] != ' ' && s[i] != '\t' && s[i] != '\n' && s[i] != '\r'
  }
  ghost predicate Requires(req: Request, before: State) {
    before.signedIn && before.browserOpen && before.accountId != ""
  }
  ghost function MetaLocation(meta: Metadata): string {
    if meta.LocationOnly? then meta.locationText else if meta.LocationUpdated? then meta.locationWithUpdate else ""
  }
  ghost function MetaPerson(meta: Metadata): string {
    if meta.UpdatedOnly? then meta.personText else if meta.LocationUpdated? then meta.personWithLocation else ""
  }
  ghost function MetaDate(meta: Metadata): string {
    if meta.UpdatedOnly? then meta.dateText else if meta.LocationUpdated? then meta.dateWithLocation else ""
  }
  ghost function ItemFromRow(row: Row): Item {
    Item(row.nameTitle, row.iconAlt, MetaDate(row.metadata), MetaPerson(row.metadata), MetaLocation(row.metadata))
  }
  ghost function TakeCount(cap: int, available: int): int {
    if cap < available then cap else available
  }
  ghost predicate ResultRows(req: Request, grid: GridSnapshot, result: SearchResult) {
    result.query == req.query && result.maxResults == req.maxResults &&
    |result.items| == TakeCount(req.maxResults, |grid.rows|) &&
    result.totalReturned == |result.items| &&
    (forall i | 0 <= i < |result.items| :: result.items[i] == ItemFromRow(grid.rows[i]))
  }
  ghost predicate SuccessfulGrid(req: Request, before: State, after: State) {
    after.grid.accountId == before.accountId && after.grid.searchedQuery == req.query &&
    after.grid.scope == "all" && after.grid.firstPage && after.grid.hydrated &&
    |after.grid.rows| > 0 &&
    (forall i | 0 <= i < |after.grid.rows| :: HasText(after.grid.rows[i].nameTitle))
  }
  ghost predicate PersistentFrame(before: State, after: State) {
    after.accountId == before.accountId && after.signedIn == before.signedIn &&
    after.browserOpen == before.browserOpen && after.stored == before.stored
  }
  ghost predicate SafeEffects(effects: seq<Effect>) {
    forall i | 0 <= i < |effects| ::
      effects[i].HomeNavigation? || effects[i].SearchBoxFocused? ||
      effects[i].SearchBoxCleared? || effects[i].SearchBoxFilled? ||
      effects[i].SearchSubmitted? || effects[i].GridObserved?
  }
  ghost predicate SuccessTrace(req: Request, effects: seq<Effect>) {
    exists a, b, c, d, e, f |
      0 <= a < b < c < d < e < f < |effects| ::
      effects[a].HomeNavigation? && effects[b].SearchBoxFocused? &&
      effects[c].SearchBoxCleared? && effects[d].SearchBoxFilled? &&
      effects[d].enteredText == req.query && effects[e].SearchSubmitted? &&
      effects[e].submittedQuery == req.query && effects[e].submittedScope == "all" &&
      effects[f].GridObserved?
  }
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, effects: seq<Effect>) {
    Requires(req, before) && PersistentFrame(before, after) && SafeEffects(effects) &&
    (if req.maxResults <= 0 then
       outcome.InvalidLimit? && after == before && effects == []
     else if !HasText(req.query) then
       outcome.BlankQuery? && after == before && effects == []
     else if outcome.Found? then
       SuccessfulGrid(req, before, after) && SuccessTrace(req, effects) &&
       ResultRows(req, after.grid, outcome.payload)
     else
       outcome.Unavailable?)
  }
}
