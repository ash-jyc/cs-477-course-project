// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/Microsoft_Employees/MS_Expense/aka_ms__msexpense__itemize_hotel/itemize_hotel_expense.py

module Contract_itemize_hotel_expense_1ea79c19 {

  // Abstract expense state and minor-unit amounts; UI controls and parsing are outside this model.
  datatype Entry = Entry(subcategory: string, dailyRate: int, quantity: nat, startDate: string)
  datatype Request = Request(transactionDate: string, merchant: string, expenseCategory: string, entries: seq<Entry>)
  datatype Child = Child(childId: nat, parentId: nat, subcategory: string, date: string, amount: int, currency: string)
  datatype Parent = Parent(lineId: nat, lineDate: string, merchant: string, category: string, total: int, itemized: int, currency: string, children: seq<Child>)
  datatype Report = Report(parents: map<nat, Parent>, lifecycle: string)
  datatype Account = Account(reports: map<nat, Report>)
  datatype State = State(accounts: map<string, Account>, activeAccount: string, activeReport: nat, reportOpen: bool, signedIn: bool, browserOpen: bool, pageLocation: string)
  datatype Target = NoTarget | TargetLine(selectedId: nat)
  datatype Outcome = Saved | Missing | CategoryAbort | FullAbort | Failed
  datatype Result = Result(outcome: Outcome, success: bool, aborted: bool, matched: Target, created: seq<Child>, total: int, itemized: int, remaining: int, summary: string)
  datatype Action = SelectLine(selectedLine: nat) | OpenItemize(openLine: nat) | CommitClose(committedLine: nat) | AddItem(itemParent: nat) | DismissReplacement | Navigate | Submit | Delete | Copy | Recall | SignIn | ShutBrowser
  datatype Effect = Effect(target: Target, actions: seq<Action>)
  ghost predicate Active(s: State) { s.activeAccount in s.accounts && s.activeReport in s.accounts[s.activeAccount].reports }
  ghost function ReportAt(s: State): Report requires Active(s) { s.accounts[s.activeAccount].reports[s.activeReport] }
  ghost function ParentAt(s: State, id: nat): Parent requires Active(s) && id in ReportAt(s).parents { ReportAt(s).parents[id] }
  ghost predicate ValidSubcategory(c: string) { c == "Daily Room Rate" || c == "Hotel Deposit" || c == "Hotel Tax" || c == "Hotel Telephone" || c == "Incidentals" || c == "Laundry" || c == "Room Service & Meals etc" }
  ghost predicate Requires(s: State, q: Request) {
    Active(s) && s.reportOpen && s.signedIn && s.browserOpen &&
    q.transactionDate != "" && q.merchant != "" && q.expenseCategory == "Hotel" && |q.entries| > 0 &&
    (forall i | 0 <= i < |q.entries| :: ValidSubcategory(q.entries[i].subcategory) && q.entries[i].dailyRate > 0 && q.entries[i].quantity > 0) &&
    (forall id | id in ReportAt(s).parents :: 0 <= ReportAt(s).parents[id].itemized <= ReportAt(s).parents[id].total)
  }
  ghost predicate Matches(p: Parent, q: Request) { p.lineDate == q.transactionDate && p.merchant == q.merchant }
  ghost predicate Chosen(s: State, q: Request, e: Effect)
    requires Requires(s, q)
  {
    if e.target.NoTarget? then
      forall id | id in ReportAt(s).parents :: !Matches(ParentAt(s, id), q)
    else e.target.TargetLine? && e.target.selectedId in ReportAt(s).parents && Matches(ParentAt(s, e.target.selectedId), q)
  }
  ghost predicate SafeEffects(e: Effect) {
    forall a | a in e.actions ::
      (a.SelectLine? && e.target.TargetLine? && a.selectedLine == e.target.selectedId) ||
      (a.OpenItemize? && e.target.TargetLine? && a.openLine == e.target.selectedId) ||
      (a.CommitClose? && e.target.TargetLine? && a.committedLine == e.target.selectedId) ||
      (a.AddItem? && e.target.TargetLine? && a.itemParent == e.target.selectedId) ||
      a.DismissReplacement?
  }
  ghost predicate TargetFrame(s: State, t: State, id: nat)
    requires Active(s) && id in ReportAt(s).parents
  {
    Active(t) && id in ReportAt(t).parents &&
    t.activeAccount == s.activeAccount && t.activeReport == s.activeReport &&
    t.reportOpen == s.reportOpen && t.signedIn == s.signedIn &&
    t.browserOpen == s.browserOpen && t.pageLocation == s.pageLocation &&
    t.accounts == s.accounts[s.activeAccount := Account(
      s.accounts[s.activeAccount].reports[s.activeReport := Report(
        ReportAt(s).parents[id := ParentAt(t, id)], ReportAt(s).lifecycle)])]
  }
  ghost function SumChildren(xs: seq<Child>): int {
    if |xs| == 0 then 0 else xs[0].amount + SumChildren(xs[1..])
  }
  ghost function EffectiveDate(e: Entry, p: Parent): string {
    if e.startDate == "" then p.lineDate else e.startDate
  }
  ghost predicate TargetMutation(s: State, t: State, q: Request, id: nat)
    requires Requires(s, q) && id in ReportAt(s).parents
  {
    TargetFrame(s, t, id) &&
    |ParentAt(t, id).children| >= |ParentAt(s, id).children| &&
    (var p := ParentAt(s, id);
     var added := ParentAt(t, id).children[|p.children|..];
     |added| <= |q.entries| &&
     ParentAt(t, id) == Parent(p.lineId, p.lineDate, p.merchant, p.category, p.total,
                               p.itemized + SumChildren(added), p.currency, p.children + added) &&
     ParentAt(t, id).itemized <= p.total &&
     (forall i | 0 <= i < |added| ::
        added[i].parentId == id && added[i].subcategory == q.entries[i].subcategory &&
        added[i].date == EffectiveDate(q.entries[i], p) &&
        added[i].amount == q.entries[i].dailyRate * q.entries[i].quantity &&
        added[i].currency == p.currency))
  }
  ghost predicate SavedCase(s: State, t: State, q: Request, r: Result, e: Effect, id: nat)
    requires Requires(s, q) && id in ReportAt(s).parents
  {
    r.outcome.Saved? && r.success && !r.aborted &&
    ParentAt(s, id).itemized < ParentAt(s, id).total &&
    TargetMutation(s, t, q, id) &&
    r.created == ParentAt(t, id).children[|ParentAt(s, id).children|..] &&
    |r.created| == |q.entries| &&
    r.total == ParentAt(s, id).total && r.itemized == ParentAt(t, id).itemized &&
    r.remaining == r.total - r.itemized && r.summary != "" &&
    SelectLine(id) in e.actions && OpenItemize(id) in e.actions && CommitClose(id) in e.actions
  }
  ghost predicate Contract(s: State, q: Request, t: State, r: Result, e: Effect) {
    Requires(s, q) && SafeEffects(e) && Chosen(s, q, e) && r.matched == e.target &&
    (if e.target.NoTarget? then
       r.outcome.Missing? && !r.success && !r.aborted && r.created == [] && t == s && e.actions == []
     else
       var id := e.target.selectedId;
       var p := ParentAt(s, id);
       if p.category != q.expenseCategory then
         r.outcome.CategoryAbort? && !r.success && r.aborted && r.created == [] && t == s && e.actions == []
       else if p.itemized == p.total then
         r.outcome.FullAbort? && !r.success && r.aborted && r.created == [] && t == s
       else if r.outcome.Saved? then SavedCase(s, t, q, r, e, id)
       else r.outcome.Failed? && !r.success && r.aborted && TargetMutation(s, t, q, id))
  }
}
