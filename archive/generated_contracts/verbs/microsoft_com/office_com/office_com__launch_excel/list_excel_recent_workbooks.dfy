// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_excel/list_excel_recent_workbooks.py

module Contract_list_excel_recent_workbooks_69af548e {

  // Abstract rows represent real, initially loaded Recent rows in document order.
  // Browser actions describe observable effects, not Playwright or React-fiber execution.
  datatype WorkbookUrl = MissingUrl | FoundUrl(urlResourceId: string, link: string)
  datatype RecentRow = RecentRow(resourceId: string, nameText: string, openedText: string, activityText: string, locationText: string, workbookUrl: WorkbookUrl)
  datatype Request = ExcelRecentsRequest(maxResults: int)
  datatype Workbook = Workbook(name: string, modifiedAt: string, modifiedBy: string, location: string, url: string)
  datatype Result = ExcelRecentsResult(maxResults: int, workbooks: seq<Workbook>, totalReturned: int)
  datatype Failure = BadLimit | RegionTimeout | ExtractionFailed | NavigationFailed
  datatype Outcome = Returned(value: Result) | Failed(cause: Failure)
  datatype Region = Pending | Empty | Populated
  datatype BrowserAction = NavigateLaunch | RedirectExcel | WaitPage | WaitRegion | InspectTable | OpenWorkbook(target: string) | HoverWorkbook(target: string) | SwitchWorkbookTab(tabName: string) | ScrollRecent(amount: int) | ChangeOfficeHome | SignIn | CloseBrowser
  datatype Effects = ActionLog(actions: seq<BrowserAction>)
  datatype State = ObservedState(activeAccount: string, officeHome: map<string, seq<RecentRow>>, pageAccount: string, rows: seq<RecentRow>, region: Region, pageUrl: string, selectedTab: string, scrollOffset: int, openedWorkbookUrls: set<string>, browserOpen: bool)

  ghost function DefaultRequest(): Request { ExcelRecentsRequest(20) }

  ghost predicate Requires(req: Request, before: State) {
    before.browserOpen && before.activeAccount != ""
  }

  ghost function RowUrl(row: RecentRow): string {
    if row.workbookUrl.FoundUrl? then row.workbookUrl.link else ""
  }

  ghost function ReturnCount(req: Request, after: State): int {
    if req.maxResults < |after.rows| then req.maxResults else |after.rows|
  }

  ghost predicate PreservedState(before: State, after: State) {
    after.activeAccount == before.activeAccount &&
    after.officeHome == before.officeHome &&
    after.selectedTab == before.selectedTab &&
    after.scrollOffset == before.scrollOffset &&
    after.openedWorkbookUrls == before.openedWorkbookUrls &&
    after.browserOpen == before.browserOpen
  }

  ghost predicate ReadOnlyActions(effects: Effects) {
    forall i | 0 <= i < |effects.actions| ::
      effects.actions[i].NavigateLaunch? ||
      effects.actions[i].RedirectExcel? ||
      effects.actions[i].WaitPage? ||
      effects.actions[i].WaitRegion? ||
      effects.actions[i].InspectTable?
  }

  ghost predicate WaitedForRegion(effects: Effects) {
    exists i | 0 <= i < |effects.actions| :: effects.actions[i].WaitRegion?
  }

  ghost predicate InspectedTable(effects: Effects) {
    exists i | 0 <= i < |effects.actions| :: effects.actions[i].InspectTable?
  }

  ghost predicate TerminalView(before: State, after: State) {
    after.pageAccount == before.activeAccount &&
    after.pageAccount in after.officeHome &&
    after.rows == after.officeHome[after.pageAccount] &&
    (after.region.Empty? || after.region.Populated?) &&
    (after.region.Empty? ==> |after.rows| == 0) &&
    (after.region.Populated? ==> |after.rows| > 0) &&
    (forall i | 0 <= i < |after.rows| ::
       after.rows[i].resourceId != "" &&
       after.rows[i].nameText != "" &&
       (after.rows[i].workbookUrl.FoundUrl? ==>
          after.rows[i].workbookUrl.urlResourceId == after.rows[i].resourceId &&
          after.rows[i].workbookUrl.link != ""))
  }

  ghost predicate ReturnedRows(req: Request, after: State, result: Result) {
    result.maxResults == req.maxResults &&
    result.totalReturned == |result.workbooks| &&
    |result.workbooks| == ReturnCount(req, after) &&
    (forall i | 0 <= i < |result.workbooks| && i < |after.rows| ::
       result.workbooks[i].name == after.rows[i].nameText &&
       result.workbooks[i].modifiedAt == after.rows[i].openedText &&
       result.workbooks[i].modifiedBy == after.rows[i].activityText &&
       result.workbooks[i].location == after.rows[i].locationText &&
       result.workbooks[i].url == RowUrl(after.rows[i]))
  }

  // Conditional on an existing signed-in session; the harness owns CDP attachment.
  // Page observation may change, while Office data and user browser state persist.
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, effects: Effects) {
    Requires(req, before) &&
    PreservedState(before, after) &&
    ReadOnlyActions(effects) &&
    (if req.maxResults <= 0 then
       outcome.Failed? && outcome.cause.BadLimit? &&
       after == before && |effects.actions| == 0
     else
       |effects.actions| > 0 && effects.actions[0].NavigateLaunch? &&
       (if outcome.Returned? then
          TerminalView(before, after) &&
          WaitedForRegion(effects) &&
          (after.region.Populated? ==> InspectedTable(effects)) &&
          ReturnedRows(req, after, outcome.value)
        else
          (outcome.cause.RegionTimeout? && after.region.Pending? && WaitedForRegion(effects)) ||
          (outcome.cause.ExtractionFailed? && after.region.Populated? && WaitedForRegion(effects) && InspectedTable(effects)) ||
          outcome.cause.NavigationFailed?))
  }
}
