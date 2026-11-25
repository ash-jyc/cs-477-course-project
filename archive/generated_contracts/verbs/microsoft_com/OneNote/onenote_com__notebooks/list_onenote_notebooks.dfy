// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/OneNote/onenote_com__notebooks/list_onenote_notebooks.py

module Contract_list_onenote_notebooks_d817aa62 {

  /* The DOM, header classification, and localStorage cache are abstract observations. This specifies their semantic projection, not browser automation. */
  datatype Column = NameColumn | OwnerColumn | TimeColumn | LocationColumn | OtherColumn
  datatype Row = RowData(cells: seq<string>)
  datatype Cache = CacheData(accountId: string, available: bool, urls: map<string,string>)
  datatype View = ViewData(accountId: string, route: string, tab: string, columns: seq<Column>, columnIndex: map<Column,int>, rows: seq<Row>, emptyPlaceholder: bool, accountButtonPresent: bool, accountButtonName: string, cache: Cache)
  datatype State = StateData(accountId: string, signedIn: bool, contents: map<string, map<string,string>>, view: View)
  datatype Request = RequestData(maxNotebooks: int)
  datatype Notebook = NotebookData(name: string, owner: string, location: string, modifiedAt: string, notebookUrl: string)
  datatype Outcome = Listed(userDisplayName: string, notebooks: seq<Notebook>, totalReturned: int) | InvalidMax | NotReady
  datatype Step = NavigateHome | NavigateClassic | WaitForShell | WaitForTable | ReadRowsAndCache | OpenNotebook | OpenOptions | SwitchTab | ChangeFilter | CreateNotebook | ShowAll | Login | CloseBrowser
  datatype Effects = EffectsData(steps: seq<Step>, homeRoute: string)
  ghost function ClassicUrl(): string { "https://onenote.cloud.microsoft/notebooks" }
  ghost predicate Requires(r: Request, s: State) { r.maxNotebooks > 0 && s.signedIn && s.accountId != "" }
  ghost predicate AllowedStep(x: Step) { x.NavigateHome? || x.NavigateClassic? || x.WaitForShell? || x.WaitForTable? || x.ReadRowsAndCache? }
  ghost predicate ReadOnlyEffects(e: Effects) { forall i | 0 <= i && i < |e.steps| :: AllowedStep(e.steps[i]) }
  ghost predicate PreservedState(before: State, after: State) { before.accountId == after.accountId && before.contents == after.contents }
  ghost predicate ValidView(v: View) {
    (forall c | c in v.columnIndex :: 0 <= v.columnIndex[c] && v.columnIndex[c] < |v.columns| && v.columns[v.columnIndex[c]] == c) &&
    (|v.rows| == 0 || NameColumn in v.columnIndex)
  }
  ghost predicate Loaded(v: View) { |v.rows| > 0 || v.emptyPlaceholder }
  ghost function Cell(v: View, row: Row, c: Column): string {
    if c in v.columnIndex && 0 <= v.columnIndex[c] && v.columnIndex[c] < |row.cells| then row.cells[v.columnIndex[c]] else ""
  }
  ghost function CacheUrl(v: View, name: string): string {
    if v.cache.available && v.cache.accountId == v.accountId && name in v.cache.urls then v.cache.urls[name] else ""
  }
  ghost function ProjectRow(v: View, row: Row): Notebook {
    NotebookData(Cell(v, row, NameColumn), Cell(v, row, OwnerColumn), Cell(v, row, LocationColumn), Cell(v, row, TimeColumn), CacheUrl(v, Cell(v, row, NameColumn)))
  }
  ghost function DisplayName(v: View): string { if v.accountButtonPresent then v.accountButtonName else "" }
  ghost function Count(limit: int, rows: seq<Row>): int { if limit < |rows| then limit else |rows| }
  ghost predicate SuccessResult(r: Request, v: View, out: Outcome) {
    out.Listed? && out.totalReturned == Count(r.maxNotebooks, v.rows) &&
    |out.notebooks| == Count(r.maxNotebooks, v.rows) && out.userDisplayName == DisplayName(v) &&
    (forall i | 0 <= i && i < |out.notebooks| :: out.notebooks[i] == ProjectRow(v, v.rows[i]))
  }
  ghost predicate SuccessTrace(e: Effects) {
    exists i, j, k, l | 0 <= i && i < |e.steps| && 0 <= j && j < |e.steps| && 0 <= k && k < |e.steps| && 0 <= l && l < |e.steps| && i < j && j < k && k < l ::
      e.steps[i] == NavigateHome && e.steps[j] == WaitForShell && e.steps[k] == WaitForTable && e.steps[l] == ReadRowsAndCache &&
      (e.homeRoute == ClassicUrl() || (exists m | 0 <= m && m < |e.steps| && j < m && m < k :: e.steps[m] == NavigateClassic))
  }
  ghost predicate Contract(r: Request, before: State, after: State, out: Outcome, e: Effects) {
    ReadOnlyEffects(e) && PreservedState(before, after) &&
    (if r.maxNotebooks <= 0 then out.InvalidMax? && after == before && |e.steps| == 0
     else if !Requires(r, before) then out.NotReady?
     else if out.Listed? then
       after.view.accountId == before.accountId && after.view.route == ClassicUrl() &&
       after.view.tab == "Recent" && Loaded(after.view) && ValidView(after.view) &&
       SuccessTrace(e) && SuccessResult(r, after.view, out)
     else out.NotReady?)
  }
}
