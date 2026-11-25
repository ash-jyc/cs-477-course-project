// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/maps_google_com/delete_lists_by_name/google_maps_delete_lists_by_name.py

module Contract_google_maps_delete_lists_by_name_8b31d392 {

  // Abstract saved-list state. Error constructors represent raised exceptions; UI timing is outside this model.
  datatype AccountId = AccountId(accountKey: nat)
  datatype PageId = PageId(pageKey: nat)
  datatype ListId = ListId(listKey: nat)
  datatype ListRecord = ListRecord(owner: AccountId, title: string, deleteAvailable: bool)
  datatype Request = Request(listName: string)
  datatype State = State(page: PageId, activeAccount: AccountId, accountControlVisible: bool, lists: map<ListId, ListRecord>)
  datatype DeleteEvent = DeleteEvent(target: ListId, observedHeading: string, confirmationName: string)
  datatype Effects = Effects(deletions: seq<DeleteEvent>, browserClosed: bool)
  datatype BlockReason = NoControl | WrongPrompt(observedName: string)
  datatype Result = Deleted(returnedName: string, deletedCount: nat) | AuthenticationRequired | ListNotDeletable(blocked: ListId, why: BlockReason) | OtherFailure

  // No input restriction is stated; authentication is checked during the action.
  ghost predicate Requires(req: Request, before: State) { true }

  ghost predicate ExactMatch(st: State, req: Request, id: ListId) {
    id in st.lists && st.lists[id].owner == st.activeAccount && st.lists[id].title == req.listName
  }

  ghost predicate WasDeleted(eff: Effects, id: ListId) {
    exists i | 0 <= i < |eff.deletions| :: eff.deletions[i].target == id
  }

  ghost predicate ValidDeletions(req: Request, before: State, eff: Effects) {
    (forall i | 0 <= i < |eff.deletions| ::
       ExactMatch(before, req, eff.deletions[i].target) &&
       before.lists[eff.deletions[i].target].deleteAvailable &&
       eff.deletions[i].observedHeading == req.listName &&
       eff.deletions[i].confirmationName == req.listName) &&
    (forall i, j | 0 <= i < |eff.deletions| && 0 <= j < |eff.deletions| && i < j ::
       eff.deletions[i].target != eff.deletions[j].target)
  }

  ghost predicate Frame(before: State, after: State, eff: Effects) {
    after.page == before.page && after.activeAccount == before.activeAccount &&
    !eff.browserClosed &&
    (forall id: ListId ::
       (id in after.lists <==> (id in before.lists && !WasDeleted(eff, id))) &&
       (id in after.lists && id in before.lists ==> after.lists[id] == before.lists[id]))
  }

  ghost predicate AllExactMatchesRemoved(req: Request, after: State) {
    forall id | id in after.lists :: !ExactMatch(after, req, id)
  }

  ghost predicate BlockEvidence(req: Request, before: State, after: State, res: Result) {
    res.ListNotDeletable? && ExactMatch(before, req, res.blocked) &&
    res.blocked in after.lists &&
    ((res.why.NoControl? && !before.lists[res.blocked].deleteAvailable) ||
     (res.why.WrongPrompt? && res.why.observedName != req.listName))
  }

  ghost predicate Contract(req: Request, before: State, after: State, res: Result, eff: Effects) {
    Requires(req, before) && ValidDeletions(req, before, eff) && Frame(before, after, eff) &&
    (if res.Deleted? then
       before.accountControlVisible && res.returnedName == req.listName &&
       res.deletedCount == |eff.deletions| && AllExactMatchesRemoved(req, after)
     else if res.AuthenticationRequired? then
       !before.accountControlVisible && |eff.deletions| == 0
     else if res.ListNotDeletable? then
       before.accountControlVisible && BlockEvidence(req, before, after, res)
     else true)
  }
}
