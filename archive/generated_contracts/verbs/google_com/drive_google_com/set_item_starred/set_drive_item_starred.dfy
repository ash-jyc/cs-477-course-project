// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/drive_google_com/set_item_starred/set_drive_item_starred.py

module Contract_set_drive_item_starred_663392dd {

  // Semantic events abstract the browser controls; timing, retries, and rendering are outside this model.
  datatype Request = Request(itemName: string, desiredStar: bool)
  datatype Result = Success(outName: string, finalStar: bool, changed: bool) | AuthenticationRequired | ItemNotFound | ItemNameAmbiguous
  datatype DriveItem = DriveItem(ownerAccount: string, visibleName: string, topLevel: bool, parentId: string, starred: bool, trashed: bool, sharedWith: set<string>, content: string)
  datatype State = State(profileId: string, activeAccount: string, accountControlVisible: bool, items: map<string, DriveItem>)
  datatype Event = NavigateMyDrive(myProfile: string) | ReadAccountControl(controlVisible: bool) | ReadOrganize(readItem: string, observedStar: bool) | ToggleStar(toggleItem: string, toggleTo: bool) | NavigateStarred(starProfile: string) | VerifyStarred(verifyItem: string, observedPresent: bool) | OpenItem(openItem: string) | RenameItem(renameItem: string) | MoveItem(moveItem: string) | ShareItem(shareItem: string) | TrashItem(trashItem: string) | OtherMutation

  ghost predicate Requires(req: Request, before: State) { |before.profileId| > 0 }
  ghost predicate Match(before: State, req: Request, id: string) {
    id in before.items && before.items[id].ownerAccount == before.activeAccount &&
    before.items[id].topLevel && !before.items[id].trashed &&
    before.items[id].visibleName == req.itemName
  }
  ghost function Matches(before: State, req: Request): set<string> {
    set id: string | id in before.items && Match(before, req, id) :: id
  }
  ghost predicate StarredContains(s: State, id: string) {
    id in s.items && s.items[id].ownerAccount == s.activeAccount &&
    s.items[id].starred && !s.items[id].trashed
  }
  ghost predicate SameNonStar(x: DriveItem, y: DriveItem) {
    x.ownerAccount == y.ownerAccount && x.visibleName == y.visibleName &&
    x.topLevel == y.topLevel && x.parentId == y.parentId &&
    x.trashed == y.trashed && x.sharedWith == y.sharedWith && x.content == y.content
  }
  ghost predicate ResourceFrame(before: State, after: State) {
    before.profileId == after.profileId && before.activeAccount == after.activeAccount &&
    (forall id | id in before.items :: id in after.items && SameNonStar(before.items[id], after.items[id])) &&
    (forall id | id in after.items :: id in before.items)
  }
  ghost predicate SafeTrace(trace: seq<Event>, profile: string) {
    forall i | 0 <= i < |trace| ::
      (trace[i].NavigateMyDrive? || trace[i].ReadAccountControl? ||
       trace[i].ReadOrganize? || trace[i].ToggleStar? ||
       trace[i].NavigateStarred? || trace[i].VerifyStarred?) &&
      (trace[i].NavigateMyDrive? ==> trace[i].myProfile == profile) &&
      (trace[i].NavigateStarred? ==> trace[i].starProfile == profile)
  }
  ghost predicate AbortTrace(trace: seq<Event>) {
    forall i | 0 <= i < |trace| ::
      !trace[i].ReadOrganize? && !trace[i].ToggleStar? &&
      !trace[i].NavigateStarred? && !trace[i].VerifyStarred?
  }
  ghost predicate TogglePolicy(trace: seq<Event>, target: string, desired: bool, changed: bool) {
    (forall i | 0 <= i < |trace| ::
       trace[i].ToggleStar? ==> changed && trace[i] == ToggleStar(target, desired)) &&
    (forall i, j | 0 <= i < |trace| && 0 <= j < |trace| &&
                   trace[i].ToggleStar? && trace[j].ToggleStar? :: i == j)
  }
  ghost predicate SuccessTrace(trace: seq<Event>, profile: string, target: string, current: bool, desired: bool, changed: bool) {
    exists r, n, v | 0 <= r < n < v < |trace| ::
      trace[r] == ReadOrganize(target, current) &&
      trace[n] == NavigateStarred(profile) &&
      trace[v] == VerifyStarred(target, desired) &&
      (changed ==> (exists t | r < t < n :: trace[t] == ToggleStar(target, desired)))
  }

  // The item map is the complete, settled top-level listing for this account.
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, trace: seq<Event>) {
    Requires(req, before) && ResourceFrame(before, after) &&
    SafeTrace(trace, before.profileId) && |trace| >= 2 &&
    trace[0] == NavigateMyDrive(before.profileId) &&
    trace[1] == ReadAccountControl(before.accountControlVisible) &&
    (if !before.accountControlVisible then
       result.AuthenticationRequired? && after.items == before.items && AbortTrace(trace)
     else if |Matches(before, req)| == 0 then
       result.ItemNotFound? && after.items == before.items && AbortTrace(trace)
     else if |Matches(before, req)| > 1 then
       result.ItemNameAmbiguous? && after.items == before.items && AbortTrace(trace)
     else
       exists target | target in Matches(before, req) &&
                       target in before.items && target in after.items ::
         result.Success? && result.outName == req.itemName &&
         result.finalStar == req.desiredStar &&
         result.changed == (before.items[target].starred != req.desiredStar) &&
         after.items[target].starred == req.desiredStar &&
         (forall id | id in before.items && id in after.items && id != target ::
            after.items[id] == before.items[id]) &&
         TogglePolicy(trace, target, req.desiredStar, result.changed) &&
         SuccessTrace(trace, before.profileId, target, before.items[target].starred, req.desiredStar, result.changed) &&
         (StarredContains(after, target) == req.desiredStar))
  }
}
