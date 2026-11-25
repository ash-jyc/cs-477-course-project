// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/OneDrive/microsoft-my_sharepoint_com__folder/list_onedrive_folder_contents.py

module Contract_list_onedrive_folder_contents_4a2dd4a1 {

  // Abstract folder views are the rows rendered by default after navigation.
  // Effects record actions issued by this verb; browser network activity is outside this model.
  datatype Request = Request(folderUrl: string, maxResults: int)
  datatype GridRow = GridRow(shownName: string, folderIcon: bool, iconFileType: string, nameFileType: string, shownModifiedAt: string, shownModifiedBy: string, shownSize: string)
  datatype Entry = Entry(entryName: string, itemType: string, fileType: string, modifiedAt: string, modifiedBy: string, sizeText: string)
  datatype Result = Result(resultFolderUrl: string, resultMaxResults: int, items: seq<Entry>, totalReturned: int)
  datatype FolderView = ViewReady(rows: seq<GridRow>) | ViewTimeout | ViewExtractionError | ViewNavigationError
  datatype State = State(accountId: string, signedIn: bool, observedViews: map<string, FolderView>, sortChoice: string, columns: seq<string>)
  datatype Effect = GoTo(exactUrl: string) | FileOpened | FilePreviewed | FileDownloaded | FileRenamed | FileDeleted | FileReordered | FileShared | ProfileOpened | SortChanged | ColumnsChanged | Scrolled
  datatype Outcome = Listed(listedValue: Result) | BadLimit | BadUrl | NavigationError | GridTimeout | ExtractionError

  ghost predicate Blank(s: string) {
    forall i | 0 <= i < |s| :: s[i] == ' ' || s[i] == '\t' || s[i] == '\n' || s[i] == '\r'
  }

  // iconFileType and nameFileType are normalized UI observations; raw DOM parsing is outside this abstraction.
  ghost function EntryOf(r: GridRow): Entry {
    Entry(r.shownName,
          if r.folderIcon then "folder" else "file",
          if r.folderIcon then "" else if r.iconFileType != "" then r.iconFileType else r.nameFileType,
          r.shownModifiedAt, r.shownModifiedBy,
          if r.folderIcon then "" else r.shownSize)
  }

  ghost predicate ResultMatches(req: Request, rows: seq<GridRow>, r: Result) {
    r.resultFolderUrl == req.folderUrl &&
    r.resultMaxResults == req.maxResults &&
    r.totalReturned == |r.items| &&
    |r.items| <= req.maxResults &&
    |r.items| <= |rows| &&
    (|r.items| == req.maxResults || |r.items| == |rows|) &&
    (forall i | 0 <= i < |r.items| && i < |rows| :: r.items[i] == EntryOf(rows[i]))
  }

  ghost predicate NoForbiddenEffects(effects: seq<Effect>) {
    forall i | 0 <= i < |effects| :: effects[i].GoTo?
  }

  // A valid request needs an authenticated page and a modeled observation for its exact URL.
  ghost predicate Requires(req: Request, before: State) {
    before.signedIn && before.accountId != "" &&
    (req.maxResults <= 0 || Blank(req.folderUrl) || req.folderUrl in before.observedViews)
  }

  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, effects: seq<Effect>) {
    Requires(req, before) &&
    after == before &&
    NoForbiddenEffects(effects) &&
    (if req.maxResults <= 0 then
       outcome.BadLimit? && effects == []
     else if Blank(req.folderUrl) then
       outcome.BadUrl? && effects == []
     else
       req.folderUrl in before.observedViews &&
       effects == [GoTo(req.folderUrl)] &&
       (match before.observedViews[req.folderUrl]
        case ViewReady(rows) => outcome.Listed? && ResultMatches(req, rows, outcome.listedValue)
        case ViewTimeout => outcome.GridTimeout?
        case ViewExtractionError => outcome.ExtractionError?
        case ViewNavigationError => outcome.NavigationError?))
  }
}
