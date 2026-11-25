// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_word__shared/list_word_shared_documents.py

module Contract_list_word_shared_documents_cfee1f9f {

  // Abstract page observations and Office data; DOM and React traversal are not modeled.
  datatype WordSharedRequest = WordSharedRequest(maxResults: int)
  datatype WordSharedDocument = WordSharedDocument(name: string, sharedBy: string, sharedAt: string, location: string, url: string)
  datatype WordSharedResult = Returned(resultMax: int, documents: seq<WordSharedDocument>, totalReturned: int) | BadLimit | FailedLoad | FailedExtract
  datatype SharedRow = SharedRow(documentId: string, recipientAccount: string, cellCount: int, nameText: string, ownerNameText: string, ownerCellText: string, dateText: string, descriptionText: string, fileSource: string, webUrl: string, metadataUrl: string, spoUrl: string)
  datatype StoredDocument = StoredDocument(storedId: string, storedOwner: string)
  datatype Site = OtherSite | WordCloud
  datatype RenderStatus = Loading | Empty | Populated
  datatype BrowserState = BrowserState(accountId: string, pageId: string, site: Site, activeFilter: string, sortMode: string, officeRecords: seq<StoredDocument>, renderStatus: RenderStatus, visibleRows: seq<SharedRow>)
  datatype Interaction = NavigateLaunch | SelectShared | ReadDom

  ghost function DefaultRequest(): WordSharedRequest { WordSharedRequest(20) }
  ghost predicate Requires(request: WordSharedRequest) { request.maxResults > 0 }
  ghost function Pick(primary: string, fallback: string): string {
    if primary != "" then primary else fallback
  }
  ghost function RowUrl(row: SharedRow): string {
    Pick(row.webUrl, Pick(row.metadataUrl, row.spoUrl))
  }
  // Text fields are observed display text; extraction and cleaning are outside this model.
  ghost function Project(row: SharedRow): WordSharedDocument {
    WordSharedDocument(row.nameText, Pick(row.ownerNameText, row.ownerCellText),
                       row.dateText, Pick(row.descriptionText, row.fileSource), RowUrl(row))
  }
  ghost function Limit(maxResults: int, count: int): int {
    if maxResults <= 0 then 0 else if maxResults < count then maxResults else count
  }
  ghost predicate Ready(state: BrowserState) {
    (state.renderStatus == Empty && |state.visibleRows| == 0) ||
    (state.renderStatus == Populated && |state.visibleRows| > 0 &&
     (forall i | 0 <= i < |state.visibleRows| ::
        state.visibleRows[i].recipientAccount == state.accountId &&
        state.visibleRows[i].cellCount == 3 &&
        state.visibleRows[i].nameText != ""))
  }
  // Each trace is a prefix of navigation, one filter selection, then DOM reads.
  ghost predicate AllowedTrace(events: seq<Interaction>) {
    forall i | 0 <= i < |events| ::
      (i == 0 && events[i] == NavigateLaunch) ||
      (i == 1 && events[i] == SelectShared) ||
      (2 <= i && events[i] == ReadDom)
  }
  // Navigation and filter selection may change page presentation, not account data or sort.
  ghost predicate Frame(before: BrowserState, after: BrowserState) {
    before.accountId == after.accountId &&
    before.pageId == after.pageId &&
    before.officeRecords == after.officeRecords &&
    before.sortMode == after.sortMode
  }
  ghost predicate Success(request: WordSharedRequest, after: BrowserState,
                          outcome: WordSharedResult, events: seq<Interaction>) {
    outcome.Returned? && |events| >= 2 &&
    after.site == WordCloud && after.activeFilter == "Shared with me" &&
    Ready(after) && outcome.resultMax == request.maxResults &&
    outcome.totalReturned == |outcome.documents| &&
    |outcome.documents| == Limit(request.maxResults, |after.visibleRows|) &&
    (forall i | 0 <= i < |outcome.documents| ::
       outcome.documents[i] == Project(after.visibleRows[i]))
  }
  // Failed invocations still obey the account-data frame and interaction limits.
  ghost predicate Contract(request: WordSharedRequest, before: BrowserState,
                           after: BrowserState, outcome: WordSharedResult,
                           events: seq<Interaction>) {
    Frame(before, after) && AllowedTrace(events) &&
    (if !Requires(request) then
       outcome.BadLimit? && before == after && |events| == 0
     else
       Success(request, after, outcome, events) ||
       outcome.FailedLoad? || outcome.FailedExtract?)
  }
}
