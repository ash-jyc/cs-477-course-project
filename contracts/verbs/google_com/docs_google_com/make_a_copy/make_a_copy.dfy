// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/docs_google_com/make_a_copy/make_a_copy.py

module Contract_make_a_copy_5d8245f8 {

  // Abstract Docs state and effects; UI selectors, timing, and tab automation are outside this model.
  datatype MakeCopyRequest = MakeCopyRequest(documentTitle: string, copyTitle: string)
  datatype MakeCopyResult = MakeCopyResult(documentTitle: string, copyTitle: string, copied: bool, copyUrl: string)
  datatype Outcome = Success(value: MakeCopyResult) | AuthenticationRequired | DocumentNotFound | DocumentTitleAmbiguous
  datatype Doc = Doc(title: string, body: string, ownerAccount: string, sharing: string, starred: bool, folder: string, trashed: bool, copiedFrom: string)
  datatype SearchHit = SearchHit(docId: string, visibleName: string)
  datatype State = State(browserId: string, accountId: string, accountVisible: bool, callerTabId: string, docs: map<string, Doc>, topResults: seq<SearchHit>, tabUrls: map<string, string>)
  datatype Effects = Effects(createdDocs: set<string>, openedTabs: set<string>, bodyEdited: set<string>, sharingChanged: set<string>, starsChanged: set<string>, foldersChanged: set<string>, trashedDocs: set<string>, browserLaunched: bool, browserClosed: bool)

  ghost function EditUrl(id: string): string {
    "https://docs.google.com/document/d/" + id + "/edit"
  }

  ghost function ExactMatchIndexes(hits: seq<SearchHit>, title: string): set<int> {
    set i: int | 0 <= i < |hits| && hits[i].visibleName == title :: i
  }

  ghost predicate Requires(req: MakeCopyRequest, before: State) {
    before.callerTabId in before.tabUrls &&
    (forall i | 0 <= i < |before.topResults| :: before.topResults[i].docId in before.docs)
  }

  ghost predicate IdentityAndSafety(before: State, after: State, e: Effects) {
    after.browserId == before.browserId &&
    after.accountId == before.accountId &&
    after.callerTabId == before.callerTabId &&
    !e.browserLaunched && !e.browserClosed &&
    e.bodyEdited == {} && e.sharingChanged == {} &&
    e.starsChanged == {} && e.foldersChanged == {} && e.trashedDocs == {}
  }

  ghost predicate ErrorFrame(before: State, after: State, e: Effects) {
    after.docs == before.docs && e.createdDocs == {} && e.openedTabs == {} &&
    after.tabUrls.Keys == before.tabUrls.Keys &&
    (forall tab | tab in before.tabUrls.Keys && tab != before.callerTabId ::
       after.tabUrls[tab] == before.tabUrls[tab])
  }

  ghost predicate CopyMade(req: MakeCopyRequest, before: State, after: State,
                           result: MakeCopyResult, e: Effects) {
    exists i: int, copyId: string, newTab: string ::
      0 <= i < |before.topResults| &&
      i in ExactMatchIndexes(before.topResults, req.documentTitle) &&
      before.topResults[i].docId in before.docs &&
      copyId != "" && copyId !in before.docs &&
      newTab !in before.tabUrls &&
      result.documentTitle == req.documentTitle &&
      result.copyTitle == req.copyTitle && result.copied &&
      result.copyUrl == EditUrl(copyId) &&
      e.createdDocs == {copyId} && e.openedTabs == {newTab} &&
      after.docs.Keys == before.docs.Keys + {copyId} &&
      (forall id | id in before.docs.Keys :: after.docs[id] == before.docs[id]) &&
      after.docs[copyId].title == req.copyTitle &&
      after.docs[copyId].body == before.docs[before.topResults[i].docId].body &&
      after.docs[copyId].ownerAccount == before.accountId &&
      after.docs[copyId].copiedFrom == before.topResults[i].docId &&
      !after.docs[copyId].trashed &&
      after.tabUrls.Keys == before.tabUrls.Keys + {newTab} &&
      after.tabUrls[newTab] == result.copyUrl &&
      (forall tab | tab in before.tabUrls.Keys && tab != before.callerTabId ::
         after.tabUrls[tab] == before.tabUrls[tab])
  }

  ghost predicate Contract(req: MakeCopyRequest, before: State, after: State,
                           outcome: Outcome, e: Effects) {
    Requires(req, before) && IdentityAndSafety(before, after, e) &&
    (if !before.accountVisible then
       outcome.AuthenticationRequired? && ErrorFrame(before, after, e)
     else if |ExactMatchIndexes(before.topResults, req.documentTitle)| == 0 then
       outcome.DocumentNotFound? && ErrorFrame(before, after, e)
     else if |ExactMatchIndexes(before.topResults, req.documentTitle)| > 1 then
       outcome.DocumentTitleAmbiguous? && ErrorFrame(before, after, e)
     else
       outcome.Success? && CopyMade(req, before, after, outcome.value, e))
  }
}
