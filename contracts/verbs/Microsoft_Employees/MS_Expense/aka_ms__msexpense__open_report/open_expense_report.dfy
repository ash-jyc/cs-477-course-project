// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/Microsoft_Employees/MS_Expense/aka_ms__msexpense__open_report/open_expense_report.py

module Contract_open_expense_report_f0b369d1 {

  // Rows are observed in display order; IDs abstract account-scoped report identity.
  // Views and effects model outcomes, not Playwright internals.
  datatype SearchRequest = SearchRequest(numberQuery: string, purposeQuery: string)
  datatype OpenError = EmptyQuery | GridUnavailable | NoMatchingRow | DetailOpenFailed | InteractionFailed
  datatype OpenResult = Opened(resultNumber: string, resultPurpose: string, didOpen: bool) | Failed(errorKind: OpenError)
  datatype GridRow = GridRow(gridId: string, gridNumber: string, gridPurpose: string)
  datatype ReportRecord = ReportRecord(recordId: string, recordNumber: string, recordPurpose: string)
  datatype ReportView = WorkspaceView | ReportDetail(detailId: string) | OtherView
  datatype ExpenseState = ExpenseState(accountKey: string, gridRows: seq<GridRow>, catalog: set<ReportRecord>, currentView: ReportView, browserOpen: bool, signedIn: bool)
  datatype Mutation = Modified | Submitted | Deleted | Copied | Recalled
  datatype ActionEffects = ActionEffects(navigations: seq<string>, clickTargets: seq<string>, followedTargets: seq<string>, mutations: seq<Mutation>, loginCount: nat, closeCount: nat)

