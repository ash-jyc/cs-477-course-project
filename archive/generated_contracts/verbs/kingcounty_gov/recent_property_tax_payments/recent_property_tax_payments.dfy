// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/kingcounty_gov/recent_property_tax_payments/recent_property_tax_payments.py

module Contract_recent_property_tax_payments_cd694b64 {

  // The site state contains canonical account data. Browser parsing and navigation are outside this abstraction.
  datatype Request = PaymentRequest(parcelNumber: string, limit: int)
  datatype PropertyTaxPayment = PaymentRecord(paymentDate: string, receiptNumber: string, amount: string, penaltyInterestPaid: string)
  datatype AccountRef = NoAccount | AccountIdentity(accountId: string)
  datatype PaymentStatus = Found | NotFound
  datatype Result = PaymentResult(parcelNumber: string, status: PaymentStatus, taxAccount: AccountRef, payments: seq<PropertyTaxPayment>, totalAvailable: int, returnedCount: int)
  datatype TaxAccount = AccountRecord(accountNumber: string, history: seq<PropertyTaxPayment>)
  datatype State = SiteState(accounts: map<string, TaxAccount>)
  datatype Effect = LookupEffect(queriedParcel: string, endpoint: string, historyOpened: bool, changedAccounts: set<string>)

  ghost predicate IsDigit(c: char) { '0' <= c && c <= '9' }
  ghost function Digits(s: string): string
    decreases |s|
  { if |s| == 0 then "" else (if IsDigit(s[0]) then s[0..1] else "") + Digits(s[1..]) }
  ghost function DigitValue(c: char): int { (c as int) - ('0' as int) }
  ghost function TwoDigits(s: string, i: int): int
    requires 0 <= i && i + 1 < |s|
  { 10 * DigitValue(s[i]) + DigitValue(s[i + 1]) }
  ghost function IsoYear(s: string): int
    requires 4 <= |s|
  { 100 * TwoDigits(s, 0) + TwoDigits(s, 2) }
  ghost function DaysInMonth(y: int, m: int): int
  { if m == 2 then (if y % 400 == 0 || (y % 4 == 0 && y % 100 != 0) then 29 else 28)
    else if m == 4 || m == 6 || m == 9 || m == 11 then 30 else 31 }
  ghost predicate IsoDate(s: string) {
    |s| == 10 && s[4] == '-' && s[7] == '-' &&
    (forall i: int | 0 <= i < 10 && i != 4 && i != 7 :: IsDigit(s[i])) &&
    IsoYear(s) >= 1 && 1 <= TwoDigits(s, 5) <= 12 &&
    1 <= TwoDigits(s, 8) <= DaysInMonth(IsoYear(s), TwoDigits(s, 5))
  }
  ghost function MoneyStart(s: string): int { if |s| > 0 && s[0] == '-' then 1 else 0 }
  ghost predicate ExactMoney(s: string) {
    |s| >= MoneyStart(s) + 4 && s[|s| - 3] == '.' &&
    (forall i: int | MoneyStart(s) <= i < |s| - 3 :: IsDigit(s[i])) &&
    IsDigit(s[|s| - 2]) && IsDigit(s[|s| - 1])
  }
  ghost predicate ValidPayment(p: PropertyTaxPayment) {
    IsoDate(p.paymentDate) && ExactMoney(p.amount) && ExactMoney(p.penaltyInterestPaid)
  }
  ghost predicate ValidAccount(a: TaxAccount) {
    |a.accountNumber| > 0 &&
    (forall i: int | 0 <= i < |a.accountNumber| :: IsDigit(a.accountNumber[i])) &&
    (forall i: int | 0 <= i < |a.history| :: ValidPayment(a.history[i]))
  }
  ghost predicate DateNotBefore(a: string, b: string) {
    IsoDate(a) && IsoDate(b) &&
    (a == b || (exists i: int | 0 <= i < 10 ::
                  (forall j: int | 0 <= j < i :: a[j] == b[j]) && a[i] > b[i]))
  }
  ghost predicate NewestFirst(xs: seq<PropertyTaxPayment>) {
    forall i: int | 0 <= i && i + 1 < |xs| ::
      DateNotBefore(xs[i].paymentDate, xs[i + 1].paymentDate)
  }
  ghost predicate TopOfHistory(xs: seq<PropertyTaxPayment>, history: seq<PropertyTaxPayment>) {
    forall i: int, j: int | 0 <= i < |xs| && |xs| <= j < |history| ::
      DateNotBefore(xs[i].paymentDate, history[j].paymentDate)
  }
  ghost function Taken(n: int, limit: int): int { if n < limit then n else limit }
  ghost predicate Requires(req: Request) {
    |Digits(req.parcelNumber)| == 10 && 1 <= req.limit <= 100
  }
  // Contract describes a completed lookup on valid input; malformed site data may raise instead.
  ghost predicate Contract(req: Request, before: State, after: State, res: Result, eff: Effect) {
    Requires(req) &&
    after.accounts == before.accounts && eff.changedAccounts == {} &&
    eff.endpoint == "https://payment.kingcounty.gov/Home/Index?app=PropertyTaxes" &&
    eff.queriedParcel == Digits(req.parcelNumber) &&
    res.parcelNumber == Digits(req.parcelNumber) &&
    res.returnedCount == |res.payments| &&
    (if Digits(req.parcelNumber) in before.accounts then
       res.status == Found && eff.historyOpened &&
       res.taxAccount == AccountIdentity(before.accounts[Digits(req.parcelNumber)].accountNumber) &&
       ValidAccount(before.accounts[Digits(req.parcelNumber)]) &&
       res.totalAvailable == |before.accounts[Digits(req.parcelNumber)].history| &&
       res.returnedCount == Taken(res.totalAvailable, req.limit) &&
       (forall i: int | 0 <= i < |res.payments| ::
          res.payments[i] == before.accounts[Digits(req.parcelNumber)].history[i]) &&
       NewestFirst(res.payments) &&
       TopOfHistory(res.payments, before.accounts[Digits(req.parcelNumber)].history)
     else
       res.status == NotFound && !eff.historyOpened && res.taxAccount == NoAccount &&
       res.payments == [] && res.totalAvailable == 0 && res.returnedCount == 0)
  }
}
