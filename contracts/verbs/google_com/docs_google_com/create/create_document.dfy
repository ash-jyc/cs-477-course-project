// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/docs_google_com/create/create_document.py

module Contract_create_document_c4068dab {

  // docs models document identity and the observed title, not an independent server read.
  // Effects describe domain actions; they do not simulate Playwright operations.
  datatype Account = SignedOut | SignedIn(accountId: string)
  datatype Document = Document(owner: string, title: string, body: string)
  datatype Request = Request(documentTitle: string)
  datatype Result = Success(returnedTitle: string, documentUrl: string, created: bool) | AuthenticationRequired | OtherFailure
  datatype State = State(account: Account, accountControlVisible: bool, docs: map<string, Document>)
  datatype Effects = Effects(explicitNavigations: seq<string>, createdIds: set<string>, bodyTypedIds: set<string>, sharedIds: set<string>, starredIds: set<string>, movedIds: set<string>, trashedIds: set<string>)

  ghost predicate Requires(req: Request, before: State) {
    !before.accountControlVisible ||
    (before.account.SignedIn? && before.account.accountId != "")
  }

  ghost predicate EditorUrlFor(url: string, docId: string) {
    docId != "" && url == "https://docs.google.com/document/d/" + docId + "/edit"
  }

  ghost predicate NoForbiddenEffects(fx: Effects) {
    fx.bodyTypedIds == {} && fx.sharedIds == {} &&
    fx.starredIds == {} && fx.movedIds == {} && fx.trashedIds == {}
  }

  ghost predicate Frame(before: State, after: State, fx: Effects) {
    after.account == before.account &&
    |fx.createdIds| <= 1 && fx.createdIds * before.docs.Keys == {} &&
    after.docs.Keys == before.docs.Keys + fx.createdIds &&
    (forall docId: string | docId in before.docs ::
       docId in after.docs && after.docs[docId] == before.docs[docId]) &&
    (forall docId: string | docId in fx.createdIds ::
       docId != "" && docId in after.docs && before.account.SignedIn? &&
       after.docs[docId].owner == before.account.accountId &&
       after.docs[docId].body == "")
  }

  ghost predicate Contract(req: Request, before: State, after: State, result: Result, fx: Effects) {
    Requires(req, before) && Frame(before, after, fx) && NoForbiddenEffects(fx) &&
    (if !before.accountControlVisible then
       result.AuthenticationRequired? && fx.createdIds == {} &&
       after.docs == before.docs &&
       fx.explicitNavigations == ["https://docs.google.com/document/u/0/"]
     else if result.Success? then
       fx.explicitNavigations == ["https://docs.google.com/document/u/0/",
                                  "https://docs.google.com/document/create"] &&
       result.returnedTitle == req.documentTitle && result.created &&
       (exists docId: string | docId in fx.createdIds ::
          docId in after.docs &&
          after.docs[docId].title == req.documentTitle &&
          EditorUrlFor(result.documentUrl, docId))
     else
       result.OtherFailure?)
  }
}
