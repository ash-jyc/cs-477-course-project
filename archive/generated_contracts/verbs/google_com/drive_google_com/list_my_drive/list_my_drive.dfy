// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/drive_google_com/list_my_drive/list_my_drive.py

module Contract_list_my_drive_35bd9f04 {

  // Semantic state represents the profile's complete top-level order and durable item data.
  // Browser observations are effects; coverage is the promised outcome, not proof that the current two-stable-round loop exhausts lazy loading.
  datatype Request = DriveListRequest(maxResults: int)
  datatype DriveItem = DriveItem(name: string, itemType: string)
  datatype Result = Listed(items: seq<DriveItem>, totalReturned: int, truncated: bool) | AuthenticationRequiredError
  datatype StoredItem = StoredItem(ownerAccount: string, visibleName: string, accessibleLabel: string, otherDurableData: string)
  datatype State = DriveState(profileAccount: string, topLevel: map<string, seq<string>>, items: map<string, StoredItem>)
  datatype Effect = DriveEffect(navigationTarget: string, usedProfileAccount: string, accountControlVisible: bool, redirectedToSignIn: bool, initialRows: seq<string>, rowsSeen: seq<string>, scrollCount: int, openedItems: set<string>, modifiedItems: set<string>)

  ghost function TopRows(s: State): seq<string> {
    if s.profileAccount in s.topLevel then s.topLevel[s.profileAccount] else []
  }

  ghost function Limit(r: Request): int { if r.maxResults < 1 then 1 else r.maxResults }

  ghost predicate Requires(r: Request, s: State) {
    s.profileAccount in s.topLevel &&
    (forall i | 0 <= i < |TopRows(s)| ::
       TopRows(s)[i] in s.items && s.items[TopRows(s)[i]].ownerAccount == s.profileAccount)
  }

  ghost function ItemType(accessibleLabel: string): string {
    if |accessibleLabel| >= 7 && accessibleLabel[|accessibleLabel| - 7..] == " Folder" then "folder" else "file"
  }

  ghost function ReturnCount(r: Request, s: State): int
    requires Requires(r, s)
  {
    if |TopRows(s)| < Limit(r) then |TopRows(s)| else Limit(r)
  }

  ghost predicate ReadCoverage(r: Request, s: State, e: Effect) {
    0 <= e.scrollCount &&
    |e.initialRows| <= |e.rowsSeen| && |e.rowsSeen| <= |TopRows(s)| &&
    (forall i | 0 <= i < |e.initialRows| :: e.initialRows[i] == TopRows(s)[i]) &&
    (forall i | 0 <= i < |e.rowsSeen| :: e.rowsSeen[i] == TopRows(s)[i]) &&
    (|e.rowsSeen| > Limit(r) || |e.rowsSeen| == |TopRows(s)|) &&
    (|e.initialRows| <= Limit(r) && |e.initialRows| < |TopRows(s)| ==> e.scrollCount > 0)
  }

  ghost predicate ReadOnlyFrame(before: State, after: State, e: Effect) {
    after.profileAccount == before.profileAccount &&
    after.topLevel == before.topLevel && after.items == before.items &&
    e.openedItems == {} && e.modifiedItems == {}
  }

  ghost predicate Authenticated(e: Effect) {
    e.accountControlVisible && !e.redirectedToSignIn
  }

  ghost predicate SuccessfulListing(r: Request, before: State, out: Result, e: Effect)
    requires Requires(r, before)
  {
    out.Listed? && ReadCoverage(r, before, e) &&
    |out.items| == ReturnCount(r, before) && out.totalReturned == |out.items| &&
    out.truncated == (|TopRows(before)| > Limit(r)) &&
    (forall i | 0 <= i < |out.items| ::
       i < |TopRows(before)| && TopRows(before)[i] in before.items &&
       out.items[i].name == before.items[TopRows(before)[i]].visibleName &&
       out.items[i].itemType == ItemType(before.items[TopRows(before)[i]].accessibleLabel))
  }

  ghost predicate Contract(r: Request, before: State, after: State, out: Result, e: Effect) {
    Requires(r, before) && ReadOnlyFrame(before, after, e) &&
    e.navigationTarget == "https://drive.google.com/drive/my-drive" &&
    e.usedProfileAccount == before.profileAccount &&
    (if Authenticated(e) then SuccessfulListing(r, before, out, e)
     else out.AuthenticationRequiredError?)
  }
}
