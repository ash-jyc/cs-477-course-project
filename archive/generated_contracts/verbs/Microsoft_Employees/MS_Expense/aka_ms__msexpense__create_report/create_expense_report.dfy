// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/Microsoft_Employees/MS_Expense/aka_ms__msexpense__create_report/create_expense_report.py

module Contract_create_expense_report_1efe689a {

  /* Abstract reports and action traces express domain effects; DOM timing and browser mechanics are outside this model. */
  datatype Choice = IncludeNone | IncludeAll
  datatype Group = OpenExpenses | OpenReceipts
  datatype Prefill = Prefill(interimApprovers: seq<string>, finalApprover: string, costCenter: string, internalOrder: string)
  datatype Report = Report(owner: string, title: string, description: string, approvalStatus: string, expenseLines: set<string>, receipts: set<string>, prefill: Prefill)
  datatype Request = Request(reportName: string, businessPurpose: string, choice: Choice)
  datatype Result = Result(reportId: string, reportName: string, businessPurpose: string, status: string, reopenUrl: string, handled: string)
  datatype Outcome = Success(value: Result) | Failure(message: string)
  datatype Action = Login | CloseBrowser | AddLine(lineReportId: string, expenseId: string) | AttachReceipt(receiptReportId: string, receiptId: string) | Submit(submittedId: string) | EditPrefill(editedId: string) | Navigate(targetUrl: string) | Create(createdId: string) | SaveClose
  datatype State = State(account: string, signedIn: bool, browserOpen: bool, reports: map<string, Report>, dialogDefaults: Prefill, offeredGroups: set<Group>, openExpenses: set<string>, openReceipts: set<string>)
  datatype Effects = Effects(actions: seq<Action>, selectedGroups: map<Group, Choice>)
  /* The source accepts IncludeAll; the empty-container promise is conditional when open items exist. */
  ghost predicate Requires(r: Request, b: State) {
    b.signedIn && b.browserOpen && (r.choice == IncludeNone || (|b.openExpenses| == 0 && |b.openReceipts| == 0))
  }
  ghost function AddedIds(b: State, a: State): set<string> {
    set id | id in a.reports && id !in b.reports :: id
  }
  ghost predicate ValidReportNumber(id: string) {
    |id| >= 13 && id[0] == 'D' && (forall i | 1 <= i < |id| :: '0' <= id[i] && id[i] <= '9')
  }
  ghost predicate FreshReportMatches(r: Request, b: State, rep: Report) {
    rep.owner == b.account && rep.title == r.reportName && rep.description == r.businessPurpose &&
    rep.approvalStatus == "Draft" && rep.expenseLines == {} && rep.receipts == {} && rep.prefill == b.dialogDefaults
  }
  ghost predicate Frame(b: State, a: State) {
    a.account == b.account && a.signedIn == b.signedIn && a.browserOpen == b.browserOpen &&
    a.dialogDefaults == b.dialogDefaults && a.offeredGroups == b.offeredGroups &&
    a.openExpenses == b.openExpenses && a.openReceipts == b.openReceipts &&
    (forall id | id in b.reports :: id in a.reports && a.reports[id] == b.reports[id])
  }
  ghost predicate NoForbiddenActions(e: Effects) {
    forall op | op in e.actions :: !(op.Login? || op.CloseBrowser? || op.AddLine? || op.AttachReceipt? || op.Submit? || op.EditPrefill?)
  }
  ghost predicate LandingVisited(e: Effects) {
    exists op | op in e.actions :: op.Navigate? && op.targetUrl == "https://aka.ms/msexpense"
  }
  ghost predicate SelectionsSafe(r: Request, b: State, e: Effects) {
    forall g | g in e.selectedGroups :: g in b.offeredGroups && e.selectedGroups[g] == r.choice
  }
  ghost predicate CompleteChoices(r: Request, b: State, e: Effects) {
    forall g | g in b.offeredGroups :: g in e.selectedGroups && e.selectedGroups[g] == r.choice
  }
  ghost function Handled(r: Request, b: State): string {
    if |b.offeredGroups| == 0 then "not_prompted" else if r.choice == IncludeNone then "none" else "all"
  }
  ghost predicate CreationTrace(b: State, a: State, e: Effects) {
    (forall op | op in e.actions && op.Create? :: op.createdId in AddedIds(b, a)) &&
    (forall id | id in AddedIds(b, a) :: exists op | op in e.actions :: op.Create? && op.createdId == id)
  }
  ghost predicate SuccessTerms(r: Request, b: State, a: State, e: Effects, v: Result) {
    |AddedIds(b, a)| == 1 && v.reportId in AddedIds(b, a) &&
    v.reportName == r.reportName && v.businessPurpose == r.businessPurpose &&
    v.status == "Draft" && v.reopenUrl == "https://aka.ms/msexpense" &&
    v.handled == Handled(r, b) && CompleteChoices(r, b, e)
  }
  ghost predicate Contract(r: Request, b: State, a: State, out: Outcome, e: Effects) {
    Requires(r, b) && Frame(b, a) && NoForbiddenActions(e) && LandingVisited(e) &&
    SelectionsSafe(r, b, e) && CreationTrace(b, a, e) &&
    (forall id | id in a.reports && id !in b.reports :: ValidReportNumber(id) && FreshReportMatches(r, b, a.reports[id])) &&
    (if out.Success? then SuccessTerms(r, b, a, e, out.value) else out.Failure? && |AddedIds(b, a)| <= 1)
  }
}
