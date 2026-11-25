// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/Microsoft_Employees/Benefits/benefitsdashboard_microsoft_com__vision_claims/export_vision_claims.py

module Contract_export_vision_claims_47e42438 {

  // Carrier stages are abstract observations after status selection and successive load clicks.
  // MarkdownReport models required content, not the exact serialized Markdown bytes.
  datatype OptionalText = Missing | Present(value: string)
  datatype Request = VisionExportRequest(destinationFolder: string, filename: OptionalText,
                                         fromDate: OptionalText, toDate: OptionalText, memberName: OptionalText,
                                         claimStatus: OptionalText, claimId: OptionalText)
  datatype AppliedFilters = AppliedFilters(memberName: OptionalText, fromDate: OptionalText,
                                           toDate: OptionalText, claimStatus: OptionalText, claimId: OptionalText)
  datatype ClaimCard = ClaimCard(number: string, member: string, groupName: string,
                                 serviceDate: string, status: string, providerName: string)
  datatype ClaimRow = ClaimRow(number: string, member: string, groupName: string,
                               serviceDate: string, status: string, providerName: string, eobAvailable: bool)
  datatype ButtonState = Absent | Disabled | Enabled
  datatype Stage = Stage(cards: seq<ClaimCard>, button: ButtonState)
  datatype CarrierData = CarrierData(accountId: string, statusOptions: set<string>,
                                     stages: map<OptionalText, seq<Stage>>, dateRangeText: string, eobNumbers: set<string>)
  datatype FileKey = FileKey(folder: string, baseName: string)
  datatype MarkdownReport = MarkdownReport(requested: Request, applied: AppliedFilters,
                                           unavailable: seq<string>, displayedRange: string, tableRows: seq<ClaimRow>)
  datatype World = WorldState(accountId: string, sourceTab: string, tabs: map<string,string>,
                              carrier: CarrierData, folders: set<string>, files: map<FileKey,MarkdownReport>)
  datatype NavStep = OpenBenefits | ClickVision | OpenEyeMed | LoadDashboard | OpenClaims
  datatype Effect = ExportEffect(target: FileKey, openedTab: string, steps: seq<NavStep>,
                                 selectedStatus: OptionalText, loadClicks: nat, written: MarkdownReport)
  datatype Result = ExportResult(destinationFolder: string, savedPath: string, fileName: string,
                                 appliedFilters: AppliedFilters, unavailableFilters: seq<string>, resultCount: nat,
                                 dateRangeText: string, exported: bool, claims: seq<ClaimRow>)

  ghost predicate NonEmpty(x: OptionalText) { x.Present? && x.value != "" }
  ghost function EffectiveName(r: Request): string {
    if NonEmpty(r.filename) then r.filename.value else "vision_claims_results.md"
  }
  // Inference: a filename is one Unix path component so the report stays in its folder.
  ghost predicate SafeFileName(s: string) {
    s != "" && s != "." && s != ".." &&
    (forall i | 0 <= i < |s| :: s[i] != '/')
  }
  ghost function SavedPath(folder: string, name: string): string {
    if folder == "/" then "/" + name else folder + "/" + name
  }
  ghost function Selected(r: Request, c: CarrierData): OptionalText {
    if NonEmpty(r.claimStatus) && r.claimStatus.value in c.statusOptions
    then r.claimStatus else Missing
  }
  ghost function ExpectedApplied(chosen: OptionalText): AppliedFilters {
    AppliedFilters(Missing, Missing, Missing, chosen, Missing)
  }
  ghost function ExpectedUnavailable(r: Request, c: CarrierData): seq<string> {
    (if NonEmpty(r.memberName) then ["member_name"] else []) +
    (if NonEmpty(r.fromDate) then ["from_date"] else []) +
    (if NonEmpty(r.toDate) then ["to_date"] else []) +
    (if NonEmpty(r.claimId) then ["claim_id"] else []) +
    (if NonEmpty(r.claimStatus) && !(r.claimStatus.value in c.statusOptions)
     then ["claim_status"] else [])
  }
  ghost predicate ValidStages(xs: seq<Stage>, chosen: OptionalText) {
    |xs| > 0 &&
    (forall i | 0 <= i < |xs| - 1 ::
       xs[i].button.Enabled? &&
       (i + 1 < |xs| - 1 ==> |xs[i+1].cards| > |xs[i].cards|)) &&
    (xs[|xs|-1].button.Enabled? ==>
       |xs| > 1 && |xs[|xs|-1].cards| <= |xs[|xs|-2].cards|) &&
    (forall i | 0 <= i < |xs| ::
       chosen.Present? ==>
         (forall j | 0 <= j < |xs[i].cards| :: xs[i].cards[j].status == chosen.value))
  }
  ghost function Rows(cards: seq<ClaimCard>, eobs: set<string>): seq<ClaimRow> {
    seq(|cards|, i requires 0 <= i < |cards| =>
      ClaimRow(cards[i].number, cards[i].member, cards[i].groupName,
               cards[i].serviceDate, cards[i].status, cards[i].providerName,
               cards[i].number in eobs))
  }
  ghost predicate Requires(r: Request, before: World) {
    |r.destinationFolder| > 0 && r.destinationFolder[0] == '/' &&
    SafeFileName(EffectiveName(r)) &&
    before.sourceTab in before.tabs && before.carrier.accountId == before.accountId &&
    Selected(r, before.carrier) in before.carrier.stages &&
    ValidStages(before.carrier.stages[Selected(r, before.carrier)],
                Selected(r, before.carrier))
  }
  ghost predicate Contract(r: Request, before: World, after: World,
                           result: Result, effect: Effect) {
    Requires(r, before) &&
    (var chosen := Selected(r, before.carrier);
     var xs := before.carrier.stages[chosen];
     var rows := Rows(xs[|xs|-1].cards, before.carrier.eobNumbers);
     effect.target == FileKey(r.destinationFolder, EffectiveName(r)) &&
     effect.openedTab !in before.tabs && effect.openedTab != before.sourceTab &&
     effect.steps == [OpenBenefits, ClickVision, OpenEyeMed, LoadDashboard, OpenClaims] &&
     effect.selectedStatus == chosen && effect.loadClicks == |xs| - 1 &&
     result.destinationFolder == r.destinationFolder &&
     result.fileName == EffectiveName(r) &&
     result.savedPath == SavedPath(effect.target.folder, effect.target.baseName) &&
     result.appliedFilters == ExpectedApplied(chosen) &&
     result.unavailableFilters == ExpectedUnavailable(r, before.carrier) &&
     result.claims == rows && result.resultCount == |rows| &&
     result.dateRangeText == before.carrier.dateRangeText && result.exported &&
     effect.written == MarkdownReport(r, result.appliedFilters,
                                      result.unavailableFilters, result.dateRangeText, rows) &&
     after.accountId == before.accountId && after.sourceTab == before.sourceTab &&
     after.carrier == before.carrier &&
     after.folders == before.folders + {r.destinationFolder} &&
     after.files == before.files[effect.target := effect.written] &&
     after.tabs == (before.tabs[before.sourceTab :=
                    "https://benefitsdashboard.microsoft.com/"])[effect.openedTab :=
     "EyeMed Vision Benefits | My Claims"])
  }
}
