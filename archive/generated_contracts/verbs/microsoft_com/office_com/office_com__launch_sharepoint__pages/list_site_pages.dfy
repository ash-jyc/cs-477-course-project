// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_sharepoint__pages/list_site_pages.py

module Contract_list_site_pages_f050240b {

  // Grid snapshots and action traces are abstract observations, not a browser implementation.
  // encodedFilename records the browser's observed encodeURIComponent output.
  datatype Request = Request(siteUrl: string, maxResults: int)
  datatype SitePage = SitePage(title: string, modifiedAt: string, modifiedBy: string, url: string)
  datatype ListResult = ListResult(siteUrlEcho: string, maxResultsEcho: int, pages: seq<SitePage>, totalReturned: int)
  datatype FailureKind = NavigationFailure | GridTimeout | ExtractionFailure | ObservationFailure
  datatype Outcome = Listed(value: ListResult) | Failed(problem: FailureKind)
  datatype Row = Row(filename: string, modifiedText: string, editorText: string, encodedFilename: string)
  datatype Library = Library(origin: string, listUrl: string, displayRows: seq<Row>)
  datatype State = State(sites: map<string, Library>, browserId: string, browserOpen: bool, signedIn: bool)
  datatype Grid = Grid(rows: seq<Row>, scrollHeight: int)
  datatype ScrollStep = ScrollStep(afterGrid: Grid, waitMs: int)
  datatype Action = Navigate(target: string) | Pause(ms: int) | ObserveGrid | ClickPage | OpenHero | ChangeView | ChangeOrder | Login | WriteSite | CloseBrowser
  datatype Effects = Effects(actions: seq<Action>, initialGrid: Grid, scrollSteps: seq<ScrollStep>, finalGrid: Grid, gridPollMs: int, settleMs: int)

