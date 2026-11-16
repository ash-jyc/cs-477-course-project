// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_word/read_word_document.py

module Contract_read_word_document_fa51bcfc {

  // Documents are abstract snapshots of text observed in the WAC accessibility tree.
  // Effects describe attributable browser actions, not a browser implementation.
  datatype Request = Request(docUrl: string, maxChars: int)
  datatype Document = Document(tenant: string, headerTitle: string, tabTitle: string, rawParagraphs: seq<string>)
  datatype State = State(documents: map<string, Document>, signedTenants: set<string>, pageUrl: string, browserOpen: bool)
  // Error constructors represent exceptions, not returned Python dataclasses.
  datatype Result = Success(url: string, title: string, text: string, charCount: nat, truncated: bool) | BadUrl | BadLimit | ViewerFailure
  datatype Effect = GoTo(goUrl: string) | ReadDom(domUrl: string) | ReadAX(axUrl: string) | WaitForViewer | ManageCdp | TypeInBody | ClickInBody | SelectText | OpenMenu | Comment | Share | ChangeFormatting | Rename | Save | CloseBrowser | RelaunchBrowser | OtherInteraction
  ghost function DefaultMaxChars(): nat { 20000 }
  ghost predicate IsWhite(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate HasContent(s: string) { exists i | 0 <= i < |s| :: !IsWhite(s[i]) }
  ghost function NormalizeFrom(s: string, seen: bool): string
    decreases |s|
  {
    if |s| == 0 then ""
    else if IsWhite(s[0]) then
      if seen && HasContent(s[1..]) then " " + NormalizeFrom(s[1..], false)
      else NormalizeFrom(s[1..], false)
    else s[0..1] + NormalizeFrom(s[1..], true)
  }
  ghost function Normalize(s: string): string { NormalizeFrom(s, false) }
  ghost function BodyText(ps: seq<string>): string
    decreases |ps|
  {
    if |ps| == 0 then ""
    else if Normalize(ps[0]) == "" then BodyText(ps[1..])
    else if BodyText(ps[1..]) == "" then Normalize(ps[0])
    else Normalize(ps[0]) + "\n" + BodyText(ps[1..])
  }
  ghost function StripDocx(s: string): string {
    if |s| >= 5 && s[|s|-5..] == ".docx" then s[..|s|-5] else s
  }
  ghost function DocumentTitle(d: Document): string {
    if d.headerTitle != "" then d.headerTitle else StripDocx(d.tabTitle)
  }
  ghost function ReturnedText(d: Document, cap: nat): string {
    if |BodyText(d.rawParagraphs)| > cap then BodyText(d.rawParagraphs)[..cap]
    else BodyText(d.rawParagraphs)
  }
  ghost predicate Requires(req: Request, before: State) {
    before.browserOpen &&
    (req.docUrl in before.documents ==> before.documents[req.docUrl].tenant in before.signedTenants)
  }
  ghost predicate AllowedEffect(e: Effect) {
    e.GoTo? || e.ReadDom? || e.ReadAX? || e.WaitForViewer? || e.ManageCdp?
  }
  ghost predicate EffectsScoped(req: Request, effects: seq<Effect>) {
    forall i | 0 <= i < |effects| ::
      (effects[i].GoTo? ==> effects[i].goUrl == req.docUrl) &&
      (effects[i].ReadDom? ==> effects[i].domUrl == req.docUrl) &&
      (effects[i].ReadAX? ==> effects[i].axUrl == req.docUrl)
  }
  ghost predicate HasNavigation(req: Request, effects: seq<Effect>) {
    exists i | 0 <= i < |effects| :: effects[i].GoTo? && effects[i].goUrl == req.docUrl
  }
  ghost predicate HasBodyRead(req: Request, effects: seq<Effect>) {
    exists i | 0 <= i < |effects| :: effects[i].ReadAX? && effects[i].axUrl == req.docUrl
  }
  ghost predicate SuccessMatches(req: Request, before: State, result: Result) {
    result.Success? && req.maxChars > 0 && req.docUrl in before.documents &&
    before.documents[req.docUrl].tenant in before.signedTenants &&
    result.url == req.docUrl &&
    result.title == DocumentTitle(before.documents[req.docUrl]) &&
    result.text == ReturnedText(before.documents[req.docUrl], req.maxChars) &&
    result.charCount == |result.text| &&
    result.truncated == (|BodyText(before.documents[req.docUrl].rawParagraphs)| > req.maxChars)
  }
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effects: seq<Effect>) {
    Requires(req, before) &&
    after.documents == before.documents &&
    after.signedTenants == before.signedTenants &&
    after.browserOpen == before.browserOpen &&
    (forall i | 0 <= i < |effects| :: AllowedEffect(effects[i])) &&
    EffectsScoped(req, effects) &&
    (if !HasContent(req.docUrl) then
       result.BadUrl? && after == before && |effects| == 0
     else if req.maxChars <= 0 then
       result.BadLimit? && after == before && |effects| == 0
     else if result.Success? then
       SuccessMatches(req, before, result) &&
       HasNavigation(req, effects) && HasBodyRead(req, effects)
     else result.ViewerFailure?)
  }
}
