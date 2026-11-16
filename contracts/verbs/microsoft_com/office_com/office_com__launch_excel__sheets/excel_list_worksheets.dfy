// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_excel__sheets/excel_list_worksheets.py

module Contract_excel_list_worksheets_e2510bcf {

  // DOM names are normalized at the observation boundary: aria and title values are trimmed; text also collapses whitespace.
  // This models observable workbook state and effects, not Playwright's polling implementation.
  datatype Sheet = Sheet(sheetId: string, storedName: string, hidden: bool)
  datatype DomTab = DomTab(tabSheetId: string, ariaName: string, titleName: string, textName: string, selectedAttr: string, inScrollWindow: bool)
  datatype Workbook = Workbook(workbookId: string, sheets: map<string, Sheet>)
  datatype State = State(workbooks: map<string, Workbook>, pageUrl: string, signedInUrls: set<string>)
  datatype Observation = Observation(observedWorkbookId: string, frameAttached: bool, gridPresent: bool, stripPresent: bool, tabs: seq<DomTab>)
  datatype Request = Request(workbookUrl: string)
  datatype ExcelWorksheet = ExcelWorksheet(name: string, isActive: bool, index: int)
  datatype ExcelWorksheetsResult = ExcelWorksheetsResult(workbookUrl: string, sheets: seq<ExcelWorksheet>, totalSheets: int)
  datatype Outcome = Returned(value: ExcelWorksheetsResult) | RejectedUrl | NavigationFailed | ViewerTimedOut | ExtractionFailed
  datatype Effect = Navigate(targetUrl: string) | Probe(probedUrl: string) | Extract(extractedUrl: string) | EditCell | ChangeSheets | SelectSheet | OpenTabMenu | ScrollStrip | Login | CloseBrowser

  ghost predicate Requires(req: Request) {
    exists i | 0 <= i < |req.workbookUrl| ::
      req.workbookUrl[i] != ' ' && req.workbookUrl[i] != '\t' &&
      req.workbookUrl[i] != '\r' && req.workbookUrl[i] != '\n'
  }

  ghost function TabName(tab: DomTab): string {
    if tab.ariaName != "" then tab.ariaName
    else if tab.titleName != "" then tab.titleName
    else tab.textName
  }

  ghost predicate Ready(obs: Observation) {
    obs.frameAttached && obs.gridPresent && obs.stripPresent &&
    exists i | 0 <= i < |obs.tabs| :: TabName(obs.tabs[i]) != ""
  }

  ghost predicate TabsBelongToWorkbook(wb: Workbook, obs: Observation) {
    obs.observedWorkbookId == wb.workbookId &&
    forall i | 0 <= i < |obs.tabs| ::
      obs.tabs[i].tabSheetId in wb.sheets &&
      !wb.sheets[obs.tabs[i].tabSheetId].hidden
  }

  ghost predicate ResultMatches(req: Request, obs: Observation, result: ExcelWorksheetsResult) {
    result.workbookUrl == req.workbookUrl &&
    result.totalSheets == |result.sheets| &&
    |result.sheets| == |obs.tabs| &&
    forall i | 0 <= i < |obs.tabs| ::
      result.sheets[i].name == TabName(obs.tabs[i]) &&
      result.sheets[i].isActive == (obs.tabs[i].selectedAttr == "true") &&
      result.sheets[i].index == i
  }

  ghost predicate SafeEffects(req: Request, effects: seq<Effect>) {
    |effects| >= 1 && effects[0] == Navigate(req.workbookUrl) &&
    forall i | 1 <= i < |effects| ::
      effects[i] == Probe(req.workbookUrl) || effects[i] == Extract(req.workbookUrl)
  }

  ghost predicate Contract(req: Request, before: State, after: State, out: Outcome, effects: seq<Effect>, obs: Observation) {
    before.workbooks == after.workbooks &&
    before.signedInUrls == after.signedInUrls &&
    (if !Requires(req) then
       out.RejectedUrl? && after.pageUrl == before.pageUrl && effects == []
     else
       SafeEffects(req, effects) && !out.RejectedUrl? &&
       (out.NavigationFailed? || after.pageUrl == req.workbookUrl) &&
       (out.Returned? ==>
          req.workbookUrl in before.workbooks &&
          Ready(obs) &&
          TabsBelongToWorkbook(before.workbooks[req.workbookUrl], obs) &&
          Probe(req.workbookUrl) in effects && Extract(req.workbookUrl) in effects &&
          ResultMatches(req, obs, out.value)) &&
       (out.ViewerTimedOut? ==> !Ready(obs) && Probe(req.workbookUrl) in effects) &&
       (out.ExtractionFailed? ==> Ready(obs) && Extract(req.workbookUrl) in effects))
  }
}
