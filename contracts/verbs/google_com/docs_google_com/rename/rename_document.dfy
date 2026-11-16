// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/docs_google_com/rename/rename_document.py

module Contract_rename_document_ab7fe386 {

  // State includes the Top results snapshot observed for this invocation. Effects are semantic actions, not browser clicks.
  // A successful stored-title change is the description's promise; the source checks only the editor input value.
  datatype Request = Request(documentTitle: string, newTitle: string)
  datatype Document = Document(title: string, body: string, sharedWith: set<string>, starred: bool, parentId: string, trashed: bool, editable: bool)
  datatype Tile = Tile(tileId: string, docId: string, visibleName: string)
  datatype State = State(profileId: string, accountId: string, accountControlVisible: bool, docs: map<string, Document>, topResults: seq<Tile>, verifiedTitleValue: string)
  datatype Result = Success(returnedDocumentTitle: string, returnedNewTitle: string, didRename: bool) | AuthenticationRequired | DocumentNotFound | DocumentAmbiguous | RenameNotAllowed | VerificationFailed
  datatype Effect = OpenHome(homeProfileId: string, homeUrl: string) | SearchHome(searchProfileId: string, searchQuery: string) | OpenDocument(openProfileId: string, openedDocId: string) | TitleWriteAttempt(effectDocId: string, attemptedTitle: string) | BodyEdit | ShareChange | StarChange | MoveDocument | CopyDocument | TrashDocument | AiCall | DynamicSelector

  ghost predicate Requires(r: Request, b: State) {
    (forall i | 0 <= i < |b.topResults| :: b.topResults[i].docId in b.docs) &&
    (forall i, j | 0 <= i < |b.topResults| && 0 <= j < |b.topResults| ::
       i != j ==> b.topResults[i].tileId != b.topResults[j].tileId)
  }
  ghost predicate Matches(t: Tile, r: Request) { t.visibleName == r.documentTitle }
  ghost predicate HasMatch(b: State, r: Request) {
    exists i | 0 <= i < |b.topResults| :: Matches(b.topResults[i], r)
  }
  ghost predicate Ambiguous(b: State, r: Request) {
    exists i, j | 0 <= i < |b.topResults| && 0 <= j < |b.topResults| ::
      i != j && Matches(b.topResults[i], r) && Matches(b.topResults[j], r)
  }
  ghost predicate UniqueIndex(b: State, r: Request, i: int) {
    0 <= i < |b.topResults| && Matches(b.topResults[i], r) &&
    (forall j | 0 <= j < |b.topResults| :: Matches(b.topResults[j], r) ==> j == i)
  }
  ghost predicate NoForbiddenEffects(es: seq<Effect>) {
    forall e | e in es :: e.OpenHome? || e.SearchHome? || e.OpenDocument? || e.TitleWriteAttempt?
  }
  ghost predicate NoDocumentChange(b: State, a: State) {
    a.profileId == b.profileId && a.accountId == b.accountId && a.docs == b.docs
  }
  ghost predicate SameNonTitleFields(x: Document, y: Document) {
    x.body == y.body && x.sharedWith == y.sharedWith && x.starred == y.starred &&
    x.parentId == y.parentId && x.trashed == y.trashed && x.editable == y.editable
  }
  ghost predicate FrameSelected(b: State, a: State, selectedId: string) {
    a.profileId == b.profileId && a.accountId == b.accountId &&
    a.docs.Keys == b.docs.Keys && selectedId in b.docs && selectedId in a.docs &&
    SameNonTitleFields(b.docs[selectedId], a.docs[selectedId]) &&
    (forall id | id in b.docs && id in a.docs :: id != selectedId ==> a.docs[id] == b.docs[id])
  }

  ghost predicate Contract(r: Request, b: State, a: State, out: Result, es: seq<Effect>) {
    Requires(r, b) && NoForbiddenEffects(es) &&
    (if !b.accountControlVisible then
       out.AuthenticationRequired? && NoDocumentChange(b, a) &&
       es == [OpenHome(b.profileId, "https://docs.google.com/document/u/0/")]
     else if !HasMatch(b, r) then
       out.DocumentNotFound? && NoDocumentChange(b, a) &&
       es == [OpenHome(b.profileId, "https://docs.google.com/document/u/0/"), SearchHome(b.profileId, r.documentTitle)]
     else if Ambiguous(b, r) then
       out.DocumentAmbiguous? && NoDocumentChange(b, a) &&
       es == [OpenHome(b.profileId, "https://docs.google.com/document/u/0/"), SearchHome(b.profileId, r.documentTitle)]
     else
       exists i | 0 <= i < |b.topResults| ::
         UniqueIndex(b, r, i) &&
         (if r.documentTitle == r.newTitle then
            out == Success(r.documentTitle, r.newTitle, false) && NoDocumentChange(b, a) &&
            es == [OpenHome(b.profileId, "https://docs.google.com/document/u/0/"), SearchHome(b.profileId, r.documentTitle)]
          else if !b.docs[b.topResults[i].docId].editable then
            out.RenameNotAllowed? && NoDocumentChange(b, a) &&
            es == [OpenHome(b.profileId, "https://docs.google.com/document/u/0/"), SearchHome(b.profileId, r.documentTitle), OpenDocument(b.profileId, b.topResults[i].docId)]
          else
            FrameSelected(b, a, b.topResults[i].docId) &&
            es == [OpenHome(b.profileId, "https://docs.google.com/document/u/0/"), SearchHome(b.profileId, r.documentTitle), OpenDocument(b.profileId, b.topResults[i].docId), TitleWriteAttempt(b.topResults[i].docId, r.newTitle)] &&
            (out.VerificationFailed? ||
             (out == Success(r.documentTitle, r.newTitle, true) &&
              a.docs[b.topResults[i].docId].title == r.newTitle &&
              a.verifiedTitleValue == r.newTitle))))
  }
}
