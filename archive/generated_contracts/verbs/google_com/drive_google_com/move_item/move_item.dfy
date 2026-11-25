// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/drive_google_com/move_item/move_item.py

module Contract_move_item_9ab3a317 {

  // Abstract Drive items and effects, not a model of Playwright timing or DOM behavior.
  // The current-location label is a picker observation; it is not assumed to prove parent identity.
  datatype MoveRequest = MoveRequest(itemName: string, destinationFolder: string)
  datatype DriveItem = DriveItem(ownerAccount: string, visibleName: string, parentId: int, isFolder: bool)
  datatype DriveState = DriveState(sessionAccount: string, accountControlVisible: bool, roots: map<string, int>, items: map<int, DriveItem>, currentLocationLabel: string)
  datatype MoveResult = MoveReturn(returnedItemName: string, returnedDestination: string, moved: bool)
                      | AuthenticationRequiredError | ItemNotFoundError | ItemNameAmbiguousError
                      | DestinationNotFoundError | DestinationAmbiguousError
  datatype DriveEffect = MoveEffect(affectedId: int, priorParent: int, destinationId: int)
                       | CreateFolderEffect | RenameEffect | StarEffect | ShareEffect | TrashEffect | CopyEffect

  ghost predicate Requires(req: MoveRequest, before: DriveState) {
    before.sessionAccount in before.roots
  }

  ghost predicate SourceMatch(req: MoveRequest, s: DriveState, id: int) {
    s.sessionAccount in s.roots && id in s.items &&
    s.items[id].ownerAccount == s.sessionAccount &&
    s.items[id].parentId == s.roots[s.sessionAccount] &&
    s.items[id].visibleName == req.itemName
  }

  ghost predicate DestinationMatch(req: MoveRequest, s: DriveState, id: int) {
    s.sessionAccount in s.roots && id in s.items &&
    s.items[id].ownerAccount == s.sessionAccount &&
    s.items[id].parentId == s.roots[s.sessionAccount] &&
    s.items[id].isFolder &&
    s.items[id].visibleName == req.destinationFolder
  }

  ghost predicate NoSource(req: MoveRequest, s: DriveState) {
    forall id: int :: !SourceMatch(req, s, id)
  }

  ghost predicate MultipleSources(req: MoveRequest, s: DriveState) {
    exists firstId: int, secondId: int ::
      firstId != secondId && SourceMatch(req, s, firstId) && SourceMatch(req, s, secondId)
  }

  ghost predicate UniqueSource(req: MoveRequest, s: DriveState, id: int) {
    SourceMatch(req, s, id) &&
    (forall otherId: int :: SourceMatch(req, s, otherId) ==> otherId == id)
  }

  ghost predicate NoDestination(req: MoveRequest, s: DriveState) {
    forall id: int :: !DestinationMatch(req, s, id)
  }

  ghost predicate MultipleDestinations(req: MoveRequest, s: DriveState) {
    exists firstId: int, secondId: int ::
      firstId != secondId && DestinationMatch(req, s, firstId) && DestinationMatch(req, s, secondId)
  }

  ghost predicate UniqueDestination(req: MoveRequest, s: DriveState, id: int) {
    DestinationMatch(req, s, id) &&
    (forall otherId: int :: DestinationMatch(req, s, otherId) ==> otherId == id)
  }

  ghost predicate NoDriveChange(before: DriveState, after: DriveState, effects: seq<DriveEffect>) {
    after.items == before.items && effects == []
  }

  ghost predicate MoveOnly(before: DriveState, after: DriveState, effects: seq<DriveEffect>, sourceId: int, destinationId: int) {
    sourceId in before.items && destinationId in before.items && sourceId != destinationId &&
    after.items == before.items[sourceId := DriveItem(
      before.items[sourceId].ownerAccount, before.items[sourceId].visibleName,
      destinationId, before.items[sourceId].isFolder)] &&
    effects == [MoveEffect(sourceId, before.items[sourceId].parentId, destinationId)]
  }

  ghost predicate Contract(req: MoveRequest, before: DriveState, after: DriveState, outcome: MoveResult, effects: seq<DriveEffect>) {
    Requires(req, before) &&
    after.sessionAccount == before.sessionAccount && after.roots == before.roots &&
    ((!before.accountControlVisible && outcome.AuthenticationRequiredError? &&
      NoDriveChange(before, after, effects)) ||
     (before.accountControlVisible && NoSource(req, before) &&
      outcome.ItemNotFoundError? && NoDriveChange(before, after, effects)) ||
     (before.accountControlVisible && MultipleSources(req, before) &&
      outcome.ItemNameAmbiguousError? && NoDriveChange(before, after, effects)) ||
     (exists sourceId: int :: before.accountControlVisible && UniqueSource(req, before, sourceId) &&
                              ((before.currentLocationLabel == req.destinationFolder && outcome.MoveReturn? &&
                                outcome.returnedItemName == req.itemName &&
                                outcome.returnedDestination == req.destinationFolder && !outcome.moved &&
                                NoDriveChange(before, after, effects)) ||
                               (before.currentLocationLabel != req.destinationFolder &&
                                ((NoDestination(req, before) && outcome.DestinationNotFoundError? &&
                                  NoDriveChange(before, after, effects)) ||
                                 (MultipleDestinations(req, before) && outcome.DestinationAmbiguousError? &&
                                  NoDriveChange(before, after, effects)) ||
                                 (exists destinationId: int :: UniqueDestination(req, before, destinationId) &&
                                                               outcome.MoveReturn? && outcome.returnedItemName == req.itemName &&
                                                               outcome.returnedDestination == req.destinationFolder && outcome.moved &&
                                                               MoveOnly(before, after, effects, sourceId, destinationId)))))))
  }
}
