// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_word__recents/list_word_recent_documents.py

module Contract_list_word_recent_documents_312abc72 {

  // Abstract Recent rows are the rendered table snapshot; fiber fields are extracted candidates.
  // The model specifies observable results and effects, not Playwright or React traversal.
  datatype WordRecentsRequest = RequestedRecents(maxResults: int)
  datatype WordRecentDocument = RecentDocument(name: string, modifiedAt: string, modifiedBy: string, location: string, url: string)
  datatype WordRecentsResult = RecentsValue(maxResults: int, documents: seq<WordRecentDocument>, totalReturned: int)
  datatype Outcome = Completed(value: WordRecentsResult) | InvalidMax | LoadTimeout | ExtractionFailure | NavigationFailure

  datatype RecentRow = Row(rowKey: string, accountKey: string, visibleName: string, openedText: string, actorText: string, visibleLocation: string, sourceLocation: string, webUrl: string, metadataUrl: string, spoUrl: string)
  datatype RecentView = LoadingView | EmptyView | PopulatedView(rows: seq<RecentRow>)
  datatype PageState = PageState(accountId: string, browserId: string, pageId: string, browserOpen: bool, signedIn: bool, site: string, officeData: map<string, string>, recentTabSelected: bool, descendingOpened: bool, view: RecentView)
  datatype Action = Navigate | DomRead | ClickDocument | OpenDocument | PreviewDocument | SwitchTab | ChangeSort | Favorite | Share | Rename | Scroll | Mutate | LaunchBrowser | CloseBrowser
  datatype Effects = Effects(actions: set<Action>, navigationTarget: string)

  ghost function DefaultRequest(): WordRecentsRequest { RequestedRecents(20) }
  ghost function FirstNonempty(a: string, b: string): string { if a != "" then a else b }
  ghost function DocumentOf(row: RecentRow): WordRecentDocument {
    RecentDocument(row.visibleName, row.openedText, row.actorText,
                   FirstNonempty(row.visibleLocation, row.sourceLocation),
                   FirstNonempty(row.webUrl, FirstNonempty(row.metadataUrl, row.spoUrl)))
  }
  ghost predicate Requires(req: WordRecentsRequest, before: PageState) {
    before.browserOpen && before.signedIn
  }
  ghost predicate Frame(before: PageState, after: PageState) {
    after.accountId == before.accountId && after.browserId == before.browserId &&
    after.pageId == before.pageId && after.browserOpen == before.browserOpen &&
    after.signedIn == before.signedIn && after.officeData == before.officeData &&
    after.recentTabSelected == before.recentTabSelected &&
    after.descendingOpened == before.descendingOpened
  }
  ghost predicate SafeEffects(eff: Effects) {
    eff.actions <= {Navigate, DomRead}
  }
  ghost predicate RowsMatch(req: WordRecentsRequest, after: PageState, rows: seq<RecentRow>, value: WordRecentsResult) {
    |rows| > 0 && value.maxResults == req.maxResults &&
    |value.documents| <= |rows| &&
    |value.documents| == (if req.maxResults < |rows| then req.maxResults else |rows|) &&
    value.totalReturned == |value.documents| &&
    (forall i | 0 <= i < |rows| ::
       rows[i].visibleName != "" && rows[i].accountKey == after.accountId &&
       rows[i].rowKey in after.officeData) &&
    (forall i | 0 <= i < |value.documents| ::
       value.documents[i] == DocumentOf(rows[i]))
  }
  ghost predicate Contract(req: WordRecentsRequest, before: PageState, after: PageState, outcome: Outcome, eff: Effects) {
    Requires(req, before) && Frame(before, after) && SafeEffects(eff) &&
    (if req.maxResults <= 0 then
       outcome.InvalidMax? && after == before && eff.actions == {} && eff.navigationTarget == ""
     else
       eff.navigationTarget == "https://www.office.com/launch/word" &&
       Navigate in eff.actions &&
       (if outcome.Completed? then
          DomRead in eff.actions && after.site == "word.cloud.microsoft" &&
          ((after.view.EmptyView? &&
            outcome.value == RecentsValue(req.maxResults, [], 0)) ||
           (after.view.PopulatedView? &&
            RowsMatch(req, after, after.view.rows, outcome.value)))
        else
          outcome.LoadTimeout? || outcome.ExtractionFailure? || outcome.NavigationFailure?))
  }
}
