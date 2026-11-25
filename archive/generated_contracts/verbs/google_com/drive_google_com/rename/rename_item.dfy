// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/drive_google_com/rename/rename_item.py

module Contract_rename_item_9e833452 {

  // DriveState models stored items for the browser account; UiAction records abstract completed gestures.
  // Browser timing, rendering, and persistence outside this model remain unmodeled.
  datatype Request = Request(requestedItemName: string, requestedNewName: string)
  datatype Result = Result(returnedItemName: string, returnedNewName: string, renamed: bool)
  datatype Outcome = Success(value: Result) | AuthenticationRequiredError | ItemNotFoundError | ItemNameAmbiguousError
  datatype DriveItem = DriveItem(itemId: string, accountId: string, parentId: string, visibleName: string, starred: bool, sharedWith: set<string>, trashed: bool, content: string)
  datatype DriveState = DriveState(browserAccount: string, accountControlVisible: bool, myDriveRoot: string, items: map<string, DriveItem>)
  datatype UiAction = Navigate(url: string) | OpenRenameMenu(menuTarget: string) | ReplaceRenameField(fieldTarget: string, replacement: string) | ConfirmRename(confirmTarget: string) | VerifyNames(expectedOld: string, expectedNew: string) | AiCall
  ghost function MyDriveUrl(): string { "https://drive.google.com/drive/my-drive" }
  ghost predicate WellFormed(s: DriveState) {
    forall id | id in s.items.Keys :: s.items[id].itemId == id
  }
  ghost predicate TopLevel(s: DriveState, id: string) {
    id in s.items.Keys && s.items[id].accountId == s.browserAccount &&
    s.items[id].parentId == s.myDriveRoot && !s.items[id].trashed
  }
  ghost function MatchedIds(s: DriveState, name: string): set<string> {
    set id | id in s.items.Keys && TopLevel(s, id) && s.items[id].visibleName == name :: id
  }
  ghost predicate Requires(r: Request, before: DriveState) { WellFormed(before) }
  ghost predicate NoAiCalls(actions: seq<UiAction>) {
    forall i | 0 <= i < |actions| :: !actions[i].AiCall?
  }
  ghost predicate NavigationOnly(actions: seq<UiAction>) {
    forall i | 0 <= i < |actions| :: actions[i].Navigate?
  }
  ghost predicate ScopedRenameActions(actions: seq<UiAction>, target: string, r: Request) {
    forall i | 0 <= i < |actions| ::
      actions[i].Navigate? ||
      (actions[i].OpenRenameMenu? && actions[i].menuTarget == target) ||
      (actions[i].ReplaceRenameField? && actions[i].fieldTarget == target && actions[i].replacement == r.requestedNewName) ||
      (actions[i].ConfirmRename? && actions[i].confirmTarget == target) ||
      (actions[i].VerifyNames? && actions[i].expectedOld == r.requestedItemName && actions[i].expectedNew == r.requestedNewName)
  }
  ghost predicate RenameSequence(actions: seq<UiAction>, target: string, r: Request) {
    exists i, j, k, m ::
      0 <= i && i < j && j < k && k < m && m < |actions| &&
      actions[i] == OpenRenameMenu(target) &&
      actions[j] == ReplaceRenameField(target, r.requestedNewName) &&
      actions[k] == ConfirmRename(target) &&
      actions[m] == VerifyNames(r.requestedItemName, r.requestedNewName)
  }
  ghost predicate RenamedFrame(before: DriveState, after: DriveState, target: string, newName: string) {
    target in before.items.Keys && target in after.items.Keys &&
    before.items.Keys == after.items.Keys &&
    before.browserAccount == after.browserAccount &&
    before.myDriveRoot == after.myDriveRoot &&
    before.accountControlVisible == after.accountControlVisible &&
    after.items[target] == DriveItem(target, before.items[target].accountId, before.items[target].parentId, newName, before.items[target].starred, before.items[target].sharedWith, before.items[target].trashed, before.items[target].content) &&
    (forall id | id in before.items.Keys && id != target :: id in after.items.Keys && after.items[id] == before.items[id])
  }
  ghost predicate Contract(r: Request, before: DriveState, after: DriveState, outcome: Outcome, actions: seq<UiAction>) {
    Requires(r, before) && WellFormed(after) && NoAiCalls(actions) &&
    |actions| > 0 && actions[0] == Navigate(MyDriveUrl()) &&
    (if !before.accountControlVisible then
       outcome == AuthenticationRequiredError && after == before && NavigationOnly(actions)
     else if |MatchedIds(before, r.requestedItemName)| == 0 then
       outcome == ItemNotFoundError && after == before && NavigationOnly(actions)
     else if |MatchedIds(before, r.requestedItemName)| > 1 then
       outcome == ItemNameAmbiguousError && after == before && NavigationOnly(actions)
     else
       exists target :: target in MatchedIds(before, r.requestedItemName) &&
                        (if r.requestedItemName == r.requestedNewName then
                           outcome == Success(Result(r.requestedItemName, r.requestedNewName, false)) &&
                           after == before && NavigationOnly(actions)
                         else
                           outcome == Success(Result(r.requestedItemName, r.requestedNewName, true)) &&
                           RenamedFrame(before, after, target, r.requestedNewName) &&
                           ScopedRenameActions(actions, target, r) && RenameSequence(actions, target, r) &&
                           |MatchedIds(after, r.requestedNewName)| >= 1 &&
                           |MatchedIds(after, r.requestedItemName)| == 0))
  }
}
