// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/Microsoft_Employees/MS_Expense/aka_ms__msexpense__add_new_expense/add_new_expense.py

module Contract_add_new_expense_debaceaa {

  // Abstract report state and observable effects; browser controls and USD conversion are site behavior.
  datatype Maybe<T> = Absent | Present(value: T)
  datatype CalendarDate = CalendarDate(month: nat, day: nat, year: nat)
  datatype Request = Request(category: string, amount: Maybe<string>, transactionDate: Maybe<CalendarDate>, currency: Maybe<string>, merchant: Maybe<string>, additionalInformation: Maybe<string>)
  datatype DisplayedLine = DisplayedLine(shownDate: string, shownCategory: string, shownMerchant: string, shownAmount: string, shownUsdAmount: string, shownPaymentMethod: string, shownReceipts: string)
  datatype StoredLine = StoredLine(lineId: string, storedDate: CalendarDate, storedDateText: string, storedCategory: string, storedMerchant: string, storedAmount: string, storedUsdAmount: string, storedPaymentMethod: string, storedReceipts: string, storedCurrency: string, storedNotes: string)
  datatype Defaults = Defaults(defaultAmount: string, defaultCurrency: string, defaultMerchant: string, defaultNotes: string)
  datatype Report = Report(lines: seq<StoredLine>, defaults: Defaults)
  datatype State = State(authenticated: bool, openReportId: string, reports: map<string, Report>, today: CalendarDate, newExpenseButtonPresent: bool)
  datatype Result = Result(success: bool, error: Maybe<string>, line: Maybe<DisplayedLine>)
  datatype Submission = Submission(reportId: string, category: string, amount: string, transactionDate: CalendarDate, currency: string, merchant: string, notes: string)
  datatype Creation = NoCreation | Added(savedReportId: string, savedLine: StoredLine)
  datatype Effect = Effect(navigated: bool, paneOpened: bool, saveAttempted: bool, submitted: Maybe<Submission>, creation: Creation)

  ghost predicate AllowedCategory(x: string) {
    x in {"Admin Services - Misc.", "Airfare", "Airline Fees", "Broadband - Home",
          "Car | Fuel & Maintenance", "Car | Mileage", "Car Rental", "Catering",
          "Computer Services", "Courier/Shipping/Freight", "Dues",
          "EE Morale - Gift & Entertain", "Employee Benefits - Misc", "Event Incidentals",
          "FX Diff & Bank Fees", "Gift | external", "Government Official",
          "Ground Transportation", "Guaranteed ride home", "Hardware (Supplies General)",
          "Hardware Dev (Prod Dev-Other)", "Hotel", "Infrastructure & Ops Support",
          "Internet/Online Fees - Travel", "Lab Reference Material", "Lab Supplies - General",
          "Marketing Expense - Misc", "Meals | Employee Morale", "Meals | Employee Travel",
          "Membership & Dues", "Mobile/Cellular Phone", "Office Equipment/Hardware",
          "Office Supplies", "Other Product Development", "Parking", "Passport/Visa Fees",
          "Postage", "Prof Learning (EE dev & train)", "Professional Subscriptions",
          "Recruiting", "Relocation Expenses", "Rush Fee", "Seminar/Course Fees",
          "T&E Other", "Telecommunications-Other", "Telephone/Fax", "Tips/Gratuities",
          "Tolls/Road Charges", "Tuition/Training Reimbursement",
          "Volunteer Event Items - Non US", "Volunteer Event Items - US"}
  }

  ghost function Choose<T>(candidate: Maybe<T>, fallback: T): T {
    if candidate.Present? then candidate.value else fallback
  }

  ghost function FormValues(b: State, r: Request): Submission
    requires b.openReportId in b.reports
  {
    Submission(b.openReportId, r.category,
               Choose(r.amount, b.reports[b.openReportId].defaults.defaultAmount),
               Choose(r.transactionDate, b.today),
               Choose(r.currency, b.reports[b.openReportId].defaults.defaultCurrency),
               Choose(r.merchant, b.reports[b.openReportId].defaults.defaultMerchant),
               Choose(r.additionalInformation, b.reports[b.openReportId].defaults.defaultNotes))
  }

  ghost function Display(line: StoredLine): DisplayedLine {
    DisplayedLine(line.storedDateText, line.storedCategory, line.storedMerchant,
                  line.storedAmount, line.storedUsdAmount, line.storedPaymentMethod, line.storedReceipts)
  }

  ghost predicate StoredMatches(line: StoredLine, form: Submission) {
    line.storedCategory == form.category && line.storedDate == form.transactionDate &&
    line.storedAmount == form.amount && line.storedCurrency == form.currency &&
    line.storedMerchant == form.merchant && line.storedNotes == form.notes
  }

  ghost predicate Requires(b: State, r: Request) {
    b.authenticated && b.openReportId in b.reports && AllowedCategory(r.category) &&
    b.reports[b.openReportId].defaults.defaultCurrency == "USD"
  }

  ghost predicate Frame(b: State, a: State, fx: Effect) {
    !fx.navigated && a.authenticated == b.authenticated &&
    a.openReportId == b.openReportId && a.today == b.today &&
    (forall rid: string ::
       (rid in b.reports <==> rid in a.reports) &&
       (rid in b.reports && rid in a.reports && rid != b.openReportId ==>
          a.reports[rid] == b.reports[rid]))
  }

  ghost predicate ActiveMutation(b: State, a: State, fx: Effect)
    requires b.openReportId in b.reports && b.openReportId in a.reports
  {
    if fx.creation.NoCreation? then a.reports == b.reports
    else fx.creation.savedReportId == b.openReportId &&
         fx.creation.savedLine.lineId != "" &&
         (forall i | 0 <= i < |b.reports[b.openReportId].lines| ::
            b.reports[b.openReportId].lines[i].lineId != fx.creation.savedLine.lineId) &&
         a.reports[b.openReportId].defaults == b.reports[b.openReportId].defaults &&
         a.reports[b.openReportId].lines ==
         b.reports[b.openReportId].lines + [fx.creation.savedLine]
  }

  ghost predicate Contract(r: Request, b: State, a: State, outcome: Result, fx: Effect) {
    Requires(b, r) && Frame(b, a, fx) && ActiveMutation(b, a, fx) &&
    (fx.creation.NoCreation? ||
     StoredMatches(fx.creation.savedLine, FormValues(b, r))) &&
    (if !b.newExpenseButtonPresent then
       !outcome.success && outcome.error.Present? && outcome.error.value != "" &&
       outcome.line.Absent? && !fx.paneOpened && !fx.saveAttempted &&
       fx.submitted.Absent? && fx.creation.NoCreation?
     else
       fx.paneOpened && fx.saveAttempted &&
       fx.submitted == Present(FormValues(b, r)) &&
       (if outcome.success then
          outcome.error.Absent? && outcome.line.Present? && fx.creation.Added? &&
          outcome.line.value == Display(fx.creation.savedLine)
        else
          outcome.error.Present? && outcome.error.value != "" && outcome.line.Absent?))
  }
}
