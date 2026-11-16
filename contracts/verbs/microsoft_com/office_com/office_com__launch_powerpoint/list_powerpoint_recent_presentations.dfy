// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_powerpoint/list_powerpoint_recent_presentations.py

module Contract_list_powerpoint_recent_presentations_2533f64e {

  // RecentRow represents a real table row after DOM text cleanup; browser parsing is abstracted.
  // Effects.actions is the complete interaction trace for this invocation.
  datatype Request = Request(maxResults: int)
  datatype RecentRow = RecentRow(nameText: string, openedText: string, actorText: string, descriptionText: string, sourceText: string, webUrl: string, alternateUrl: string, spoUrl: string)
  datatype Presentation = Presentation(name: string, modifiedAt: string, modifiedBy: string, location: string, url: string)
  datatype Result = Success(maxResults: int, presentations: seq<Presentation>, totalReturned: int) | InvalidMaximum | TimedOut | ExtractionFailed
  datatype Terminal = Loading | Populated | EmptyList
  datatype State = State(browserId: string, pageId: string, accountId: string, currentUrl: string, officeRecents: map<string, seq<RecentRow>>, rows: seq<RecentRow>, terminal: Terminal, tablePresent: bool)
  datatype Interaction = Navigate(destination: string) | ReadDom | Wait
  datatype Effects = Effects(actions: seq<Interaction>)

  ghost function DefaultRequest(): Request { Request(20) }
  ghost function MinCount(a: int, b: int): int { if a <= b then a else b }
  ghost function RowLocation(r: RecentRow): string { if r.descriptionText != "" then r.descriptionText else r.sourceText }
  ghost function RowUrl(r: RecentRow): string {
    if r.webUrl != "" then r.webUrl
    else if r.alternateUrl != "" then r.alternateUrl
    else r.spoUrl
  }
  ghost function Project(r: RecentRow): Presentation {
    Presentation(r.nameText, r.openedText, r.actorText, RowLocation(r), RowUrl(r))
  }
  ghost predicate HasPrefix(s: string, prefix: string) {
    |prefix| <= |s| && s[..|prefix|] == prefix
  }
  ghost predicate ValidRows(rows: seq<RecentRow>) {
    forall i | 0 <= i < |rows| :: rows[i].nameText != ""
  }
  ghost predicate Requires(req: Request, before: State) {
    before.accountId in before.officeRecents
  }
  ghost predicate Frame(before: State, after: State) {
    after.browserId == before.browserId &&
    after.pageId == before.pageId &&
    after.accountId == before.accountId &&
    after.officeRecents == before.officeRecents
  }
  ghost predicate Allowed(e: Effects) {
    |e.actions| > 0 &&
    e.actions[0] == Navigate("https://www.office.com/launch/powerpoint") &&
    (forall i | 0 <= i < |e.actions| ::
       e.actions[i].ReadDom? || e.actions[i].Wait? ||
       (i == 0 && e.actions[i] == Navigate("https://www.office.com/launch/powerpoint")))
  }
  ghost predicate SuccessShape(req: Request, after: State, out: Result) {
    out.Success? &&
    out.maxResults == req.maxResults &&
    out.totalReturned == |out.presentations| &&
    |out.presentations| == MinCount(req.maxResults, |after.rows|) &&
    |out.presentations| <= |after.rows| &&
    (forall i | 0 <= i < |out.presentations| && i < |after.rows| ::
       out.presentations[i] == Project(after.rows[i]))
  }
  ghost predicate Contract(req: Request, before: State, after: State, out: Result, eff: Effects) {
    Requires(req, before) &&
    (if req.maxResults <= 0 then
       out.InvalidMaximum? && after == before && |eff.actions| == 0
     else
       Frame(before, after) && Allowed(eff) &&
       (if out.Success? then
          HasPrefix(after.currentUrl, "https://powerpoint.cloud.microsoft/") &&
          after.accountId in after.officeRecents &&
          after.rows == after.officeRecents[after.accountId] &&
          ((after.terminal.EmptyList? && |after.rows| == 0) ||
           (after.terminal.Populated? && after.tablePresent &&
            |after.rows| > 0 && ValidRows(after.rows))) &&
          SuccessShape(req, after, out)
        else
          (out.TimedOut? && after.terminal.Loading?) ||
          (out.ExtractionFailed? && after.terminal.Populated? && !after.tablePresent)))
  }
}
