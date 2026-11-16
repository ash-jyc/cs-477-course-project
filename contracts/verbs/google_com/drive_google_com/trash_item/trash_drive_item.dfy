// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/drive_google_com/trash_item/trash_drive_item.py

module Contract_trash_drive_item_300d215d {

  // Item IDs model stable Drive identity. Names are compared at the normalized visible-text boundary; the raw whitespace rule is unresolved.
  datatype AccountId = AccountId(value: string)
  datatype PageId = PageId(value: string)
  datatype ItemId = ItemId(value: string)
  datatype Place = TopLevelMyDrive | InTrash | Elsewhere
  datatype View = MyDriveView | TrashView | OtherView
  datatype DriveItem = DriveItem(itemAccount: AccountId, visibleName: string, place: Place, sharedWith: set<AccountId>)
  datatype Request = Request(itemName: string, pageId: PageId)
  datatype Result = Returned(returnedItemName: string, wasTrashed: bool) | AuthRequired | AmbiguousName
  datatype State = State(activeAccount: AccountId, activePage: PageId, accountControlVisible: bool, items: map<ItemId, DriveItem>)
  datatype Effect = Effect(navigation: seq<View>, contextMenus: seq<ItemId>, movesToTrash: seq<ItemId>, otherMoves: set<ItemId>, permanentDeletes: set<ItemId>, trashEmpties: nat, renames: set<ItemId>, shares: set<ItemId>, browserLaunches: nat, browserCloses: nat, aiCalls: nat)

  ghost predicate NameMatches(visibleName: string, requestedName: string) { visibleName == requestedName }

  ghost function MatchIds(s: State, req: Request): set<ItemId> {
    set id: ItemId | id in s.items.Keys && s.items[id].itemAccount == s.activeAccount && s.items[id].place == TopLevelMyDrive && NameMatches(s.items[id].visibleName, req.itemName) :: id
  }

  ghost predicate Requires(req: Request, before: State) { req.pageId == before.activePage }

  ghost predicate CommonFrame(before: State, after: State, eff: Effect) {
    after.activeAccount == before.activeAccount && after.activePage == before.activePage &&
    after.items.Keys == before.items.Keys &&
    |eff.navigation| > 0 && eff.navigation[0] == MyDriveView &&
    eff.otherMoves == {} && eff.permanentDeletes == {} && eff.trashEmpties == 0 &&
    eff.renames == {} && eff.shares == {} &&
    eff.browserLaunches == 0 && eff.browserCloses == 0 && eff.aiCalls == 0
  }

  ghost predicate NoItemMutation(before: State, after: State, eff: Effect) {
    after.items == before.items && eff.contextMenus == [] && eff.movesToTrash == []
  }

  ghost predicate MovedRequestedItem(req: Request, before: State, after: State, eff: Effect) {
    exists id | id in MatchIds(before, req) && id in before.items.Keys && id in after.items.Keys ::
      eff.contextMenus == [id] && eff.movesToTrash == [id] &&
      after.items[id] == DriveItem(before.items[id].itemAccount, before.items[id].visibleName, InTrash, before.items[id].sharedWith) &&
      (forall other | other in before.items.Keys && other in after.items.Keys && other != id :: after.items[other] == before.items[other]) &&
      |MatchIds(after, req)| == 0 &&
      (exists j | 1 <= j < |eff.navigation| :: eff.navigation[j] == TrashView)
  }

  // Outcome constructors represent described returns and exceptions; other Playwright failures remain outside this model.
  ghost predicate Contract(req: Request, before: State, after: State, out: Result, eff: Effect) {
    Requires(req, before) && CommonFrame(before, after, eff) &&
    (if !before.accountControlVisible then
       out == AuthRequired && NoItemMutation(before, after, eff)
     else if |MatchIds(before, req)| == 0 then
       out == Returned(req.itemName, false) && NoItemMutation(before, after, eff)
     else if |MatchIds(before, req)| > 1 then
       out == AmbiguousName && NoItemMutation(before, after, eff)
     else
       out == Returned(req.itemName, true) && MovedRequestedItem(req, before, after, eff))
  }
}