  ghost predicate White(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate NonBlank(s: string) { exists i: int :: 0 <= i < |s| && !White(s[i]) }
  ghost predicate Requires(r: Request, before: State) { NonBlank(r.siteUrl) && r.maxResults > 0 && before.browserOpen && before.signedIn }

  // The root ends before the first query or fragment, with outer space and trailing slashes removed.
  ghost predicate SiteRoot(raw: string, root: string) {
    exists a: int, b: int, c: int, d: int {:trigger raw[a..d], raw[..b], raw[..c]} ::
      0 <= a < d <= c <= b <= |raw| && root == raw[a..d] &&
      (forall i: int | 0 <= i < a :: White(raw[i])) &&
      (forall i: int | b <= i < |raw| :: White(raw[i])) &&
      !White(raw[a]) && !White(raw[b-1]) &&
      (forall i: int | a <= i < c :: raw[i] != '#' && raw[i] != '?') &&
      (c == b || raw[c] == '#' || raw[c] == '?') &&
      (forall i: int | d <= i < c :: raw[i] == '/') && raw[d-1] != '/'
  }
  ghost predicate ViewTarget(raw: string, target: string) {
    exists root: string :: SiteRoot(raw, root) && target == root + "/SitePages/Forms/AllPages.aspx"
  }
  ghost predicate SafeActions(r: Request, e: Effects) {
    (forall a: Action | a in e.actions :: a.Navigate? || a.Pause? || a == ObserveGrid) &&
    (forall a: Action | a in e.actions && a.Navigate? :: a.target == r.siteUrl || ViewTarget(r.siteUrl, a.target))
  }
  ghost predicate HasViewNavigation(r: Request, e: Effects) {
    exists a: Action :: a in e.actions && a.Navigate? && ViewTarget(r.siteUrl, a.target)
  }
  ghost predicate NavigationSuccess(r: Request, e: Effects) {
    |e.actions| >= 4 && e.actions[0] == Navigate(r.siteUrl) &&
    e.actions[1] == Pause(2000) && e.actions[2].Navigate? &&
    ViewTarget(r.siteUrl, e.actions[2].target) && e.actions[3] == Pause(1500) &&
    (forall i: int | 0 <= i < |e.actions| && e.actions[i].Navigate? :: i == 0 || i == 2)
  }
  ghost predicate AbsoluteOrigin(s: string) {
    (|s| >= 8 && s[..8] == "https://") || (|s| >= 7 && s[..7] == "http://")
  }
  ghost predicate PageFrom(p: SitePage, row: Row, lib: Library) {
    p.title == row.filename && p.modifiedAt == row.modifiedText &&
    p.modifiedBy == row.editorText &&
    p.url == lib.origin + lib.listUrl + "/" + row.encodedFilename
  }
  ghost predicate Selected(rows: seq<Row>, pages: seq<SitePage>, limit: int, lib: Library) {
    exists positions: seq<int> ::
      |positions| == |pages| && |pages| <= limit &&
      (forall k: int | 0 <= k < |positions| ::
         0 <= positions[k] < |rows| && rows[positions[k]].filename != "" &&
         PageFrom(pages[k], rows[positions[k]], lib)) &&
      (forall k: int | 0 <= k < |positions| && k + 1 < |positions| :: positions[k] < positions[k+1]) &&
      (forall i: int | 0 <= i < |rows| && rows[i].filename != "" ::
         i in positions || (|positions| == limit && |positions| > 0 && positions[|positions|-1] < i))
  }
  ghost predicate Extends(a: Grid, b: Grid) {
    |a.rows| <= |b.rows| && a.rows == b.rows[..|a.rows|]
  }
  ghost predicate FromLibrary(g: Grid, lib: Library) {
    |g.rows| <= |lib.displayRows| && g.rows == lib.displayRows[..|g.rows|]
  }
  ghost predicate ScrollDiscipline(r: Request, e: Effects, lib: Library) {
    |e.scrollSteps| <= 15 && FromLibrary(e.initialGrid, lib) && FromLibrary(e.finalGrid, lib) &&
    (forall i: int | 0 <= i < |e.scrollSteps| ::
       e.scrollSteps[i].waitMs == 1500 && FromLibrary(e.scrollSteps[i].afterGrid, lib) &&
       (if i == 0 then Extends(e.initialGrid, e.scrollSteps[i].afterGrid)
        else Extends(e.scrollSteps[i-1].afterGrid, e.scrollSteps[i].afterGrid))) &&
    e.finalGrid == (if |e.scrollSteps| == 0 then e.initialGrid else e.scrollSteps[|e.scrollSteps|-1].afterGrid) &&
    (|e.initialGrid.rows| >= r.maxResults ==> |e.scrollSteps| == 0) &&
    (forall i: int | 0 <= i < |e.scrollSteps| && i + 1 < |e.scrollSteps| ::
       |e.scrollSteps[i].afterGrid.rows| < r.maxResults) &&
    ((|e.finalGrid.rows| < r.maxResults && |e.scrollSteps| < 15) ==>
       |e.scrollSteps| >= 3 &&
       e.scrollSteps[|e.scrollSteps|-1].afterGrid.scrollHeight == e.scrollSteps[|e.scrollSteps|-2].afterGrid.scrollHeight &&
       e.scrollSteps[|e.scrollSteps|-2].afterGrid.scrollHeight == e.scrollSteps[|e.scrollSteps|-3].afterGrid.scrollHeight)
  }
  ghost predicate Success(r: Request, before: State, e: Effects, value: ListResult) {
    NavigationSuccess(r, e) && 0 <= e.gridPollMs <= 30000 && e.settleMs == 1200 &&
    |e.initialGrid.rows| > 0 &&
    (exists root: string :: SiteRoot(r.siteUrl, root) && root in before.sites &&
                            AbsoluteOrigin(before.sites[root].origin) &&
                            |before.sites[root].listUrl| > 0 && before.sites[root].listUrl[0] == '/' &&
                            ScrollDiscipline(r, e, before.sites[root]) &&
                            Selected(e.finalGrid.rows, value.pages, r.maxResults, before.sites[root])) &&
    value.siteUrlEcho == r.siteUrl && value.maxResultsEcho == r.maxResults &&
    value.totalReturned == |value.pages|
  }
  ghost predicate Failure(r: Request, e: Effects, problem: FailureKind) {
    problem == NavigationFailure ||
    (problem == GridTimeout && HasViewNavigation(r, e) && |e.initialGrid.rows| == 0 && e.gridPollMs >= 30000) ||
    (problem == ExtractionFailure && HasViewNavigation(r, e) && |e.initialGrid.rows| > 0) ||
    (problem == ObservationFailure && |e.actions| > 0)
  }
  // The frame and forbidden-action rules apply on success and every failure.
  ghost predicate Contract(r: Request, before: State, after: State, outcome: Outcome, e: Effects) {
    Requires(r, before) && after.sites == before.sites &&
    after.browserId == before.browserId && after.browserOpen == before.browserOpen &&
    after.signedIn == before.signedIn && SafeActions(r, e) &&
    (if outcome.Listed? then Success(r, before, e, outcome.value)
     else Failure(r, e, outcome.problem))
  }
}
