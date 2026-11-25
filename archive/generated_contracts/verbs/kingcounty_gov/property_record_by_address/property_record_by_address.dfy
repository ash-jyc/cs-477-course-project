// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/kingcounty_gov/property_record_by_address/property_record_by_address.py

module Contract_property_record_by_address_c029fcdb {

  // State records the assessor's canonical URL for each parcel; observations abstract browser behavior.
  datatype Request = AddressRequest(address: string)
  datatype Candidate = ParcelCandidate(candidateParcel: string, siteAddress: string, addressKey: string)
  datatype Status = Found | NotFound | MultipleMatches
  datatype Maybe<T> = Absent | Present(item: T)
  datatype Result = PropertyResult(query: string, status: Status, parcel: Maybe<string>, url: Maybe<string>, candidates: seq<Candidate>)
  datatype Outcome = Returned(value: Result) | EmptyAddress | MissingStreet | SelectionFailed | SearchFailed
  datatype State = AssessorState(canonicalUrls: map<string, string>)
  datatype SearchInput = SearchInput(query: string, street: string, zip: string, streetKey: string)
  datatype SearchView = DirectDashboard(directParcel: string, directUrl: string) | CandidateRows(rows: seq<Candidate>) | SiteMiss | Unclassified
  datatype Selection = NoSelection | Opened(openedParcel: string, openedUrl: string) | OpenFailed
  datatype SearchEffect = NotSearched | Searched(endpoint: string, input: SearchInput, view: SearchView, selection: Selection)
  datatype Effect = Effect(search: SearchEffect, recordWrites: set<string>)

  ghost predicate White(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate HasContent(s: string) { exists j: int | 0 <= j < |s| :: !White(s[j]) }
  ghost predicate HasStreetChar(s: string) { exists j: int | 0 <= j < |s| :: !White(s[j]) && s[j] != ',' }
  ghost predicate Requires(req: Request) { HasStreetChar(req.address) }
  ghost predicate TrimmedQuery(raw: string, q: string) {
    exists lo: int, hi: int ::
      0 <= lo <= hi <= |raw| && q == raw[lo..hi] &&
      (forall j: int | 0 <= j < lo :: White(raw[j])) &&
      (forall j: int | hi <= j < |raw| :: White(raw[j])) &&
      (q == "" || (!White(q[0]) && !White(q[|q|-1])))
  }
  ghost predicate StartsWith(s: string, prefix: string) { |prefix| <= |s| && s[..|prefix|] == prefix }
  ghost predicate EndsWith(s: string, suffix: string) { |suffix| <= |s| && s[|s|-|suffix|..] == suffix }
  // Keys represent the source's uppercase alphanumeric address normalization.
  ghost predicate Exact(i: SearchInput, c: Candidate) {
    StartsWith(c.addressKey, i.streetKey) && (i.zip == "" || EndsWith(c.addressKey, i.zip))
  }
  ghost predicate UniqueExact(i: SearchInput, cs: seq<Candidate>) {
    exists j: int | 0 <= j < |cs| :: Exact(i, cs[j]) &&
                                     (forall k: int | 0 <= k < |cs| :: Exact(i, cs[k]) ==> k == j)
  }
  ghost predicate SelectedExact(i: SearchInput, cs: seq<Candidate>, p: string) {
    UniqueExact(i, cs) && exists j: int | 0 <= j < |cs| :: Exact(i, cs[j]) && cs[j].candidateParcel == p
  }
  ghost predicate FoundResult(s: State, q: string, p: string, u: string, r: Result) {
    p in s.canonicalUrls && u == s.canonicalUrls[p] &&
    r.query == q && r.status == Found && r.parcel == Present(p) &&
    r.url == Present(u) && r.candidates == []
  }
  ghost predicate MultipleResult(q: string, cs: seq<Candidate>, r: Result) {
    r.query == q && r.status == MultipleMatches && r.parcel == Absent &&
    r.url == Absent && r.candidates == cs
  }
  ghost predicate MissResult(q: string, r: Result) {
    r.query == q && r.status == NotFound && r.parcel == Absent &&
    r.url == Absent && r.candidates == []
  }
  ghost predicate SearchOutcome(s: State, i: SearchInput, v: SearchView, sel: Selection, out: Outcome) {
    match v
    case DirectDashboard(p, u) =>
      sel == NoSelection && out.Returned? && FoundResult(s, i.query, p, u, out.value)
    case CandidateRows(cs) =>
      |cs| > 0 &&
      (forall j: int | 0 <= j < |cs| :: cs[j].candidateParcel != "" && cs[j].siteAddress != "") &&
      (if UniqueExact(i, cs) then
         match sel
         case Opened(p, u) =>
           if SelectedExact(i, cs, p) then out.Returned? && FoundResult(s, i.query, p, u, out.value)
           else out.SelectionFailed?
         case NoSelection => out.SelectionFailed?
         case OpenFailed => out.SelectionFailed?
       else sel == NoSelection && out.Returned? && MultipleResult(i.query, cs, out.value))
    case SiteMiss => sel == NoSelection && out.Returned? && MissResult(i.query, out.value)
    case Unclassified => sel == NoSelection && out.SearchFailed?
  }
  ghost predicate ValidRun(req: Request, s: State, e: Effect, out: Outcome) {
    e.search.Searched? &&
    e.search.endpoint == "https://info.kingcounty.gov/Assessor/eRealProperty/default.aspx" &&
    TrimmedQuery(req.address, e.search.input.query) && e.search.input.query != "" &&
    e.search.input.street != "" &&
    SearchOutcome(s, e.search.input, e.search.view, e.search.selection, out)
  }
  ghost predicate Contract(req: Request, before: State, after: State, out: Outcome, e: Effect) {
    before == after && e.recordWrites == {} &&
    (if !HasContent(req.address) then e.search == NotSearched && out.EmptyAddress?
     else if !Requires(req) then e.search == NotSearched && out.MissingStreet?
     else ValidRun(req, before, e, out))
  }
}
