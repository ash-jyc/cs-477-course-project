// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/OneDrive/microsoft-my_sharepoint_com__metadata/get_onedrive_file_metadata.py

module Contract_get_onedrive_file_metadata_3d809264 {

  // Abstract browser observations and persistent OneDrive data; this does not simulate Playwright.
  datatype FolderChoice = MyFiles | FolderUrl(url: string)
  datatype Request = Request(fileName: string, folder: FolderChoice)
  datatype Activity = Created(who: string) | OtherActivity
  datatype ItemRecord = ItemRecord(displayName: string, isFolder: bool, paneType: string, rowTypeHint: string, paneSize: string, modifiedAt: string, modifiedByRow: string, createdAt: string, activity: seq<Activity>, pathSegments: seq<string>)
  datatype Result = Result(fileName: string, found: bool, name: string, fileType: string, size: string, modifiedAt: string, modifiedBy: string, createdAt: string, createdBy: string, location: string)
  datatype ErrorKind = InteractionError | ExtractionError
  datatype Outcome = Returned(value: Result) | Raised(problem: ErrorKind)
  datatype State = State(files: map<string, ItemRecord>, rows: map<string, seq<string>>, signedInUser: string, currentUrl: string, menuOpen: bool, paneOpen: bool)
  datatype Observation = Observation(scanned: seq<string>, scrollSteps: nat, selectedId: string, paneReady: bool, headerName: string, extractionError: bool)
  datatype Effect = Effect(viewedId: string, menuOpened: bool, paneOpened: bool, dismissAttempted: bool, openedFile: bool, edited: bool, downloaded: bool, shared: bool)

  ghost function TargetUrl(req: Request): string {
    if req.folder.MyFiles? then "https://microsoft-my.sharepoint.com/my" else req.folder.url
  }
  ghost predicate Space(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate Requires(req: Request) {
    exists i | 0 <= i < |req.fileName| :: !Space(req.fileName[i])
  }
  ghost predicate WellFormedObservation(s: State, req: Request, o: Observation) {
    o.scrollSteps <= 12 &&
    (if TargetUrl(req) in s.rows then
       forall i | 0 <= i < |o.scanned| :: o.scanned[i] in s.rows[TargetUrl(req)] && o.scanned[i] in s.files
     else |o.scanned| == 0)
  }
  ghost predicate Matched(s: State, req: Request, o: Observation) {
    exists i | 0 <= i < |o.scanned| ::
      o.scanned[i] in s.files && s.files[o.scanned[i]].displayName == req.fileName
  }
  ghost predicate SelectedMatches(s: State, req: Request, o: Observation) {
    o.selectedId in s.files && o.selectedId in o.scanned &&
    s.files[o.selectedId].displayName == req.fileName
  }
  ghost function PathText(parts: seq<string>): string
    decreases |parts|
  {
    if |parts| == 0 then ""
    else if |parts| == 1 then parts[0]
    else parts[0] + " > " + PathText(parts[1..])
  }
  ghost predicate LastCreationAt(feed: seq<Activity>, i: int) {
    0 <= i < |feed| && feed[i].Created? &&
    (forall j | i < j < |feed| :: !feed[j].Created?)
  }
  ghost function ResolveCreator(who: string, user: string): string {
    if who == "You" then user else who
  }
  ghost predicate CreatorValue(item: ItemRecord, user: string, value: string) {
    (exists i | 0 <= i < |item.activity| ::
       LastCreationAt(item.activity, i) &&
       value == ResolveCreator(item.activity[i].who, user)) ||
    ((forall i | 0 <= i < |item.activity| :: !item.activity[i].Created?) && value == "")
  }
  ghost predicate EmptyResult(req: Request, r: Result) {
    r.fileName == req.fileName && !r.found && r.name == "" &&
    r.fileType == "" && r.size == "" && r.modifiedAt == "" &&
    r.modifiedBy == "" && r.createdAt == "" &&
    r.createdBy == "" && r.location == ""
  }
  ghost predicate SuccessResult(s: State, req: Request, o: Observation, r: Result) {
    SelectedMatches(s, req, o) && o.paneReady && o.headerName == req.fileName &&
    r.fileName == req.fileName && r.found && r.name == o.headerName &&
    r.fileType == (if s.files[o.selectedId].paneType != "" then s.files[o.selectedId].paneType else s.files[o.selectedId].rowTypeHint) &&
    r.size == (if s.files[o.selectedId].isFolder then "" else s.files[o.selectedId].paneSize) &&
    r.modifiedAt == s.files[o.selectedId].modifiedAt &&
    r.modifiedBy == s.files[o.selectedId].modifiedByRow &&
    r.createdAt == s.files[o.selectedId].createdAt &&
    CreatorValue(s.files[o.selectedId], s.signedInUser, r.createdBy) &&
    r.location == PathText(s.files[o.selectedId].pathSegments)
  }
  // Returned branches describe completed navigation; raised interaction failures may occur earlier.
  ghost predicate Contract(req: Request, before: State, after: State, o: Observation, fx: Effect, out: Outcome) {
    Requires(req) && WellFormedObservation(before, req, o) &&
    after.files == before.files && after.rows == before.rows &&
    after.signedInUser == before.signedInUser &&
    !fx.openedFile && !fx.edited && !fx.downloaded && !fx.shared &&
    (if out.Returned? then
       after.currentUrl == TargetUrl(req) &&
       (if !Matched(before, req, o) then
          EmptyResult(req, out.value) && fx.viewedId == "" &&
          !fx.menuOpened && !fx.paneOpened &&
          after.menuOpen == before.menuOpen && after.paneOpen == before.paneOpen
        else if !o.paneReady || o.headerName != req.fileName then
          EmptyResult(req, out.value) && SelectedMatches(before, req, o) &&
          fx.viewedId == o.selectedId && fx.menuOpened && fx.paneOpened && fx.dismissAttempted
        else
          !o.extractionError && SuccessResult(before, req, o, out.value) &&
          fx.viewedId == o.selectedId && fx.menuOpened && fx.paneOpened && fx.dismissAttempted)
     else
       out.problem == InteractionError ||
       (out.problem == ExtractionError && Matched(before, req, o) &&
        SelectedMatches(before, req, o) && o.paneReady && o.extractionError &&
        fx.viewedId == o.selectedId && fx.dismissAttempted)) &&
    (Matched(before, req, o) && o.paneReady && o.headerName == req.fileName && o.extractionError && out.Returned? ==> false)
  }
}
