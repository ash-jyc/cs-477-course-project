// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/kingcounty_gov/property_record_by_parcel/property_record_by_parcel.py

module Contract_property_record_by_parcel_538a9f48 {

  // The records map abstracts the site's authoritative parcel-to-canonical-dashboard-URL relation.
  // SearchEvidence represents observed browser outcomes, not a Playwright implementation.
  datatype Request = ParcelRequest(rawParcel: string)
  datatype MaybeText = NoText | SomeText(value: string)
  datatype MatchStatus = Found | NotFound
  datatype PropertyResult = PropertyResult(parcelNumber: string, matchStatus: MatchStatus, propertyRecordUrl: MaybeText)
  datatype Problem = InvalidInput | WrongParcel(actualParcel: string) | UnrecognizedResponse | BrowserError
  datatype Outcome = Returned(result: PropertyResult) | Raised(problem: Problem)
  datatype State = State(records: map<string, string>, pageUrl: string)
  datatype SearchEvidence = NoObservation | DashboardPage(dashboardUrl: string, dashboardParcel: string) | MissPage(missPageUrl: string, beforeMarker: string, afterMarker: string) | OtherPage(otherPageUrl: string) | BrowserFailure(failurePageUrl: string)
  datatype Effect = Effect(searchUrl: MaybeText, submittedParcel: MaybeText, observed: SearchEvidence, persistentWrites: set<string>)

  ghost predicate Digit(c: char) { '0' <= c <= '9' }
  ghost predicate TenDigits(p: string) {
    |p| == 10 && forall i | 0 <= i < |p| :: Digit(p[i])
  }

  ghost predicate Normalized(raw: string, p: string) {
    exists positions: seq<int> ::
      |positions| == |p| &&
      (forall i | 0 <= i < |positions| ::
         0 <= positions[i] < |raw| && Digit(raw[positions[i]]) && p[i] == raw[positions[i]]) &&
      (forall i | 0 <= i && i + 1 < |positions| :: positions[i] < positions[i + 1]) &&
      (forall j | 0 <= j < |raw| && Digit(raw[j]) ::
         exists i | 0 <= i < |positions| :: positions[i] == j)
  }

  ghost predicate OfficialUrl(u: string) {
    var prefix := "https://info.kingcounty.gov/Assessor/eRealProperty/";
    |u| >= |prefix| && u[..|prefix|] == prefix
  }

  ghost predicate CanonicalDashboard(b: State, p: string, u: string) {
    p in b.records && b.records[p] == u && OfficialUrl(u)
  }

  ghost predicate Requires(r: Request, b: State) {
    forall p | p in b.records :: TenDigits(p) && OfficialUrl(b.records[p])
  }

  ghost predicate Contract(r: Request, b: State, a: State, outcome: Outcome, effect: Effect) {
    Requires(r, b) && a.records == b.records && effect.persistentWrites == {} &&
    exists p: string :: Normalized(r.rawParcel, p) &&
                        ((|p| != 10 && effect.searchUrl == NoText &&
                          effect.submittedParcel == NoText && effect.observed == NoObservation &&
                          a.pageUrl == b.pageUrl && outcome == Raised(InvalidInput)) ||
                         (TenDigits(p) && effect.searchUrl ==
                                          SomeText("https://info.kingcounty.gov/Assessor/eRealProperty/default.aspx") &&
                          ((effect.submittedParcel == SomeText(p) &&
                            ((exists u: string, actual: string ::
                                effect.observed == DashboardPage(u, actual) && a.pageUrl == u &&
                                TenDigits(actual) &&
                                ((actual == p && CanonicalDashboard(b, p, u) &&
                                  outcome == Returned(PropertyResult(p, Found, SomeText(u)))) ||
                                 (actual != p && outcome == Raised(WrongParcel(actual))))) ||
                             (exists u: string, left: string, right: string ::
                                effect.observed == MissPage(u, left, right) && a.pageUrl == u &&
                                p !in b.records && outcome == Returned(PropertyResult(p, NotFound, NoText))) ||
                             (exists u: string :: effect.observed == OtherPage(u) &&
                                                  a.pageUrl == u && outcome == Raised(UnrecognizedResponse)))) ||
                           (exists u: string :: effect.observed == BrowserFailure(u) &&
                                                a.pageUrl == u &&
                                                (effect.submittedParcel == NoText || effect.submittedParcel == SomeText(p)) &&
                                                outcome == Raised(BrowserError)))))
  }
}
