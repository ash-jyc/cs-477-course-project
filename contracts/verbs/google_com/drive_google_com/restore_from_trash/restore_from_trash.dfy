// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/drive_google_com/restore_from_trash/restore_from_trash.py

module Contract_restore_from_trash_b6cdad00 {

  datatype DriveItem = DriveItem(ownerAccount: string, visibleName: string, inTrash: bool)
  datatype Request = Request(requestedName: string)
  datatype Result = Result(itemName: string, restored: bool)
  datatype Outcome = Returned(value: Result) | AuthenticationRequired | ItemNameAmbiguous | OperationalFailure
  datatype State = State(pageId: string, profileAccount: string, accountControlVisible: bool, items: map<string, DriveItem>)
  datatype Effects = Effects(navigatedPage: string, openedUrl: string, observedIds: seq<string>, selectedIds: seq<string>, restoredIds: seq<string>, deletedIds: seq<string>, renamedIds: seq<string>, movedIds: seq<string>, emptiedTrash: bool)

  // Resource IDs are stable map keys. The items map is an abstract Drive snapshot,
  // while observedIds records rows the browser actually read.
  ghost predicate Requires(req: Request, before: State) { true }

  ghost function Matches(req: Request, st: State): set<string> {
    set id | id in st.items.Keys &&
             st.items[id].ownerAccount == st.profileAccount &&
             st.items[id].inTrash &&
             st.items[id].visibleName == req.requestedName :: id
  }

  ghost predicate CompleteScan(st: State, ef: Effects) {
    forall id | id in st.items.Keys &&
                st.items[id].ownerAccount == st.profileAccount &&
                st.items[id].inTrash :: id in ef.observedIds
  }

  ghost predicate NavigationBound(st: State, ef: Effects) {
    (ef.openedUrl == "" && ef.navigatedPage == "") ||
    (ef.openedUrl == "https://drive.google.com/drive/trash" &&
     ef.navigatedPage == st.pageId)
  }

  ghost predicate NoForbiddenEffects(ef: Effects) {
    |ef.deletedIds| == 0 && |ef.renamedIds| == 0 &&
    |ef.movedIds| == 0 && !ef.emptiedTrash
  }

  ghost predicate NoItemAction(ef: Effects) {
    |ef.selectedIds| == 0 && |ef.restoredIds| == 0
  }

  ghost predicate AtMostTarget(xs: seq<string>, id: string) {
    |xs| == 0 || (|xs| == 1 && xs[0] == id)
  }

  ghost predicate RestoreChange(before: State, after: State, id: string) {
    id in before.items.Keys && id in after.items.Keys &&
    before.items.Keys == after.items.Keys &&
    after.items[id] == DriveItem(before.items[id].ownerAccount,
                                 before.items[id].visibleName, false) &&
    (forall other | other in before.items.Keys && other != id ::
       after.items[other] == before.items[other])
  }

  // Browser exceptions can occur after selection or restoration. Actual effects
  // remain confined to the unique target even when the described result is absent.
  ghost predicate OperationalFrame(req: Request, before: State, after: State, ef: Effects) {
    if before.accountControlVisible && |Matches(req, before)| == 1 then
      exists id | id in Matches(req, before) ::
        AtMostTarget(ef.selectedIds, id) &&
        AtMostTarget(ef.restoredIds, id) &&
        (if |ef.restoredIds| == 0 then after.items == before.items
         else RestoreChange(before, after, id))
    else after.items == before.items && NoItemAction(ef)
  }

  ghost predicate Contract(req: Request, before: State, after: State, out: Outcome, ef: Effects) {
    Requires(req, before) && NavigationBound(before, ef) &&
    NoForbiddenEffects(ef) &&
    after.pageId == before.pageId &&
    after.profileAccount == before.profileAccount &&
    (if out.OperationalFailure? then
       OperationalFrame(req, before, after, ef)
     else
       ef.openedUrl == "https://drive.google.com/drive/trash" &&
       (if !before.accountControlVisible then
          out.AuthenticationRequired? && after.items == before.items && NoItemAction(ef)
        else if |Matches(req, before)| == 0 then
          CompleteScan(before, ef) && out.Returned? &&
          out.value.itemName == req.requestedName && !out.value.restored &&
          after.items == before.items && NoItemAction(ef)
        else if |Matches(req, before)| > 1 then
          CompleteScan(before, ef) && out.ItemNameAmbiguous? &&
          after.items == before.items && NoItemAction(ef)
        else
          CompleteScan(before, ef) && out.Returned? &&
          out.value.itemName == req.requestedName && out.value.restored &&
          (exists id | id in Matches(req, before) ::
             ef.selectedIds == [id] && ef.restoredIds == [id] &&
             RestoreChange(before, after, id)) &&
          |Matches(req, after)| == 0))
  }
}
