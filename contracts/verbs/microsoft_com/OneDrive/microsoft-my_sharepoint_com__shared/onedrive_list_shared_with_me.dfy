// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/OneDrive/microsoft-my_sharepoint_com__shared/onedrive_list_shared_with_me.py

module Contract_onedrive_list_shared_with_me_c17eb05d {

  // Rendered rows are a snapshot for the active signed-in account. Text fields and icon tags are observations at the DOM boundary; this module does not model a browser.
  datatype Request = Request(max_results: int)
  datatype Icon = FolderIcon | GenericIcon | ExtensionIcon(extensionTag: string)
  datatype GridRow = GridRow(hasFourCells: bool, hasNameButton: bool, nameTitle: string, nameVisible: string, icon: Icon, dateText: string, hasProfileButton: bool, profileText: string, profileLabelSuffix: string, byCellText: string, hasLocationChip: bool, locationText: string, locationLabelSuffix: string)
  datatype SharedItem = SharedItem(name: string, file_type: string, shared_at: string, shared_by: string, location: string)
  datatype Result = Result(echoMax: int, items: seq<SharedItem>, totalReturned: int)
  datatype Outcome = Listed(listedResult: Result) | InvalidLimit | RetrievalFailed
  datatype Observation = Loaded(observedAccount: string, rawRows: seq<GridRow>, eligiblePositions: seq<nat>) | GridUnavailable | ExtractionError
  datatype State = State(activeAccount: string, sharedRows: map<string, seq<GridRow>>, durableRecords: map<string, seq<string>>, sortOrders: map<string, string>)
  datatype Event = Navigate(target: string) | WaitForGrid | InspectGrid(account: string) | ClickRow | OpenPreview | OpenProfile | SetSort | ScrollBeyondGrid | Login | CloseBrowser | WriteOneDrive

  ghost function DefaultRequest(): Request { Request(20) }
  ghost function ChosenName(r: GridRow): string { if r.nameTitle != "" then r.nameTitle else r.nameVisible }
  ghost function FileType(icon: Icon): string { if icon.FolderIcon? then "folder" else if icon.GenericIcon? then "" else icon.extensionTag }
  ghost function SharedBy(r: GridRow): string { if !r.hasProfileButton then r.byCellText else if r.profileText != "" then r.profileText else r.profileLabelSuffix }
  ghost function Location(r: GridRow): string { if !r.hasLocationChip then "" else if r.locationText != "" then r.locationText else r.locationLabelSuffix }
  ghost function ItemFromRow(r: GridRow): SharedItem { SharedItem(ChosenName(r), FileType(r.icon), r.dateText, SharedBy(r), Location(r)) }
  ghost predicate Eligible(r: GridRow) { r.hasFourCells && r.hasNameButton && ChosenName(r) != "" }
  ghost predicate SelectedIndices(rows: seq<GridRow>, positions: seq<nat>) {
    (forall j | 0 <= j < |positions| :: positions[j] < |rows| && Eligible(rows[positions[j]]) && (j == 0 || positions[j-1] < positions[j])) &&
    (forall i | 0 <= i < |rows| && Eligible(rows[i]) :: exists j | 0 <= j < |positions| :: positions[j] == i)
  }
  ghost function TakeCount(limit: int, available: nat): nat { if limit <= 0 then 0 else if limit < available then limit else available }
  ghost function ListedItems(rows: seq<GridRow>, positions: seq<nat>, limit: int): seq<SharedItem>
    requires SelectedIndices(rows, positions)
  { seq(TakeCount(limit, |positions|), i requires 0 <= i < TakeCount(limit, |positions|) => ItemFromRow(rows[positions[i]])) }

  ghost predicate SafeEffects(events: seq<Event>) { forall e | e in events :: e.Navigate? || e.WaitForGrid? || e.InspectGrid? }
  ghost predicate SharedDestination(events: seq<Event>) {
    (exists e | e in events :: e.Navigate? && e.target == "https://microsoft-my.sharepoint.com/shared") &&
    (forall e | e in events && e.Navigate? :: e.target == "https://microsoft-my.sharepoint.com/shared")
  }
  ghost predicate AccountReads(events: seq<Event>, accountId: string) {
    (forall e | e in events && e.InspectGrid? :: e.account == accountId)
  }
  ghost predicate ReadOccurred(events: seq<Event>, accountId: string) { exists e | e in events :: e.InspectGrid? && e.account == accountId }
  ghost predicate Requires(req: Request, before: State) { before.activeAccount != "" }

  ghost predicate Contract(req: Request, before: State, after: State, observation: Observation, outcome: Outcome, events: seq<Event>) {
    Requires(req, before) && after == before && SafeEffects(events) && AccountReads(events, before.activeAccount) &&
    (if req.max_results <= 0 then outcome.InvalidLimit? && events == []
     else SharedDestination(events) &&
          (if observation.Loaded? then
             observation.observedAccount == before.activeAccount &&
             before.activeAccount in before.sharedRows &&
             observation.rawRows == before.sharedRows[before.activeAccount] &&
             SelectedIndices(observation.rawRows, observation.eligiblePositions) &&
             (if |observation.eligiblePositions| == 0 then outcome.RetrievalFailed?
              else outcome.Listed? && ReadOccurred(events, before.activeAccount) &&
                   outcome.listedResult.echoMax == req.max_results &&
                   outcome.listedResult.items == ListedItems(observation.rawRows, observation.eligiblePositions, req.max_results) &&
                   outcome.listedResult.totalReturned == |outcome.listedResult.items|)
           else outcome.RetrievalFailed?))
  }
}
