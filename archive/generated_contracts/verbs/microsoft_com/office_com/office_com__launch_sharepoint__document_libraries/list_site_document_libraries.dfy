// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_sharepoint__document_libraries/list_site_document_libraries.py

module Contract_list_site_document_libraries_e04af808 {

  // Abstract rows represent data rows currently rendered in Site Contents; browser steps are intentional actions, not a Playwright simulation.
  datatype Request = Request(siteUrl: string)
  datatype Library = Library(name: string, itemCount: string, lastModified: string, url: string)
  datatype GridRow = GridRow(typeText: string, linkText: string, itemsText: string, modifiedText: string, href: string, hasAnchor: bool)
  datatype SiteContents = SiteContents(rows: seq<GridRow>)
  datatype SharePointState = SharePointState(sites: map<string, SiteContents>)
  datatype ResultData = ResultData(siteUrl: string, libraries: seq<Library>, totalLibraries: int)
  datatype FailureKind = InvalidInput | NavigationFailure | GridTimeout | ExtractionFailure
  datatype Result = Success(data: ResultData) | Failure(errorKind: FailureKind)
  datatype BrowserAction = NavigateHome(homeUrl: string) | WaitHome | NavigateContents(contentsUrl: string) | WaitGrid(timeoutSeconds: int) | ReadGrid | ClickLibrary | OpenDocument | ShowActions | SwitchView | ScrollGrid | Login | CloseBrowser
  datatype Effects = Effects(actions: seq<BrowserAction>, sharePointWrites: seq<string>, closedBrowser: bool, didLogin: bool)

  ghost predicate CanonicalContents(siteUrl: string, root: string, target: string) {
    exists cut: int, end: int ::
      0 < end <= cut <= |siteUrl| &&
      (cut == |siteUrl| || siteUrl[cut] == '?' || siteUrl[cut] == '#') &&
      (forall i | 0 <= i < cut :: siteUrl[i] != '?' && siteUrl[i] != '#') &&
      (forall i | end <= i < cut :: siteUrl[i] == '/') &&
      siteUrl[end - 1] != '/' && root == siteUrl[..end] &&
      target == root + "/_layouts/15/viewlsts.aspx"
  }

  ghost predicate Requires(req: Request) {
    exists root: string, target: string :: CanonicalContents(req.siteUrl, root, target)
  }

  ghost function Planned(req: Request, target: string): seq<BrowserAction> {
    [NavigateHome(req.siteUrl), WaitHome, NavigateContents(target), WaitGrid(30), ReadGrid]
  }

  ghost predicate SafeEffects(req: Request, target: string, eff: Effects) {
    eff.sharePointWrites == [] && !eff.closedBrowser && !eff.didLogin &&
    (exists n: int :: 0 <= n <= |Planned(req, target)| && eff.actions == Planned(req, target)[..n])
  }

  ghost predicate AbsoluteUrl(url: string) {
    exists scheme: string, remainder: string ::
      |scheme| > 0 && |remainder| > 0 && url == scheme + "://" + remainder
  }

  ghost predicate Selected(rows: seq<GridRow>, libraries: seq<Library>) {
    exists picked: seq<int> ::
      |picked| == |libraries| &&
      (forall j | 0 <= j < |picked| ::
         0 <= picked[j] < |rows| &&
         rows[picked[j]].typeText == "Document library" &&
         rows[picked[j]].hasAnchor &&
         libraries[j] == Library(rows[picked[j]].linkText, rows[picked[j]].itemsText,
                                 rows[picked[j]].modifiedText, rows[picked[j]].href) &&
         AbsoluteUrl(libraries[j].url)) &&
      (forall j | 0 <= j && j + 1 < |picked| :: picked[j] < picked[j + 1]) &&
      (forall i | 0 <= i < |rows| ::
         rows[i].typeText == "Document library" ==>
           (exists j | 0 <= j < |picked| :: picked[j] == i))
  }

  // A success is conditional on a caller-supplied site root and a rendered grid.
  // Failure preserves the SharePoint frame and forbids prohibited browser actions too.
  ghost predicate Contract(req: Request, before: SharePointState, after: SharePointState, result: Result, eff: Effects) {
    if !Requires(req) then
      result.Failure? && result.errorKind == InvalidInput && before == after &&
      eff.actions == [] && eff.sharePointWrites == [] && !eff.closedBrowser && !eff.didLogin
    else
      exists root: string, target: string ::
        CanonicalContents(req.siteUrl, root, target) &&
        before == after && SafeEffects(req, target, eff) &&
        (if result.Success? then
           root in before.sites && |before.sites[root].rows| > 0 &&
           eff.actions == Planned(req, target) &&
           result.data.siteUrl == req.siteUrl &&
           Selected(before.sites[root].rows, result.data.libraries) &&
           result.data.totalLibraries == |result.data.libraries|
         else
           result.errorKind != InvalidInput &&
           (result.errorKind == GridTimeout ==> |eff.actions| <= 4))
  }
}
