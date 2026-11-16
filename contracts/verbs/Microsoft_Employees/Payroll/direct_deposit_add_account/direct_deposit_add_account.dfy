// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/Microsoft_Employees/Payroll/direct_deposit_add_account/direct_deposit_add_account.py

module Contract_direct_deposit_add_account_18a48e3c {

  // Browser form values are transient; storedAccounts models persistent payroll state. Failed abstracts an exception, not a Python return.
  datatype Opt<T> = Absent | Given(value: T)
  datatype Field = RoutingField | AccountField | ReenterField | AccountTypeField | PayrollTypeField | ReimburseField | ConsentField
  datatype Request = Request(routing: Opt<string>, account: Opt<string>, reenter: Opt<string>, accountType: Opt<string>, payrollType: Opt<string>, reimburse: Opt<bool>, consent: Opt<bool>)
  datatype SelectionOptions = SelectionOptions(acctOptions: seq<string>, payOptions: seq<string>)
  datatype EnteredFields = EnteredFields(enteredRouting: Opt<string>, enteredBank: Opt<string>, enteredAccount: Opt<string>, enteredReenter: Opt<string>, enteredAccountType: Opt<string>, enteredPayrollType: Opt<string>, enteredReimburse: Opt<bool>, enteredConsent: Opt<bool>)
  datatype Result = Completed(reportLabels: seq<string>, reportOptions: SelectionOptions, reportEntered: EnteredFields, reportMessages: seq<string>, previewed: bool, added: bool, demoSafe: bool) | Failed(failureReason: string)
  datatype Form = Form(formId: string, formOwner: string, isOpen: bool, availableFields: set<Field>, visibleLabels: seq<string>, accountOptions: seq<string>, payrollOptions: seq<string>, visibleMessages: seq<string>, routingValue: Opt<string>, bankName: Opt<string>, accountValue: Opt<string>, reenterValue: Opt<string>, accountTypeValue: Opt<string>, payrollTypeValue: Opt<string>, reimburseValue: Opt<bool>, consentValue: Opt<bool>)
  datatype State = State(sessionUser: string, location: string, activeForm: Opt<Form>, bankDirectory: map<string,string>, storedAccounts: map<string,seq<string>>)
  datatype Effect = Navigated(destination: string) | NoticeShown | ClickedOK | OpenedAdd(ownerId: string, openedFormId: string) | FilledText(textField: Field, textValue: string) | SelectedOption(optionField: Field, optionValue: string) | SetChecked(checkField: Field, checkedValue: bool) | Blurred(blurField: Field) | Captured | ClickedSubmit | ClickedCancel | PersistedAccount
  ghost function TargetUrl(): string { "https://hrprofile.microsoft.com/DirectDeposit/Index" }
  ghost predicate NineDigits(s: string) { |s| == 9 && (forall i | 0 <= i < |s| :: '0' <= s[i] && s[i] <= '9') }
  ghost function Reported<T>(wanted: Opt<T>, present: bool, observed: Opt<T>): Opt<T> { if wanted.Given? && present then observed else Absent }
  ghost predicate Requires(before: State, request: Request) { before.sessionUser != "" }
  ghost predicate NoForbidden(effects: seq<Effect>) {
    forall i | 0 <= i < |effects| :: effects[i] != ClickedSubmit && effects[i] != ClickedCancel && effects[i] != PersistedAccount
  }
  ghost predicate FieldsFilled(request: Request, form: Form, effects: seq<Effect>) {
    (request.routing.Given? && RoutingField in form.availableFields ==> form.routingValue == request.routing && FilledText(RoutingField, request.routing.value) in effects) &&
    (request.account.Given? && AccountField in form.availableFields ==> form.accountValue == request.account && FilledText(AccountField, request.account.value) in effects) &&
    (request.reenter.Given? && ReenterField in form.availableFields ==> form.reenterValue == request.reenter && FilledText(ReenterField, request.reenter.value) in effects) &&
    (request.accountType.Given? && AccountTypeField in form.availableFields ==> form.accountTypeValue == request.accountType && request.accountType.value in form.accountOptions && SelectedOption(AccountTypeField, request.accountType.value) in effects) &&
    (request.payrollType.Given? && PayrollTypeField in form.availableFields ==> form.payrollTypeValue == request.payrollType && request.payrollType.value in form.payrollOptions && SelectedOption(PayrollTypeField, request.payrollType.value) in effects) &&
    (request.reimburse.Given? && ReimburseField in form.availableFields ==> form.reimburseValue == request.reimburse && SetChecked(ReimburseField, request.reimburse.value) in effects) &&
    (request.consent.Given? && ConsentField in form.availableFields ==> form.consentValue == request.consent && SetChecked(ConsentField, request.consent.value) in effects)
  }
  ghost predicate ReportMatches(request: Request, form: Form, result: Result) {
    result.Completed? &&
    result.reportLabels == form.visibleLabels &&
    result.reportOptions.acctOptions == form.accountOptions &&
    result.reportOptions.payOptions == form.payrollOptions &&
    result.reportMessages == form.visibleMessages &&
    result.reportEntered.enteredRouting == Reported(request.routing, RoutingField in form.availableFields, form.routingValue) &&
    result.reportEntered.enteredBank == Reported(request.routing, RoutingField in form.availableFields, form.bankName) &&
    result.reportEntered.enteredAccount == Reported(request.account, AccountField in form.availableFields, form.accountValue) &&
    result.reportEntered.enteredReenter == Reported(request.reenter, ReenterField in form.availableFields, form.reenterValue) &&
    result.reportEntered.enteredAccountType == Reported(request.accountType, AccountTypeField in form.availableFields, form.accountTypeValue) &&
    result.reportEntered.enteredPayrollType == Reported(request.payrollType, PayrollTypeField in form.availableFields, form.payrollTypeValue) &&
    result.reportEntered.enteredReimburse == Reported(request.reimburse, ReimburseField in form.availableFields, form.reimburseValue) &&
    result.reportEntered.enteredConsent == Reported(request.consent, ConsentField in form.availableFields, form.consentValue)
  }
  ghost predicate Successful(request: Request, before: State, after: State, form: Form, result: Result, effects: seq<Effect>) {
    result.Completed? && after.location == TargetUrl() && form.isOpen && form.formOwner == before.sessionUser &&
    Navigated(TargetUrl()) in effects && OpenedAdd(before.sessionUser, form.formId) in effects && Captured in effects && Blurred(ReenterField) in effects &&
    (NoticeShown in effects ==> ClickedOK in effects) &&
    (request.routing.Given? && RoutingField in form.availableFields ==> Blurred(RoutingField) in effects) &&
    (AccountTypeField in form.availableFields ==> "Checking" in form.accountOptions && "Saving" in form.accountOptions) &&
    (PayrollTypeField in form.availableFields ==> "Net Pay" in form.payrollOptions && "Fixed Amount" in form.payrollOptions && "Business Expense Reimbursement" in form.payrollOptions) &&
    FieldsFilled(request, form, effects) &&
    (request.routing.Given? && RoutingField in form.availableFields && NineDigits(request.routing.value) && request.routing.value in before.bankDirectory ==> form.bankName == Given(before.bankDirectory[request.routing.value])) &&
    ReportMatches(request, form, result) && result.previewed && !result.added && result.demoSafe
  }
  ghost predicate Contract(request: Request, before: State, after: State, result: Result, effects: seq<Effect>) {
    Requires(before, request) && after.sessionUser == before.sessionUser && after.storedAccounts == before.storedAccounts && NoForbidden(effects) &&
    (if result.Completed? then after.activeForm.Given? && Successful(request, before, after, after.activeForm.value, result, effects) else result.Failed?)
  }
}
