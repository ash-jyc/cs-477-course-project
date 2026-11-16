// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/Microsoft_Employees/Benefits/benefitsdashboard_microsoft_com_medical_claims/export_medical_claims.py

module Contract_export_medical_claims_15de2812 {

  // Browser steps and file contents are semantic observations; selectors, timing, and Markdown escaping are outside this model.
  datatype Opt<T> = Missing | Some(value: T)
  datatype Request = Request(destinationFolder: string, filename: string, fromDate: Opt<string>, toDate: Opt<string>, status: Opt<string>, claimId: Opt<string>)
  datatype Filters = Filters(member: string, provider: string, filterFrom: Opt<string>, filterTo: Opt<string>, filterStatus: Opt<string>, filterClaimId: Opt<string>)
  datatype ClaimRow = ClaimRow(serviceDate: string, providerName: string, memberName: string, claimStatus: string, eob: string, responsibility: string, rowClaimId: string)
  datatype ClaimsView = ClaimsView(displayedRows: seq<ClaimRow>, visibleCount: Opt<nat>, summary: string)
  datatype MarkdownReport = MarkdownReport(reportFilters: Filters, reportCount: Opt<nat>, reportSummary: string, tableRows: seq<ClaimRow>)
  datatype FileWrite = FileWrite(writePath: string, writtenReport: MarkdownReport)
  datatype Step = OpenDashboard(url: string) | ReviewMedical(actionName: string) | CarrierTab(tabAccount: string) | ManageClaims | FilterClaims | SetMember(memberValue: string) | SetProvider(providerValue: string) | SetFrom(fromValue: string) | SetTo(toValue: string) | SetStatus(statusValue: string) | SetClaimId(idValue: string) | Apply | ReadClaims(readAccount: string)
  datatype State = State(accountId: string, searches: map<Filters, ClaimsView>, folders: set<string>, files: map<string, MarkdownReport>)
  datatype Effect = Effect(steps: seq<Step>, writes: seq<FileWrite>, madeFolders: set<string>)
  datatype Result = Success(resultFolder: string, savedPath: string, fileName: string, appliedFilters: Filters, resultCount: Opt<nat>, exported: bool, summaryText: string, claims: seq<ClaimRow>) | Failure(failureReason: string)
  ghost function WantedFilters(r: Request): Filters { Filters("All members", "All providers", r.fromDate, r.toDate, r.status, r.claimId) }
  ghost function ChosenName(r: Request): string { if r.filename == "" then "medical_claims_results.md" else r.filename }
  // POSIX path spelling and a filename confined to its destination are explicit policy inferences.
  ghost predicate AbsoluteFolder(s: string) { |s| > 0 && s[0] == '/' && (|s| == 1 || s[|s|-1] != '/') }
  ghost predicate SafeName(s: string) { |s| > 0 && s != "." && s != ".." && (forall i | 0 <= i < |s| :: s[i] != '/') }
  ghost function TargetPath(r: Request): string { if r.destinationFolder == "/" then "/" + ChosenName(r) else r.destinationFolder + "/" + ChosenName(r) }
  ghost predicate DateShape(s: string) { |s| == 10 && s[2] == '/' && s[5] == '/' && (forall i | 0 <= i < |s| && i != 2 && i != 5 :: '0' <= s[i] <= '9') }
  ghost predicate OptionalDate(o: Opt<string>) { if o.Some? then DateShape(o.value) else true }
  ghost predicate AllowedStatus(o: Opt<string>) { if o.Some? then o.value in {"In process", "Processed", "Attention required", "Claim denied", "Claim received"} else true }
  ghost predicate Requires(r: Request, before: State) { AbsoluteFolder(r.destinationFolder) && SafeName(ChosenName(r)) && OptionalDate(r.fromDate) && OptionalDate(r.toDate) && AllowedStatus(r.status) && before.accountId != "" }
  ghost function ExpectedSteps(r: Request, account: string): seq<Step> {
    [OpenDashboard("https://benefitsdashboard.microsoft.com/"), ReviewMedical("Review claims"), CarrierTab(account), ManageClaims, FilterClaims, SetMember("All members"), SetProvider("All providers")]
    + (if r.fromDate.Some? then [SetFrom(r.fromDate.value)] else [])
    + (if r.toDate.Some? then [SetTo(r.toDate.value)] else [])
    + (if r.status.Some? then [SetStatus(r.status.value)] else [])
    + (if r.claimId.Some? then [SetClaimId(r.claimId.value)] else [])
    + [Apply, ReadClaims(account)]
  }
  ghost predicate Prefix(part: seq<Step>, whole: seq<Step>) { |part| <= |whole| && part == whole[..|part|] }
  ghost predicate Frame(r: Request, before: State, after: State, effect: Effect) {
    before.accountId == after.accountId && before.searches == after.searches
    && effect.madeFolders <= {r.destinationFolder}
    && after.folders == before.folders + effect.madeFolders
    && |effect.writes| <= 1
    && (if |effect.writes| == 1 then
          effect.writes[0].writePath == TargetPath(r)
          && after.files == before.files[effect.writes[0].writePath := effect.writes[0].writtenReport]
        else after.files == before.files)
  }
  ghost predicate Successful(r: Request, before: State, result: Result, effect: Effect) {
    var f := WantedFilters(r);
    f in before.searches
    && result == Success(r.destinationFolder, TargetPath(r), ChosenName(r), f, before.searches[f].visibleCount, true, before.searches[f].summary, before.searches[f].displayedRows)
    && effect.steps == ExpectedSteps(r, before.accountId)
    && effect.madeFolders == (if r.destinationFolder in before.folders then {} else {r.destinationFolder})
    && effect.writes == [FileWrite(TargetPath(r), MarkdownReport(f, before.searches[f].visibleCount, before.searches[f].summary, before.searches[f].displayedRows))]
  }
  ghost predicate Failed(r: Request, before: State, result: Result, effect: Effect) {
    result.Failure? && Prefix(effect.steps, ExpectedSteps(r, before.accountId))
  }
  ghost predicate Contract(r: Request, before: State, after: State, result: Result, effect: Effect) {
    Requires(r, before) && Frame(r, before, after, effect)
    && (Successful(r, before, result, effect) || Failed(r, before, result, effect))
  }
}
