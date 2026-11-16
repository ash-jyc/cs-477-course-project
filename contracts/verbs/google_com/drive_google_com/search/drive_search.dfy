// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/drive_google_com/search/drive_search.py

module Contract_drive_search_7c1c842c {

  /* rowsBySearch abstracts the complete rendered result order for an account and query.
     UI observations and navigation are effects; SearchState contains persistent Drive data. */
  datatype ItemKind = Folder | File
  datatype DriveRow = DriveRow(resourceId: string, visibleName: string, kind: ItemKind)
  datatype DriveSearchRequest = DriveSearchRequest(query: string, maxResults: int)
  datatype DriveSearchItem = DriveSearchItem(name: string, itemType: string)
  datatype DriveSearchResult = DriveSearchResult(query: string, results: seq<DriveSearchItem>, totalReturned: int)
  datatype SearchOutcome = SearchSucceeded(value: DriveSearchResult) | AuthenticationRequired
  datatype SearchState = DriveSnapshot(activeAccount: string, rowsBySearch: map<(string, string), seq<DriveRow>>)
  datatype AuthObservation = ControlVisible | ControlAbsent
  datatype UiAction = NavigateTo(address: string) | TypeSearch(text: string) | SubmitSearch | WaitForSearchView | ScrollSearchView
  datatype ResultAction = OpenResult(openedId: string) | RenameResult(renamedId: string) | MoveResult(movedId: string) | StarResult(starredId: string) | ShareResult(sharedId: string) | TrashResult(trashedId: string)
  datatype SearchEffects = SearchEffects(uiActions: seq<UiAction>, accountObservation: AuthObservation, resultActions: seq<ResultAction>)

  ghost function DefaultRequest(q: string): DriveSearchRequest { DriveSearchRequest(q, 25) }
  ghost function KindText(k: ItemKind): string { if k.Folder? then "folder" else "file" }

  /* Inference: the rendered view is available for a signed-in search. */
  ghost predicate Requires(r: DriveSearchRequest, before: SearchState, effects: SearchEffects) {
    r.maxResults >= 1 &&
    (effects.accountObservation.ControlAbsent? ||
     (before.activeAccount, r.query) in before.rowsBySearch)
  }

  ghost predicate PrefixMatches(rows: seq<DriveRow>, items: seq<DriveSearchItem>) {
    |items| <= |rows| &&
    forall i | 0 <= i < |items| ::
      items[i].name == rows[i].visibleName &&
      items[i].itemType == KindText(rows[i].kind)
  }

  ghost predicate SuccessShape(r: DriveSearchRequest, before: SearchState, value: DriveSearchResult) {
    (before.activeAccount, r.query) in before.rowsBySearch &&
    value.query == r.query &&
    |value.results| ==
    (if |before.rowsBySearch[(before.activeAccount, r.query)]| < r.maxResults
     then |before.rowsBySearch[(before.activeAccount, r.query)]|
     else r.maxResults) &&
    value.totalReturned == |value.results| &&
    PrefixMatches(before.rowsBySearch[(before.activeAccount, r.query)], value.results)
  }

  ghost predicate SuccessTrace(r: DriveSearchRequest, effects: SearchEffects) {
    |effects.uiActions| >= 4 &&
    effects.uiActions[0] == NavigateTo("https://drive.google.com/drive/my-drive") &&
    effects.uiActions[1] == TypeSearch(r.query) &&
    effects.uiActions[2] == SubmitSearch &&
    effects.uiActions[3] == WaitForSearchView &&
    (forall i | 4 <= i < |effects.uiActions| :: effects.uiActions[i].ScrollSearchView?)
  }

  ghost predicate Contract(r: DriveSearchRequest, before: SearchState, after: SearchState, outcome: SearchOutcome, effects: SearchEffects) {
    Requires(r, before, effects) &&
    after == before &&
    effects.resultActions == [] &&
    (if effects.accountObservation.ControlAbsent? then
       outcome.AuthenticationRequired? &&
       effects.uiActions == [NavigateTo("https://drive.google.com/drive/my-drive")]
     else
       outcome.SearchSucceeded? &&
       SuccessTrace(r, effects) &&
       SuccessShape(r, before, outcome.value))
  }
}
