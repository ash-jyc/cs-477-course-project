// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/docs_google_com/star/star_document.py

module Contract_star_document_3e8c8031 {

  // Documents and effects are abstract observations of this invocation, not browser internals.
  datatype DocRef = DocRef(accountId: string, documentId: string)
  datatype Document = Document(docTitle: string, docBody: string, sharedWith: set<string>, folder: string, trashed: bool, isStarred: bool)
  datatype Request = Request(documentTitle: string, desiredStarred: bool)
  datatype Result = Succeeded(finalTitle: string, finalStarred: bool, changed: bool) | AuthenticationRequired | DocumentNotFound | DocumentTitleAmbiguous | ToggleFailed
  datatype ForbiddenAction = EditDocument(doc: DocRef) | ShareDocument(doc: DocRef) | MoveDocument(doc: DocRef) | CopyDocument(doc: DocRef) | TrashDocument(doc: DocRef)
  datatype State = State(activeAccount: string, accountControlVisible: bool, documents: map<DocRef, Document>, searchResults: seq<DocRef>)
  datatype Effects = Effects(visitedHome: bool, searchedTitles: seq<string>, openedDocs: seq<DocRef>, starClicks: seq<DocRef>, forbiddenActions: set<ForbiddenAction>)

  // searchResults is the ordered response to this invocation's title search.
  ghost predicate Requires(r: Request, b: State) {
    !b.accountControlVisible ||
    (forall i | 0 <= i < |b.searchResults| ::
       b.searchResults[i] in b.documents && b.searchResults[i].accountId == b.activeAccount)
  }
  ghost predicate MatchAt(r: Request, b: State, i: int) {
    0 <= i < |b.searchResults| && b.searchResults[i] in b.documents &&
    b.documents[b.searchResults[i]].docTitle == r.documentTitle
  }
  ghost predicate UniqueMatchAt(r: Request, b: State, i: int) {
    MatchAt(r, b, i) &&
    (forall j | 0 <= j < |b.searchResults| && j != i :: !MatchAt(r, b, j))
  }
  ghost predicate NoMatch(r: Request, b: State) {
    forall i | 0 <= i < |b.searchResults| :: !MatchAt(r, b, i)
  }
  ghost predicate MultipleMatches(r: Request, b: State) {
    exists i, j | 0 <= i < |b.searchResults| && 0 <= j < |b.searchResults| ::
      i != j && MatchAt(r, b, i) && MatchAt(r, b, j)
  }

  // Even an error cannot authorize edits or changes to another document.
  ghost predicate Preservation(r: Request, b: State, a: State, e: Effects) {
    a.activeAccount == b.activeAccount && a.documents.Keys == b.documents.Keys &&
    e.forbiddenActions == {} &&
    (forall k | k in b.documents ::
       b.documents[k].docTitle == a.documents[k].docTitle &&
       b.documents[k].docBody == a.documents[k].docBody &&
       b.documents[k].sharedWith == a.documents[k].sharedWith &&
       b.documents[k].folder == a.documents[k].folder &&
       b.documents[k].trashed == a.documents[k].trashed &&
       (b.documents[k].isStarred != a.documents[k].isStarred ==>
          k in e.starClicks &&
          (exists i | 0 <= i < |b.searchResults| ::
             UniqueMatchAt(r, b, i) && b.searchResults[i] == k)))
  }
  ghost predicate EffectsBounded(r: Request, b: State, e: Effects) {
    |e.openedDocs| <= 1 && |e.starClicks| <= 1 &&
    (forall k | k in e.openedDocs ::
       exists i | 0 <= i < |b.searchResults| :: UniqueMatchAt(r, b, i) && b.searchResults[i] == k) &&
    (forall k | k in e.starClicks ::
       exists i | 0 <= i < |b.searchResults| :: UniqueMatchAt(r, b, i) && b.searchResults[i] == k)
  }

  // Named terminal outcomes are modeled; incidental Playwright errors are unresolved.
  ghost predicate Contract(r: Request, b: State, a: State, o: Result, e: Effects) {
    Requires(r, b) && e.visitedHome &&
    Preservation(r, b, a, e) && EffectsBounded(r, b, e) &&
    (if !b.accountControlVisible then
       o.AuthenticationRequired? && e.searchedTitles == [] &&
       e.openedDocs == [] && e.starClicks == [] && a.documents == b.documents
     else if NoMatch(r, b) then
       o.DocumentNotFound? && e.searchedTitles == [r.documentTitle] &&
       e.openedDocs == [] && e.starClicks == [] && a.documents == b.documents
     else if MultipleMatches(r, b) then
       o.DocumentTitleAmbiguous? && e.searchedTitles == [r.documentTitle] &&
       e.openedDocs == [] && e.starClicks == [] && a.documents == b.documents
     else
       e.searchedTitles == [r.documentTitle] &&
       (exists i | 0 <= i < |b.searchResults| ::
          UniqueMatchAt(r, b, i) &&
          e.openedDocs == [b.searchResults[i]] &&
          e.starClicks == (if b.documents[b.searchResults[i]].isStarred != r.desiredStarred
                           then [b.searchResults[i]] else []) &&
          (if o.Succeeded? then
             o.finalTitle == r.documentTitle &&
             o.finalStarred == r.desiredStarred &&
             o.changed == (|e.starClicks| == 1) &&
             a.documents[b.searchResults[i]].isStarred == r.desiredStarred
           else
             o.ToggleFailed? &&
             a.documents[b.searchResults[i]].isStarred != r.desiredStarred)))
  }
}
