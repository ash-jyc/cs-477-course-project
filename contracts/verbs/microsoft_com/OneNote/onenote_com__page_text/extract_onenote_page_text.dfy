// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/OneNote/onenote_com__page_text/extract_onenote_page_text.py

module Contract_extract_onenote_page_text_534dcfb9 {

  // Captured data is a typed observation of browser rendering and parsed URL metadata. This model specifies decisions over it, not browser or parser internals.
  datatype Request = Request(pageUrl: string, maxChars: int)
  datatype PageKey = PageKey(accountId: string, pageId: string)
  datatype PageRecord = PageRecord(storedTitle: string)
  datatype State = State(browserId: string, accountId: string, browserOpen: bool, targetTab: string, tabs: map<string, string>, pages: map<PageKey, PageRecord>, resolvedPages: map<string, PageKey>)
  datatype Target = NoTarget | DisplayTarget(displayName: string) | FileTarget(fileStem: string)
  datatype DocPath = NoDoc | SectionDoc(notebookFolder: string, sectionStem: string)
  datatype ParentTitle = NoParentTitle | NotebookTitle(notebookTitle: string) | SectionFileTitle(fileTitle: string)
  datatype BodyWait = Stable(lengths: seq<nat>) | Capped(elapsedMs: nat)
  datatype Observation = Absent | Captured(key: PageKey, loadedUrl: string, frameUrl: string, panelMounted: bool, readyAriaTitle: string, ariaTitle: string, titleParagraph: string, rawLines: seq<string>, topTarget: Target, frameTarget: Target, docPath: DocPath, parentTitle: ParentTitle, bodyWait: BodyWait)
  datatype Result = Result(pageUrl: string, pageTitle: string, sectionName: string, notebookName: string, text: string, charCount: nat, truncated: bool)
  datatype ErrorKind = InvalidUrl | InvalidLimit | ViewerTimeout | LoadFailure
  datatype Outcome = Returned(value: Result) | Raised(error: ErrorKind)
  datatype Effect = Go(goTab: string, goUrl: string) | Inspect(readKey: PageKey) | ClickControl | InputEditor | ToggleSection | CloseAttachedBrowser | WritePage
  ghost predicate Horizontal(c: char) {
    var n := c as int;
    n == 9 || n == 11 || n == 12 || n == 28 || n == 29 || n == 30 || n == 31 || n == 32 || n == 133 || n == 160 || n == 5760 || 8192 <= n <= 8202 || n == 8232 || n == 8233 || n == 8239 || n == 8287 || n == 12288
  }
  ghost predicate White(c: char) { Horizontal(c) || c as int == 10 || c as int == 13 }
  ghost predicate Noise(c: char) { var n := c as int; 57344 <= n <= 63743 || 8203 <= n <= 8205 || n == 65279 }
  ghost function RemoveNoise(s: string): string decreases |s| {
    if |s| == 0 then "" else (if Noise(s[0]) then "" else s[..1]) + RemoveNoise(s[1..])
  }
  ghost function CollapseHorizontal(s: string): string decreases |s| {
    if |s| == 0 then ""
    else if Horizontal(s[0]) then (if |s| == 1 || !Horizontal(s[1]) then " " else "") + CollapseHorizontal(s[1..])
    else s[..1] + CollapseHorizontal(s[1..])
  }
  ghost function TrimWhite(s: string): string decreases |s| {
    if |s| == 0 then ""
    else if White(s[0]) then TrimWhite(s[1..])
    else if White(s[|s|-1]) then TrimWhite(s[..|s|-1])
    else s
  }
  ghost function CleanLine(s: string): string { TrimWhite(CollapseHorizontal(RemoveNoise(s))) }
  ghost function CleanBody(lines: seq<string>): string decreases |lines| {
    if |lines| == 0 then ""
    else if CleanLine(lines[0]) == "" then CleanBody(lines[1..])
    else if CleanBody(lines[1..]) == "" then CleanLine(lines[0])
    else CleanLine(lines[0]) + "\n" + CleanBody(lines[1..])
  }
  ghost function Clip(s: string, cap: int): string { if cap >= 0 && |s| > cap then s[..cap] else s }
  ghost function Contains(s: string, part: string): bool decreases |s| {
    if |part| > |s| then false
    else if s[..|part|] == part then true
    else if |s| == 0 then false
    else Contains(s[1..], part)
  }
  ghost function TargetName(t: Target): string {
    if t.DisplayTarget? then t.displayName else if t.FileTarget? then t.fileStem else ""
  }
  ghost function DocSectionName(d: DocPath): string { if d.SectionDoc? then d.sectionStem else "" }
  ghost function DocNotebookName(d: DocPath): string { if d.SectionDoc? then d.notebookFolder else "" }
  ghost function ChosenSection(o: Observation): string {
    if !o.Captured? then ""
    else if TargetName(o.topTarget) != "" then TargetName(o.topTarget)
    else if TargetName(o.frameTarget) != "" then TargetName(o.frameTarget)
    else DocSectionName(o.docPath)
  }
  ghost function ChosenNotebook(o: Observation): string {
    if !o.Captured? then ""
    else if DocNotebookName(o.docPath) != "" then DocNotebookName(o.docPath)
    else if o.parentTitle.NotebookTitle? then TrimWhite(o.parentTitle.notebookTitle)
    else ""
  }
  ghost function ChosenTitle(o: Observation): string {
    if !o.Captured? then ""
    else if |o.ariaTitle| >= 11 && o.ariaTitle[..11] == "Page Title " && TrimWhite(o.ariaTitle[11..]) != "" then TrimWhite(o.ariaTitle[11..])
    else TrimWhite(o.titleParagraph)
  }
  ghost predicate WaitSatisfied(w: BodyWait) {
    if w.Stable? then |w.lengths| >= 3 && w.lengths[|w.lengths|-1] > 0 && w.lengths[|w.lengths|-1] == w.lengths[|w.lengths|-2] && w.lengths[|w.lengths|-2] == w.lengths[|w.lengths|-3]
    else w.elapsedMs >= 30000
  }
  ghost predicate ValidInput(r: Request) { TrimWhite(r.pageUrl) != "" && r.maxChars > 0 }
  ghost predicate Requires(r: Request, before: State) {
    ValidInput(r) && before.browserOpen && before.accountId != "" && before.targetTab in before.tabs
  }
  ghost predicate Ready(before: State, o: Observation) {
    o.Captured? && Contains(o.frameUrl, "onenoteframe.aspx") && o.panelMounted &&
    |o.readyAriaTitle| >= 11 && o.readyAriaTitle[..11] == "Page Title " && TrimWhite(o.readyAriaTitle[11..]) != "" &&
    WaitSatisfied(o.bodyWait) && o.key.accountId == before.accountId && o.key in before.pages &&
    o.loadedUrl in before.resolvedPages && before.resolvedPages[o.loadedUrl] == o.key
  }
  ghost predicate SafeFrame(r: Request, before: State, after: State, effects: seq<Effect>) {
    after.pages == before.pages && after.resolvedPages == before.resolvedPages &&
    after.browserId == before.browserId && after.accountId == before.accountId &&
    after.browserOpen == before.browserOpen && after.targetTab == before.targetTab &&
    after.tabs.Keys == before.tabs.Keys &&
    (forall tab | tab in before.tabs :: tab != before.targetTab ==> after.tabs[tab] == before.tabs[tab]) &&
    (forall i | 0 <= i < |effects| ::
       (effects[i].Go? && effects[i].goTab == before.targetTab && effects[i].goUrl == r.pageUrl) ||
       (effects[i].Inspect? && effects[i].readKey.accountId == before.accountId && effects[i].readKey in before.pages))
  }
  ghost predicate Successful(r: Request, before: State, after: State, out: Outcome, o: Observation, effects: seq<Effect>) {
    Requires(r, before) && Ready(before, o) && out.Returned? &&
    (exists i | 0 <= i < |effects| :: effects[i] == Go(before.targetTab, r.pageUrl)) &&
    (exists i | 0 <= i < |effects| :: effects[i] == Inspect(o.key)) &&
    before.targetTab in after.tabs && after.tabs[before.targetTab] == o.loadedUrl &&
    out.value.pageUrl == r.pageUrl && out.value.pageTitle == ChosenTitle(o) &&
    out.value.sectionName == ChosenSection(o) && out.value.notebookName == ChosenNotebook(o) &&
    out.value.text == Clip(CleanBody(o.rawLines), r.maxChars) &&
    out.value.charCount == |out.value.text| && out.value.truncated == (|CleanBody(o.rawLines)| > r.maxChars)
  }
  ghost predicate Contract(r: Request, before: State, after: State, out: Outcome, o: Observation, effects: seq<Effect>) {
    SafeFrame(r, before, after, effects) &&
    (if TrimWhite(r.pageUrl) == "" then out == Raised(InvalidUrl) && after.tabs == before.tabs && |effects| == 0
     else if r.maxChars <= 0 then out == Raised(InvalidLimit) && after.tabs == before.tabs && |effects| == 0
     else if !Requires(r, before) then out.Raised?
     else if out.Returned? then Successful(r, before, after, out, o, effects)
     else out.Raised? && (out.error == LoadFailure || (out.error == ViewerTimeout && !Ready(before, o))))
  }
}
