// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_excel__read_cell/excel_read_cell.py

module Contract_excel_read_cell_61f3c50c {

  // Workbook contents and viewer observations are abstract domain state, not browser code.
  datatype Request = Request(requestedUrl: string, requestedSheet: string, requestedCell: string)
  datatype CellData = CellData(displayed: string, barText: string)
  datatype SheetData = SheetData(cells: map<string, CellData>)
  datatype Workbook = Workbook(tabs: seq<string>, sheets: map<string, SheetData>)
  datatype State = State(books: map<string, Workbook>, signedIn: set<string>, pageUrl: string, selectedSheet: string, selectedCell: string, browserOpen: bool)
  datatype Result = Result(returnedUrl: string, returnedSheet: string, returnedCell: string, displayedValue: string, formula: string)
  datatype Outcome = Returned(value: Result) | BadInput | ViewerTimedOut | SheetMissing(available: seq<string>) | SheetTimedOut | CellTimedOut | InteractionFailed
  datatype Action = Navigate(url: string) | ClickTab(tabName: string) | EnterNameBox(address: string)
  datatype Effect = Effect(actions: seq<Action>, loadedSheet: string, readoutParts: seq<string>, formulaBarText: string)

  ghost predicate TrimChar(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate UpperChar(c: char, u: char) {
    (u == c && !(c in "abcdefghijklmnopqrstuvwxyz")) ||
    (exists i | 0 <= i < 26 :: c == "abcdefghijklmnopqrstuvwxyz"[i] && u == "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[i])
  }
  ghost predicate Normalized(raw: string, upper: string) {
    exists lo: int, hi: int {:trigger raw[lo..hi]} | 0 <= lo <= hi <= |raw| ::
      |upper| == hi - lo &&
      (forall i | 0 <= i < lo :: TrimChar(raw[i])) &&
      (forall i | hi <= i < |raw| :: TrimChar(raw[i])) &&
      (forall i | 0 <= i < |upper| && lo + i < |raw| :: UpperChar(raw[lo + i], upper[i]))
  }
  ghost predicate SingleA1(a: string) {
    exists k: int | 1 <= k <= 3 && k < |a| && |a| - k <= 7 ::
      (forall i | 0 <= i < k :: a[i] in "ABCDEFGHIJKLMNOPQRSTUVWXYZ") &&
      a[k] in "123456789" &&
      (forall i | k + 1 <= i < |a| :: a[i] in "0123456789")
  }
  ghost predicate NonBlank(s: string) { exists i | 0 <= i < |s| :: !TrimChar(s[i]) }
  ghost predicate Requires(req: Request) {
    NonBlank(req.requestedUrl) && |req.requestedSheet| > 0 &&
    (exists a: string :: Normalized(req.requestedCell, a) && SingleA1(a))
  }
  ghost predicate SameCellPart(part: string, a: string) {
    |part| == |a| && (forall i | 0 <= i < |a| && i < |part| :: UpperChar(part[i], a[i]))
  }
  ghost predicate DotJoin(parts: seq<string>, end: int, joined: string) {
    0 <= end <= |parts| &&
    (exists prefixes: seq<string> :: |prefixes| == end + 1 && prefixes[0] == "" &&
                                     (forall i | 0 <= i < end && i + 1 < |prefixes| ::
                                        prefixes[i + 1] == (if i == 0 then parts[i] else prefixes[i] + " . " + parts[i])) &&
                                     joined == prefixes[end])
  }
  ghost predicate ParsedDisplay(parts: seq<string>, a: string, sheet: string, value: string) {
    exists idx: int | 0 <= idx < |parts| ::
      SameCellPart(parts[idx], a) &&
      (forall j | idx < j < |parts| :: !SameCellPart(parts[j], a)) &&
      DotJoin(parts, if idx > 0 && parts[idx - 1] == sheet then idx - 1 else idx, value)
  }
  ghost function FormulaFromBar(bar: string): string { if |bar| > 0 && bar[0] == '=' then bar else "" }
  ghost function CellAt(w: Workbook, sheet: string, a: string): CellData {
    if sheet in w.sheets && a in w.sheets[sheet].cells then w.sheets[sheet].cells[a] else CellData("", "")
  }
  ghost predicate Frame(before: State, after: State) {
    after.books == before.books && after.signedIn == before.signedIn && after.browserOpen == before.browserOpen
  }
  ghost predicate ClickedSheet(e: Effect, sheet: string) {
    exists i | 0 <= i < |e.actions| :: e.actions[i] == ClickTab(sheet)
  }
  ghost predicate Trace(req: Request, a: string, e: Effect) {
    (|e.actions| == 0 || e.actions[0] == Navigate(req.requestedUrl)) &&
    (forall i | 1 <= i < |e.actions| ::
       e.actions[i] == ClickTab(req.requestedSheet) ||
       e.actions[i] == EnterNameBox(a) ||
       e.actions[i] == EnterNameBox(if a == "A1" then "B1" else "A1")) &&
    (forall i | 0 <= i < |e.actions| ::
       e.actions[i] == ClickTab(req.requestedSheet) ==>
         (forall j | i + 1 <= j < |e.actions| :: e.actions[j] != ClickTab(req.requestedSheet)))
  }
  ghost predicate Success(req: Request, before: State, after: State, value: Result, e: Effect, a: string) {
    req.requestedUrl in before.books && req.requestedUrl in before.signedIn &&
    req.requestedSheet in before.books[req.requestedUrl].tabs &&
    req.requestedSheet in before.books[req.requestedUrl].sheets &&
    (ClickedSheet(e, req.requestedSheet) <==> e.loadedSheet != req.requestedSheet) &&
    |e.actions| > 0 && e.actions[|e.actions| - 1] == EnterNameBox(a) &&
    after.pageUrl == req.requestedUrl && after.selectedSheet == req.requestedSheet && after.selectedCell == a &&
    value.returnedUrl == req.requestedUrl && value.returnedSheet == req.requestedSheet && value.returnedCell == a &&
    e.formulaBarText == CellAt(before.books[req.requestedUrl], req.requestedSheet, a).barText &&
    value.formula == FormulaFromBar(e.formulaBarText) &&
    ParsedDisplay(e.readoutParts, a, req.requestedSheet, value.displayedValue) &&
    value.displayedValue == CellAt(before.books[req.requestedUrl], req.requestedSheet, a).displayed
  }
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, e: Effect) {
    Frame(before, after) &&
    (if !Requires(req) then outcome.BadInput? && after == before && e.actions == []
     else exists a: string :: Normalized(req.requestedCell, a) && SingleA1(a) && Trace(req, a, e) &&
                              (if outcome.Returned? then Success(req, before, after, outcome.value, e, a)
                               else if outcome.SheetMissing? then
                                 req.requestedUrl in before.books &&
                                 req.requestedSheet !in before.books[req.requestedUrl].tabs &&
                                 outcome.available == before.books[req.requestedUrl].tabs &&
                                 e.actions == [Navigate(req.requestedUrl)] && after.pageUrl == req.requestedUrl
                               else if outcome.ViewerTimedOut? then
                                 e.actions == [Navigate(req.requestedUrl)] && after.pageUrl == req.requestedUrl
                               else if outcome.SheetTimedOut? then
                                 req.requestedUrl in before.books && req.requestedSheet in before.books[req.requestedUrl].tabs &&
                                 e.loadedSheet != req.requestedSheet && ClickedSheet(e, req.requestedSheet)
                               else if outcome.CellTimedOut? then
                                 req.requestedUrl in before.books && req.requestedSheet in before.books[req.requestedUrl].tabs &&
                                 (exists i | 0 <= i < |e.actions| :: e.actions[i] == EnterNameBox(a))
                               else outcome.InteractionFailed?))
  }
}
