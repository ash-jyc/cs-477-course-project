// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/docs_google_com/share/share_document.py

module Contract_share_document_ce9c376a {

  // Account-scoped search and document data are abstract; UI effects do not implement a browser.
  datatype ShareRequest = ShareRequest(documentTitle: string, email: string, role: string, notify: bool)
  datatype ShareResult = ShareResult(documentTitle: string, email: string, role: string, shared: bool)
  datatype ShareOutcome = Completed(payload: ShareResult) | RoleRejected | AuthenticationRejected | DocumentMissing | AmbiguousTitle | RecipientRejected
  datatype Document = Document(docTitle: string, ownerAccount: string, generalAccess: string, bodyText: string, members: map<string, string>)
  datatype SearchHit = SearchHit(accountId: string, documentId: string, visibleName: string)
  datatype ShareState = ShareState(accountId: string, accountControlVisible: bool, topResults: seq<SearchHit>, documents: map<string, Document>)
  datatype SelectedDocument = NoDocument | SelectedDocument(documentId: string)
  datatype ConfirmKind = NoConfirmation | SendConfirmation | ShareConfirmation | SaveConfirmation
  datatype ShareEffect = ShareEffect(openedHome: bool, searchedTitle: string, selected: SelectedDocument, dialogOpened: bool, confirmation: ConfirmKind, notificationRequested: bool, roleVerified: bool)

  ghost predicate ValidRole(role: string) { role == "Viewer" || role == "Commenter" || role == "Editor" }
  ghost predicate Requires(r: ShareRequest, s: ShareState) {
    forall i | 0 <= i < |s.topResults| ::
      s.topResults[i].accountId == s.accountId &&
      s.topResults[i].documentId in s.documents &&
      s.documents[s.topResults[i].documentId].docTitle == s.topResults[i].visibleName
  }
  ghost predicate Matches(s: ShareState, r: ShareRequest, i: int) {
    0 <= i < |s.topResults| && s.topResults[i].accountId == s.accountId &&
    s.topResults[i].visibleName == r.documentTitle
  }
  ghost function MatchIndices(s: ShareState, r: ShareRequest): set<int> {
    set i | 0 <= i < |s.topResults| && Matches(s, r, i) :: i
  }
  ghost predicate PreservesPeers(b: Document, a: Document, email: string) {
    forall person | person in b.members.Keys + a.members.Keys && person != email ::
      (person in b.members <==> person in a.members) &&
      (person in b.members && person in a.members ==> b.members[person] == a.members[person])
  }
  ghost predicate Frame(r: ShareRequest, b: ShareState, a: ShareState, e: ShareEffect) {
    a.accountId == b.accountId && a.documents.Keys == b.documents.Keys &&
    (forall id | id in b.documents && id in a.documents ::
       a.documents[id].docTitle == b.documents[id].docTitle &&
       a.documents[id].ownerAccount == b.documents[id].ownerAccount &&
       a.documents[id].generalAccess == b.documents[id].generalAccess &&
       a.documents[id].bodyText == b.documents[id].bodyText &&
       (if e.selected == SelectedDocument(id) then
          PreservesPeers(b.documents[id], a.documents[id], r.email)
        else a.documents[id].members == b.documents[id].members))
  }
  ghost predicate EarlyError(b: ShareState, a: ShareState, e: ShareEffect) {
    a.documents == b.documents && e.selected == NoDocument &&
    !e.dialogOpened && e.confirmation == NoConfirmation &&
    !e.notificationRequested && !e.roleVerified
  }
  ghost predicate Returned(r: ShareRequest, o: ShareOutcome, changed: bool) {
    o.Completed? && o.payload.documentTitle == r.documentTitle &&
    o.payload.email == r.email && o.payload.role == r.role &&
    o.payload.shared == changed
  }
  ghost predicate VerifiedRecipient(r: ShareRequest, a: ShareState, id: string, e: ShareEffect) {
    id in a.documents && r.email in a.documents[id].members &&
    a.documents[id].members[r.email] == r.role && e.roleVerified
  }
  ghost predicate SuccessPath(r: ShareRequest, b: ShareState, a: ShareState, id: string, o: ShareOutcome, e: ShareEffect) {
    id in b.documents && id in a.documents && VerifiedRecipient(r, a, id, e) &&
    (if r.email in b.documents[id].members then
       if b.documents[id].members[r.email] == r.role then
         Returned(r, o, false) && a.documents == b.documents &&
         e.confirmation == NoConfirmation && !e.notificationRequested
       else
         Returned(r, o, true) && e.confirmation == SaveConfirmation &&
         !e.notificationRequested
     else
       Returned(r, o, true) &&
       e.confirmation == (if r.notify then SendConfirmation else ShareConfirmation) &&
       e.notificationRequested == r.notify)
  }
  ghost predicate SelectedPath(r: ShareRequest, b: ShareState, a: ShareState, o: ShareOutcome, e: ShareEffect) {
    exists i | Matches(b, r, i) && b.topResults[i].documentId in a.documents ::
      e.selected == SelectedDocument(b.topResults[i].documentId) &&
      e.openedHome && e.searchedTitle == r.documentTitle && e.dialogOpened &&
      (if o.RecipientRejected? then !e.roleVerified
       else SuccessPath(r, b, a, b.topResults[i].documentId, o, e))
  }
  ghost predicate Contract(r: ShareRequest, before: ShareState, after: ShareState, outcome: ShareOutcome, effect: ShareEffect) {
    Requires(r, before) && Frame(r, before, after, effect) &&
    (if !ValidRole(r.role) then
       outcome.RoleRejected? && EarlyError(before, after, effect)
     else if !before.accountControlVisible then
       outcome.AuthenticationRejected? && effect.openedHome && EarlyError(before, after, effect)
     else if |MatchIndices(before, r)| == 0 then
       outcome.DocumentMissing? && effect.openedHome &&
       effect.searchedTitle == r.documentTitle && EarlyError(before, after, effect)
     else if |MatchIndices(before, r)| > 1 then
       outcome.AmbiguousTitle? && effect.openedHome &&
       effect.searchedTitle == r.documentTitle && EarlyError(before, after, effect)
     else SelectedPath(r, before, after, outcome, effect))
  }
}
