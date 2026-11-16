// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/kingcounty_gov/prepare_property_tax_echeck/prepare_property_tax_echeck.py

module Contract_prepare_property_tax_echeck_3a8113a1 {

  // Abstract catalogue and session state model the observed tax workflow, not browser internals.
  // Events project relevant actions; DOM reads and waits are outside this abstraction.
  datatype Maybe<T> = None | Some(value: T)
  datatype AccountType = Checking | Savings
  datatype AccountCategory = Personal | Business
  datatype BillRef = BillRef(parcelKey: string, billIndex: int)
  datatype Bill = Bill(taxAccount: string, description: string, amount: string, payable: bool)
  datatype ParcelRecord = ParcelRecord(bills: seq<Bill>)
  datatype Form = Form(routing: string, account: string, accountConfirmation: string, accountType: AccountType, holder: string, category: AccountCategory, email: string, phone: string)
  datatype Session = Session(cart: set<BillRef>, form: Maybe<Form>, url: string, reviewReady: bool, reviewPressed: bool, submitted: bool)
  datatype State = State(records: map<string, ParcelRecord>, sessions: map<string, Session>)
  datatype Request = Request(sessionKey: string, parcelNumber: string, routingNumber: string, accountNumber: string, accountHolderName: string, email: string, phone: string, accountType: AccountType, accountCategory: AccountCategory)
  // Normalized fields are constrained projections of the request, not independent inputs.
  datatype Normalized = Normalized(parcelDigits: string, routingDigits: string, accountDigits: string, holderTrim: string, emailTrim: string, phoneTrim: string)
  datatype Result = Ready(readyParcel: string, readyTaxAccount: string, readyDescription: string, readyAmount: string, readyUrl: string, readyNextAction: string) | ParcelNotFound(missingParcel: string) | NoPayableBill(emptyParcel: string) | Failed(failedParcel: string, failureReason: string)
  datatype Event = OpenedStart(startUrl: string) | Searched(searchParcel: string) | Cleared(clearBill: BillRef) | Added(addBill: BillRef) | CheckoutStarted(checkoutBill: BillRef) | PaymentOpened(paymentBill: BillRef) | FormFilled(fillBill: BillRef) | ReviewClicked(reviewBill: BillRef) | PaymentSubmitted(submitBill: BillRef)
  ghost predicate IsDigit(c: char) { '0' <= c <= '9' }
  ghost predicate IsSpace(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate DigitProjection(raw: string, clean: string) {
    exists pos: seq<int> :: |pos| == |clean| &&
                            (forall k | 0 <= k < |pos| && k < |clean| ::
                               0 <= pos[k] < |raw| && clean[k] == raw[pos[k]] && IsDigit(clean[k]) &&
                               (k == 0 || pos[k-1] < pos[k])) &&
                            (forall i | 0 <= i < |raw| && IsDigit(raw[i]) ::
                               exists k | 0 <= k < |pos| :: pos[k] == i)
  }
  ghost predicate Trimmed(raw: string, trimmed: string) {
    exists lo: int, hi: int :: 0 <= lo <= hi <= |raw| && trimmed == raw[lo..hi] &&
                               (forall i | 0 <= i < lo :: IsSpace(raw[i])) &&
                               (forall i | hi <= i < |raw| :: IsSpace(raw[i])) &&
                               (lo == hi || (!IsSpace(raw[lo]) && !IsSpace(raw[hi-1])))
  }
  ghost predicate ValidEmail(email: string) {
    exists at: int, dot: int :: 0 < at < dot && dot + 1 < |email| &&
                                email[at] == '@' && email[dot] == '.' &&
                                (forall i | 0 <= i < |email| :: !IsSpace(email[i]) && (i == at || email[i] != '@'))
  }
  ghost predicate Requires(req: Request, norm: Normalized, before: State) {
    req.sessionKey in before.sessions &&
    DigitProjection(req.parcelNumber, norm.parcelDigits) && |norm.parcelDigits| == 10 &&
    DigitProjection(req.routingNumber, norm.routingDigits) && |norm.routingDigits| == 9 &&
    DigitProjection(req.accountNumber, norm.accountDigits) && |norm.accountDigits| > 0 &&
    Trimmed(req.accountHolderName, norm.holderTrim) && norm.holderTrim != "" &&
    Trimmed(req.email, norm.emailTrim) && ValidEmail(norm.emailTrim) &&
    Trimmed(req.phone, norm.phoneTrim) &&
    (exists phoneDigits: string :: DigitProjection(req.phone, phoneDigits) && |phoneDigits| >= 10)
  }
  ghost predicate FirstPayable(rec: ParcelRecord, i: int) {
    0 <= i < |rec.bills| && rec.bills[i].payable &&
    (forall j | 0 <= j < i :: !rec.bills[j].payable)
  }
  ghost predicate Contains(textValue: string, fragment: string) {
    exists i {:trigger textValue[i..i+|fragment|]} | 0 <= i && i + |fragment| <= |textValue| :: textValue[i..i+|fragment|] == fragment
  }
  ghost predicate CheckoutUrl(url: string) { Contains(url, "/wa-king/property-tax/checkout") }
  ghost predicate Frame(req: Request, before: State, after: State) {
    before.records == after.records && before.sessions.Keys == after.sessions.Keys &&
    (forall key | key in before.sessions.Keys && key in after.sessions.Keys && key != req.sessionKey ::
       before.sessions[key] == after.sessions[key])
  }
  ghost predicate NoCommit(req: Request, before: State, after: State, effects: seq<Event>) {
    req.sessionKey in before.sessions && req.sessionKey in after.sessions &&
    after.sessions[req.sessionKey].reviewPressed == before.sessions[req.sessionKey].reviewPressed &&
    after.sessions[req.sessionKey].submitted == before.sessions[req.sessionKey].submitted &&
    (forall i | 0 <= i < |effects| :: !effects[i].ReviewClicked? && !effects[i].PaymentSubmitted?)
  }
  ghost predicate SearchOnly(req: Request, norm: Normalized, before: State, after: State, effects: seq<Event>) {
    req.sessionKey in before.sessions && req.sessionKey in after.sessions &&
    after.sessions[req.sessionKey].cart == before.sessions[req.sessionKey].cart &&
    after.sessions[req.sessionKey].form == before.sessions[req.sessionKey].form &&
    effects == [OpenedStart("https://payment.kingcounty.gov/Home/Index?app=PropertyTaxes"), Searched(norm.parcelDigits)]
  }
  ghost predicate Prepared(req: Request, norm: Normalized, before: State, after: State, result: Result, effects: seq<Event>) {
    result.Ready? && norm.parcelDigits in before.records &&
    req.sessionKey in before.sessions && req.sessionKey in after.sessions &&
    exists i: int :: FirstPayable(before.records[norm.parcelDigits], i) &&
                     var bill := before.records[norm.parcelDigits].bills[i];
                     var ref := BillRef(norm.parcelDigits, i);
                     result.readyParcel == norm.parcelDigits && result.readyTaxAccount == bill.taxAccount &&
                     result.readyDescription == bill.description && result.readyAmount == bill.amount &&
                     result.readyNextAction == "Review the form, then click Review Payment when ready." &&
                     result.readyUrl == after.sessions[req.sessionKey].url && CheckoutUrl(result.readyUrl) &&
                     after.sessions[req.sessionKey].reviewReady &&
                     after.sessions[req.sessionKey].cart == before.sessions[req.sessionKey].cart + {ref} &&
                     after.sessions[req.sessionKey].form == Some(Form(norm.routingDigits, norm.accountDigits, norm.accountDigits, req.accountType, norm.holderTrim, req.accountCategory, norm.emailTrim, norm.phoneTrim)) &&
                     effects == [OpenedStart("https://payment.kingcounty.gov/Home/Index?app=PropertyTaxes"), Searched(norm.parcelDigits)] +
                     (if ref in before.sessions[req.sessionKey].cart then [Cleared(ref)] else []) +
                     [Added(ref), CheckoutStarted(ref), PaymentOpened(ref), FormFilled(ref)]
  }
  ghost predicate Contract(req: Request, norm: Normalized, before: State, after: State, result: Result, effects: seq<Event>) {
    Requires(req, norm, before) && Frame(req, before, after) && NoCommit(req, before, after, effects) &&
    (Prepared(req, norm, before, after, result, effects) ||
     (result.ParcelNotFound? && result.missingParcel == norm.parcelDigits &&
      norm.parcelDigits !in before.records && SearchOnly(req, norm, before, after, effects)) ||
     (result.NoPayableBill? && result.emptyParcel == norm.parcelDigits &&
      norm.parcelDigits in before.records &&
      (forall i | 0 <= i < |before.records[norm.parcelDigits].bills| :: !before.records[norm.parcelDigits].bills[i].payable) &&
      SearchOnly(req, norm, before, after, effects)) ||
     (result.Failed? && result.failedParcel == norm.parcelDigits && result.failureReason != ""))
  }
}
