// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/drive_google_com/list_starred/list_starred_items.py

module Contract_list_starred_items_b1291c49 {

  // The catalog models account data; loadedIds models rows observed through the UI.
  // Browser attachment and row loading are caller/UI boundaries, not implemented here.
  datatype Request = Request(pageId: string, maxResults: int)
  datatype StarredItem = StarredItem(name: string, itemType: string)
  datatype Result = Success(items: seq<StarredItem>, totalReturned: int, truncated: bool) | AuthenticationRequiredError | OtherError(message: string)
  datatype DriveItem = DriveItem(itemId: string, itemName: string, typeToken: string, starred: bool)
  datatype AccountData = AccountData(items: map<string, DriveItem>, orderedStarredIds: seq<string>)
  datatype PageSession = PageSession(accountId: string, url: string, activeView: string)
  datatype State = State(pages: map<string, PageSession>, accounts: map<string, AccountData>)
  datatype StopReason = ReachedLimit | NoMoreRowsLoaded | EmptyStarred | Interrupted
  datatype Effects = Effects(
    visitedMyDrive: bool, reachedAuthGate: bool, accountVisible: bool, openedStarred: bool,
    loadedIds: seq<string>, returnedIds: seq<string>, stopReason: StopReason,
    openedItems: set<string>, unstarredItems: set<string>, renamedItems: set<string>,
    movedItems: set<string>, sharedItems: set<string>, trashedItems: set<string>)

  ghost predicate WellFormedAccount(a: AccountData) {
    (forall i | 0 <= i < |a.orderedStarredIds| ::
       a.orderedStarredIds[i] in a.items &&
       a.items[a.orderedStarredIds[i]].itemId == a.orderedStarredIds[i] &&
       a.items[a.orderedStarredIds[i]].starred) &&
    (forall i, j | 0 <= i < j < |a.orderedStarredIds| ::
       a.orderedStarredIds[i] != a.orderedStarredIds[j])
  }

  ghost predicate Requires(req: Request, before: State) {
    req.maxResults >= 1 && req.pageId in before.pages &&
    before.pages[req.pageId].accountId in before.accounts &&
    WellFormedAccount(before.accounts[before.pages[req.pageId].accountId])
  }

  ghost function ItemType(token: string): string {
    if token == "Folder" then "folder" else "file"
  }

  ghost function OutputOf(a: AccountData, id: string): StarredItem
    requires id in a.items
  {
    StarredItem(a.items[id].itemName, ItemType(a.items[id].typeToken))
  }

  ghost predicate IsPrefix(xs: seq<string>, ys: seq<string>) {
    |xs| <= |ys| && (forall i | 0 <= i < |xs| :: xs[i] == ys[i])
  }

  ghost predicate ReadOnly(e: Effects) {
    e.openedItems == {} && e.unstarredItems == {} && e.renamedItems == {} &&
    e.movedItems == {} && e.sharedItems == {} && e.trashedItems == {}
  }

  ghost predicate Frame(req: Request, before: State, after: State) {
    req.pageId in before.pages && req.pageId in after.pages &&
    after.accounts == before.accounts &&
    after.pages[req.pageId].accountId == before.pages[req.pageId].accountId &&
    (forall pid | pid in before.pages && pid != req.pageId ::
       pid in after.pages && after.pages[pid] == before.pages[pid]) &&
    (forall pid | pid in after.pages :: pid in before.pages)
  }

  ghost predicate SuccessFacts(req: Request, a: AccountData, res: Result, e: Effects) {
    res.Success? && IsPrefix(e.loadedIds, a.orderedStarredIds) &&
    IsPrefix(e.returnedIds, e.loadedIds) &&
    |e.returnedIds| <= req.maxResults &&
    |res.items| == |e.returnedIds| && res.totalReturned == |res.items| &&
    (forall i | 0 <= i < |e.returnedIds| ::
       e.returnedIds[i] in a.items && i < |res.items| &&
       res.items[i] == OutputOf(a, e.returnedIds[i])) &&
    res.truncated == (e.stopReason.ReachedLimit?) &&
    (if e.stopReason.ReachedLimit? then
       |e.returnedIds| == req.maxResults
     else if e.stopReason.NoMoreRowsLoaded? then
       0 < |e.returnedIds| < req.maxResults && e.returnedIds == e.loadedIds
     else if e.stopReason.EmptyStarred? then
       |a.orderedStarredIds| == 0 && |e.loadedIds| == 0 && |e.returnedIds| == 0
     else false)
  }

  ghost predicate Contract(req: Request, before: State, after: State, res: Result, e: Effects) {
    Requires(req, before) && Frame(req, before, after) && ReadOnly(e) &&
    (e.reachedAuthGate && !e.accountVisible ==> res.AuthenticationRequiredError?) &&
    (if res.AuthenticationRequiredError? then
       e.visitedMyDrive && e.reachedAuthGate && !e.accountVisible &&
       !e.openedStarred &&
       after.pages[req.pageId].url == "https://drive.google.com/drive/my-drive"
     else if res.Success? then
       e.visitedMyDrive && e.reachedAuthGate && e.accountVisible &&
       e.openedStarred && after.pages[req.pageId].activeView == "Starred" &&
       SuccessFacts(req, before.accounts[before.pages[req.pageId].accountId], res, e)
     else true)
  }
}