  ghost function LandingUrl(): string { "https://myexpense.operations.dynamics.com/?mi=ExpenseWorkspace" }
  ghost predicate Space(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate NonBlank(s: string) { exists i | 0 <= i < |s| :: !Space(s[i]) }
  ghost predicate ValidSearch(q: SearchRequest) { NonBlank(q.numberQuery) || NonBlank(q.purposeQuery) }
  ghost predicate Trimmed(q: string, part: string) {
    exists lo: int, hi: int | 0 <= lo < hi <= |q| ::
      !Space(q[lo]) && !Space(q[hi - 1]) && part == q[lo..hi] &&
      (forall j | 0 <= j < lo :: Space(q[j])) &&
      (forall j | hi <= j < |q| :: Space(q[j]))
  }
  // ASCII folding is modeled; full Python Unicode semantics remain unresolved.
  ghost function Fold(c: char): char {
    if c == 'A' then 'a' else if c == 'B' then 'b' else
    if c == 'C' then 'c' else if c == 'D' then 'd' else
    if c == 'E' then 'e' else if c == 'F' then 'f' else
    if c == 'G' then 'g' else if c == 'H' then 'h' else
    if c == 'I' then 'i' else if c == 'J' then 'j' else
    if c == 'K' then 'k' else if c == 'L' then 'l' else
    if c == 'M' then 'm' else if c == 'N' then 'n' else
    if c == 'O' then 'o' else if c == 'P' then 'p' else
    if c == 'Q' then 'q' else if c == 'R' then 'r' else
    if c == 'S' then 's' else if c == 'T' then 't' else
    if c == 'U' then 'u' else if c == 'V' then 'v' else
    if c == 'W' then 'w' else if c == 'X' then 'x' else
    if c == 'Y' then 'y' else if c == 'Z' then 'z' else c
  }
  ghost predicate SliceMatches(cell: string, part: string, k: int) {
    0 <= k && k + |part| <= |cell| &&
    (forall j | 0 <= j < |part| ::
       0 <= k + j < |cell| && Fold(cell[k + j]) == Fold(part[j]))
  }
  ghost predicate ContainsCI(cell: string, part: string) {
    exists k {:trigger SliceMatches(cell, part, k)} | 0 <= k && k + |part| <= |cell| ::
      SliceMatches(cell, part, k)
  }
  ghost predicate QueryMatches(query: string, cell: string) {
    exists part: string :: Trimmed(query, part) && ContainsCI(cell, part)
  }
  ghost predicate RowMatches(q: SearchRequest, row: GridRow) {
    QueryMatches(q.numberQuery, row.gridNumber) || QueryMatches(q.purposeQuery, row.gridPurpose)
  }
  ghost predicate FirstMatch(q: SearchRequest, rows: seq<GridRow>, i: int) {
    0 <= i < |rows| && RowMatches(q, rows[i]) &&
    (forall j | 0 <= j < i :: !RowMatches(q, rows[j]))
  }
  ghost predicate AnyMatch(q: SearchRequest, rows: seq<GridRow>) {
    exists i | 0 <= i < |rows| :: RowMatches(q, rows[i])
  }
  ghost predicate WellFormed(s: ExpenseState) {
    (forall a: ReportRecord, b: ReportRecord | a in s.catalog && b in s.catalog && a.recordId == b.recordId :: a == b) &&
    (forall i | 0 <= i < |s.gridRows| ::
       exists rec: ReportRecord | rec in s.catalog ::
         rec.recordId == s.gridRows[i].gridId &&
         rec.recordNumber == s.gridRows[i].gridNumber &&
         rec.recordPurpose == s.gridRows[i].gridPurpose)
  }
  ghost predicate Requires(q: SearchRequest, before: ExpenseState) {
    WellFormed(before) && (!ValidSearch(q) || (before.browserOpen && before.signedIn))
  }
  ghost predicate Frame(before: ExpenseState, after: ExpenseState, e: ActionEffects) {
    after.accountKey == before.accountKey && after.gridRows == before.gridRows &&
    after.catalog == before.catalog && after.browserOpen == before.browserOpen &&
    after.signedIn == before.signedIn && e.mutations == [] &&
    e.loginCount == 0 && e.closeCount == 0
  }
  ghost predicate TargetSafety(q: SearchRequest, before: ExpenseState, e: ActionEffects) {
    (forall k | 0 <= k < |e.clickTargets| ::
       exists i | 0 <= i < |before.gridRows| ::
         FirstMatch(q, before.gridRows, i) && e.clickTargets[k] == before.gridRows[i].gridId) &&
    (forall k | 0 <= k < |e.followedTargets| ::
       exists i | 0 <= i < |before.gridRows| ::
         FirstMatch(q, before.gridRows, i) && e.followedTargets[k] == before.gridRows[i].gridId)
  }
  ghost predicate SuccessAt(q: SearchRequest, before: ExpenseState, after: ExpenseState, r: OpenResult, e: ActionEffects, i: int) {
    FirstMatch(q, before.gridRows, i) && r.Opened? &&
    r.resultNumber == before.gridRows[i].gridNumber &&
    r.resultPurpose == before.gridRows[i].gridPurpose && r.didOpen &&
    after.currentView == ReportDetail(before.gridRows[i].gridId) &&
    e.navigations == [LandingUrl()] && |e.clickTargets| > 0 &&
    e.followedTargets == [before.gridRows[i].gridId]
  }
  ghost predicate Contract(q: SearchRequest, before: ExpenseState, after: ExpenseState, r: OpenResult, e: ActionEffects) {
    Requires(q, before) && Frame(before, after, e) && TargetSafety(q, before, e) &&
    (e.navigations == [] || e.navigations == [LandingUrl()]) &&
    (if !ValidSearch(q) then
       r.Failed? && r.errorKind == EmptyQuery && after.currentView == before.currentView &&
       e.navigations == [] && e.clickTargets == [] && e.followedTargets == []
     else if r.Opened? then
       exists i | 0 <= i < |before.gridRows| :: SuccessAt(q, before, after, r, e, i)
     else
       r.Failed? && (
         (r.errorKind == NoMatchingRow && !AnyMatch(q, before.gridRows) &&
          after.currentView == WorkspaceView && e.navigations == [LandingUrl()] &&
          e.clickTargets == [] && e.followedTargets == []) ||
         (r.errorKind == DetailOpenFailed &&
          (exists i | 0 <= i < |before.gridRows| ::
             FirstMatch(q, before.gridRows, i) &&
             after.currentView != ReportDetail(before.gridRows[i].gridId)) &&
          e.navigations == [LandingUrl()] && |e.clickTargets| > 0 &&
          e.followedTargets == []) ||
         (r.errorKind == GridUnavailable && e.clickTargets == [] && e.followedTargets == []) ||
         r.errorKind == InteractionFailed))
  }
}
