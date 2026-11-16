// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_sharepoint__page_text/extract_sharepoint_page_text.py

module Contract_extract_sharepoint_page_text_20152073 {

  // PageView is the DOM snapshot read after navigation. siteData abstracts persistent SharePoint state.
  // Rendering, network timing, and Playwright failures remain outside this abstract action model.
  datatype Request = Request(pageUrl: string, maxChars: int)
  datatype Result = Result(resultUrl: string, title: string, text: string, charCount: int, truncated: bool)
  datatype Control = Control(titleArea: bool, visibleText: string)
  datatype PageView = PageView(viewUrl: string, canvasPresent: bool, controls: seq<Control>, titleNodeExtracted: string, browserTitle: string)
  datatype State = State(browserId: string, tabId: string, accountId: string, browserOpen: bool, signedIn: bool, currentUrl: string, view: PageView, siteData: map<string, string>)
  datatype Event = Navigation(targetUrl: string) | DomRead | Delay | ClickLink | EditPart | CloseBrowser | SignIn
  datatype Outcome = Success(value: Result) | Invalid(message: string) | Error(detail: string)

  ghost function DefaultRequest(url: string): Request { Request(url, 20000) }
  ghost function Code(c: char): int { c as int }
  ghost predicate White(c: char) {
    Code(c) == 32 || (9 <= Code(c) && Code(c) <= 13) || Code(c) == 0x85 || Code(c) == 0xA0 || Code(c) == 0x1680 ||
    (0x2000 <= Code(c) && Code(c) <= 0x200A) || Code(c) == 0x2028 || Code(c) == 0x2029 || Code(c) == 0x202F || Code(c) == 0x205F || Code(c) == 0x3000
  }
  ghost predicate Ignored(c: char) {
    (0xE000 <= Code(c) && Code(c) <= 0xF8FF) || (0x200B <= Code(c) && Code(c) <= 0x200D) || Code(c) == 0xFEFF
  }
  // pending records a whitespace run after nonempty output; the final run is trimmed.
  ghost function Normalize(s: string, acc: string, pending: bool): string
    decreases |s|
  {
    if |s| == 0 then acc
    else if Ignored(s[0]) then Normalize(s[1..], acc, pending)
    else if White(s[0]) then Normalize(s[1..], acc, acc != "")
    else Normalize(s[1..], acc + (if pending then " " else "") + [s[0]], false)
  }
  ghost function CleanText(s: string): string { Normalize(s, "", false) }
  ghost function Title(p: PageView): string {
    var primary := CleanText(p.titleNodeExtracted);
    if primary != "" then primary else CleanText(p.browserTitle)
  }
  ghost function Sections(cs: seq<Control>): seq<string>
    decreases |cs|
  {
    if |cs| == 0 then [] else
    var rest := Sections(cs[1..]);
    var part := CleanText(cs[0].visibleText);
    if cs[0].titleArea || part == "" then rest else [part] + rest
  }
  ghost function JoinLines(parts: seq<string>): string
    decreases |parts|
  {
    if |parts| == 0 then "" else if |parts| == 1 then parts[0] else parts[0] + "\n" + JoinLines(parts[1..])
  }
  ghost predicate ValidRequest(req: Request) {
    req.maxChars > 0 && exists i | 0 <= i < |req.pageUrl| :: !White(req.pageUrl[i])
  }
  ghost predicate Requires(before: State, req: Request) {
    before.browserOpen && before.signedIn && before.browserId != "" && before.tabId != "" && before.accountId != ""
  }
  ghost predicate StructuralReady(p: PageView) { p.canvasPresent && |p.controls| > 0 }
  ghost predicate Output(req: Request, p: PageView, result: Result) {
    var full := JoinLines(Sections(p.controls));
    req.maxChars > 0 && result.resultUrl == req.pageUrl && result.title == Title(p) &&
    result.truncated == (|full| > req.maxChars) &&
    result.text == (if |full| > req.maxChars then full[..req.maxChars] else full) &&
    result.charCount == |result.text|
  }
  ghost predicate Frame(before: State, after: State) {
    before.siteData == after.siteData && before.browserId == after.browserId &&
    before.tabId == after.tabId && before.accountId == after.accountId &&
    before.browserOpen == after.browserOpen
  }
  ghost predicate AllowedEffects(req: Request, effects: seq<Event>) {
    forall i | 0 <= i < |effects| ::
      (effects[i].Navigation? && effects[i].targetUrl == req.pageUrl) || effects[i].DomRead? || effects[i].Delay?
  }
  ghost predicate NavigatedThenRead(req: Request, effects: seq<Event>) {
    exists i, j | 0 <= i < |effects| && 0 <= j < |effects| && i < j ::
      effects[i].Navigation? && effects[i].targetUrl == req.pageUrl && effects[j].DomRead?
  }
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, effects: seq<Event>) {
    Requires(before, req) && Frame(before, after) && AllowedEffects(req, effects) &&
    (if !ValidRequest(req) then
       outcome.Invalid? && after == before && effects == []
     else
       (outcome.Success? || outcome.Error?) &&
       (outcome.Success? ==>
          after.currentUrl == req.pageUrl && after.view.viewUrl == req.pageUrl &&
          StructuralReady(after.view) && Output(req, after.view, outcome.value) &&
          NavigatedThenRead(req, effects)))
  }
}
