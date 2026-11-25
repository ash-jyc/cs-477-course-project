// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/OneDrive/onedrive_list_recent_files/onedrive_list_recent_files.py

module Contract_onedrive_list_recent_files_1d9b2167 {

  // Account data is an abstract snapshot of the signed-in user's default Recent grid.
  // Effects describe browser-visible actions, not a Playwright implementation.
  datatype Request = RecentRequest(maxResults: int)
  datatype Icon = FolderIcon | ExtensionTag(tag: string)
  datatype Location = RootFolder | LocationChip(chipText: string)
  datatype RecentRow = GridRow(rowName: string, rowIcon: Icon, openedText: string, ownerText: string, rowLocation: Location)
  datatype RecentItem = FileItem(itemName: string, fileType: string, modifiedAt: string, modifiedBy: string, location: string)
  datatype RecentResult = Listing(returnedMax: int, items: seq<RecentItem>, totalReturned: int)
  datatype Result = Success(payload: RecentResult) | InvalidLimit | GridTimeout | ExtractionFailure | BrowserFailure
  datatype AccountData = AccountView(homeRecent: seq<RecentRow>)
  datatype State = Snapshot(accounts: map<string, AccountData>, activeAccount: string, signedIn: bool, browserOpen: bool, pageUrl: string, recentHeading: bool, gridRows: seq<RecentRow>)
  datatype Effect = Navigate(target: string) | WaitForGrid | ReadGrid | ClickRow | OpenPreview | SwitchFilter | ChangeView | ScrollPastDefault | SignIn | CloseBrowser | WriteAccount(writeAccount: string)
  ghost function HomeUrl(): string { "https://microsoft-my.sharepoint.com/" }
  ghost function DefaultRequest(): Request { RecentRequest(20) }
  ghost function Limit(maxResults: int, available: int): int {
    if maxResults <= 0 then 0 else if maxResults < available then maxResults else available
  }
  ghost function FileType(icon: Icon): string {
    match icon
    case FolderIcon => "folder"
    case ExtensionTag(tag) => tag
  }
  ghost function LocationText(loc: Location): string {
    match loc
    case RootFolder => ""
    case LocationChip(chipText) => chipText
  }
  ghost function ItemOf(row: RecentRow): RecentItem {
    FileItem(row.rowName, FileType(row.rowIcon), row.openedText, row.ownerText, LocationText(row.rowLocation))
  }
  ghost predicate Requires(req: Request, before: State) {
    before.activeAccount in before.accounts && before.signedIn && before.browserOpen
  }
  ghost predicate Ready(before: State, after: State) {
    before.activeAccount in before.accounts &&
    after.pageUrl == HomeUrl() && after.recentHeading && |after.gridRows| > 0 &&
    after.gridRows == before.accounts[before.activeAccount].homeRecent
  }
  ghost predicate NoForbidden(effects: seq<Effect>) {
    forall e | e in effects ::
      !e.ClickRow? && !e.OpenPreview? && !e.SwitchFilter? &&
      !e.ChangeView? && !e.ScrollPastDefault? && !e.SignIn? &&
      !e.CloseBrowser? && !e.WriteAccount?
  }
  ghost predicate Frame(before: State, after: State, effects: seq<Effect>) {
    after.accounts == before.accounts &&
    after.activeAccount == before.activeAccount &&
    after.signedIn == before.signedIn &&
    after.browserOpen == before.browserOpen && NoForbidden(effects)
  }
  ghost predicate SuccessTerms(req: Request, before: State, after: State, result: Result) {
    result.Success? && req.maxResults > 0 && Ready(before, after) &&
    result.payload.returnedMax == req.maxResults &&
    result.payload.totalReturned == |result.payload.items| &&
    |result.payload.items| == Limit(req.maxResults, |after.gridRows|) &&
    (forall i | 0 <= i < |result.payload.items| && i < |after.gridRows| ::
       result.payload.items[i] == ItemOf(after.gridRows[i]))
  }
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effects: seq<Effect>) {
    Requires(req, before) && Frame(before, after, effects) &&
    (req.maxResults <= 0 ==> result.InvalidLimit? && effects == [] && after == before) &&
    (req.maxResults > 0 ==> !result.InvalidLimit?) &&
    (result.Success? ==> SuccessTerms(req, before, after, result) &&
                         Navigate(HomeUrl()) in effects && WaitForGrid in effects && ReadGrid in effects) &&
    (result.GridTimeout? ==> req.maxResults > 0 && !Ready(before, after)) &&
    (result.ExtractionFailure? ==> req.maxResults > 0) &&
    (result.BrowserFailure? ==> req.maxResults > 0)
  }
}
