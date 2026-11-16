// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/overleaf_com/create_from_template/overleaf_create_from_template.py

module Contract_overleaf_create_from_template_530b1f6e {

  // Browser observations are abstracted as state; this is an action contract, not a Playwright model.
  datatype Request = Request(templateUrl: string)
  datatype Template = Template(title: string, files: map<string, string>)
  datatype Project = Project(ownerId: string, originUrl: string, projectName: string, files: map<string, string>, editorUrl: string, editorMatchOffset: nat)
  datatype State = State(accountId: string, browserAttached: bool, signedIn: bool, pageUrl: string, templates: map<string, Template>, projects: map<string, Project>)
  datatype ErrorKind = InvalidUrl | AuthenticationRequired | TemplateNotAvailable | EditorUnavailable
  datatype Result = Succeeded(resultTemplateUrl: string, resultTemplateName: string, resultProjectUrl: string, created: bool) | Failed(errorKind: ErrorKind)
  datatype Effect = Navigated(destination: string) | Created(createdId: string) | SourceEdited(editedId: string) | Compiled(compiledId: string) | Shared(sharedId: string) | Trashed(trashedId: string) | Renamed(renamedId: string)

  ghost predicate Prefix(s: string, p: string) { |s| >= |p| && s[..|p|] == p }
  ghost function LowerAscii(c: char): char {
    if 'A' <= c && c <= 'Z' then ((c as int) + 32) as char else c
  }
  ghost function FoldAscii(s: string): string {
    seq(|s|, i requires 0 <= i < |s| => LowerAscii(s[i]))
  }
  ghost predicate ValidGalleryUrl(url: string) {
    Prefix(FoldAscii(url), "https://www.overleaf.com/latex/templates/") ||
    Prefix(FoldAscii(url), "http://www.overleaf.com/latex/templates/") ||
    Prefix(FoldAscii(url), "https://overleaf.com/latex/templates/") ||
    Prefix(FoldAscii(url), "http://overleaf.com/latex/templates/")
  }
  ghost predicate HexDigit(c: char) {
    ('0' <= c && c <= '9') || ('a' <= c && c <= 'f') || ('A' <= c && c <= 'F')
  }
  ghost predicate EditorUrlFor(url: string, pid: string, offset: nat) {
    |pid| >= 16 &&
    (forall i | 0 <= i < |pid| :: HexDigit(pid[i])) &&
    offset + |"/project/"| + |pid| <= |url| &&
    url[offset..offset + |"/project/"| + |pid|] == "/project/" + pid &&
    (offset + |"/project/"| + |pid| == |url| ||
     !HexDigit(url[offset + |"/project/"| + |pid|]))
  }
  ghost predicate Requires(req: Request, before: State) {
    before.browserAttached && before.accountId != ""
  }
  ghost predicate PermittedEffects(effects: seq<Effect>) {
    forall e | e in effects :: e.Navigated? || e.Created?
  }
  ghost predicate ProjectFrame(before: State, after: State, effects: seq<Effect>) {
    after.accountId == before.accountId && after.templates == before.templates &&
    (forall pid | pid in before.projects.Keys ::
       pid in after.projects.Keys && after.projects[pid] == before.projects[pid]) &&
    (forall pid | pid in after.projects.Keys && pid !in before.projects.Keys ::
       Created(pid) in effects) &&
    (forall e | e in effects && e.Created? ::
       e.createdId in after.projects.Keys && e.createdId !in before.projects.Keys) &&
    (forall a, b | a in after.projects.Keys && a !in before.projects.Keys &&
                   b in after.projects.Keys && b !in before.projects.Keys :: a == b)
  }
  ghost predicate NewProjectsAreCopies(req: Request, before: State, after: State) {
    forall pid | pid in after.projects.Keys && pid !in before.projects.Keys ::
      req.templateUrl in before.templates &&
      after.projects[pid].ownerId == before.accountId &&
      after.projects[pid].originUrl == req.templateUrl &&
      after.projects[pid].projectName == before.templates[req.templateUrl].title &&
      after.projects[pid].files == before.templates[req.templateUrl].files &&
      EditorUrlFor(after.projects[pid].editorUrl, pid, after.projects[pid].editorMatchOffset)
  }
  ghost predicate NoCreation(before: State, after: State, effects: seq<Effect>) {
    after.projects.Keys == before.projects.Keys &&
    (forall e | e in effects :: !e.Created?)
  }
  ghost predicate SuccessfulCopy(req: Request, before: State, after: State, result: Result, effects: seq<Effect>) {
    result.Succeeded? && req.templateUrl in before.templates &&
    result.created && result.resultTemplateUrl == req.templateUrl &&
    result.resultTemplateName == before.templates[req.templateUrl].title &&
    after.pageUrl == result.resultProjectUrl &&
    Navigated(req.templateUrl) in effects &&
    Navigated(result.resultProjectUrl) in effects &&
    (exists pid | pid in after.projects.Keys && pid !in before.projects.Keys ::
       after.projects[pid].editorUrl == result.resultProjectUrl)
  }
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effects: seq<Effect>) {
    Requires(req, before) && PermittedEffects(effects) &&
    ProjectFrame(before, after, effects) && NewProjectsAreCopies(req, before, after) &&
    (if !ValidGalleryUrl(req.templateUrl) then
       result == Failed(InvalidUrl) && NoCreation(before, after, effects)
     else if !before.signedIn then
       result == Failed(AuthenticationRequired) && NoCreation(before, after, effects)
     else if req.templateUrl !in before.templates then
       result == Failed(TemplateNotAvailable) && NoCreation(before, after, effects)
     else if !after.signedIn then
       result == Failed(AuthenticationRequired)
     else
       SuccessfulCopy(req, before, after, result, effects) ||
       result == Failed(EditorUnavailable))
  }
}
