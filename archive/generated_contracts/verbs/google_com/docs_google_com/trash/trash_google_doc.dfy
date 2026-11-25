// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/docs_google_com/trash/trash_google_doc.py

module Contract_trash_google_doc_b86942cd {

  // UI evidence is an observation of this invocation; Snapshot models document state, not a live service API.
  datatype Request = TrashRequest(documentTitle: string)
  datatype Outcome = Returned(titleEcho: string, trashed: bool) | AuthenticationRequired | TitleAmbiguous | InteractionFailed
  datatype Doc = DocData(title: string, visibleTo: set<string>, inTrash: bool)
  datatype Snapshot = StateData(profileId: string, accountId: string, docs: map<string, Doc>)
  datatype Tile = ResultTile(docId: string, visibleTitle: string)
  datatype Step = HomeOpened | SearchSubmitted(searchedTitle: string) | DocumentOpened(openedId: string) | EditorLoaded(loadedId: string) | FileMenuOpened(menuId: string) | MoveToTrashClicked(clickedId: string) | ConfirmationSeen(confirmedId: string)
  datatype Effects = Evidence(accountControlVisible: bool, tiles: seq<Tile>, trace: seq<Step>, trashedIds: set<string>, permanentlyDeletedIds: set<string>, trashEmptied: bool, otherMovedIds: set<string>, renamedIds: set<string>, sharedIds: set<string>, editedIds: set<string>)

  // Nonempty modeled identifiers are a structural inference; the title has no added validation.
  ghost predicate Requires(q: Request, b: Snapshot) {
    b.profileId != "" && (forall id: string | id in b.docs :: id != "")
  }
  ghost function MatchIndices(q: Request, e: Effects): set<int> {
    set i: int | 0 <= i < |e.tiles| && e.tiles[i].visibleTitle == q.documentTitle :: i
  }
  ghost predicate SameKeys(b: Snapshot, a: Snapshot) {
    forall id: string :: id in b.docs <==> id in a.docs
  }
  ghost predicate TileCoherent(b: Snapshot, e: Effects) {
    forall i: int | 0 <= i < |e.tiles| ::
      e.tiles[i].docId in b.docs &&
      e.tiles[i].visibleTitle == b.docs[e.tiles[i].docId].title &&
      b.accountId in b.docs[e.tiles[i].docId].visibleTo &&
      !b.docs[e.tiles[i].docId].inTrash
  }
  ghost predicate EffectConsistent(b: Snapshot, a: Snapshot, e: Effects) {
    forall id: string | id in b.docs && id in a.docs ::
      (id in e.trashedIds <==> !b.docs[id].inTrash && a.docs[id].inTrash)
  }
  ghost predicate NoOtherEffects(e: Effects, allowed: set<string>) {
    e.permanentlyDeletedIds == {} && !e.trashEmptied &&
    e.trashedIds <= allowed && e.otherMovedIds <= allowed &&
    e.renamedIds <= allowed && e.sharedIds <= allowed && e.editedIds <= allowed
  }
  ghost predicate NoTrashClick(e: Effects) {
    forall i: int | 0 <= i < |e.trace| :: !e.trace[i].MoveToTrashClicked?
  }
  ghost predicate NoSearchOrTrash(e: Effects) {
    forall i: int | 0 <= i < |e.trace| ::
      !e.trace[i].SearchSubmitted? && !e.trace[i].MoveToTrashClicked?
  }
  ghost predicate HomeSeen(e: Effects) {
    exists i: int :: 0 <= i < |e.trace| && e.trace[i] == HomeOpened
  }
  ghost predicate SearchFlow(q: Request, e: Effects) {
    exists h: int, s: int ::
      0 <= h < |e.trace| && 0 <= s < |e.trace| && h < s &&
      e.trace[h] == HomeOpened && e.trace[s] == SearchSubmitted(q.documentTitle)
  }
  ghost predicate MoveFlow(q: Request, e: Effects, id: string) {
    exists h: int, s: int, d: int, l: int, m: int, c: int, v: int ::
      0 <= h < |e.trace| && 0 <= s < |e.trace| && 0 <= d < |e.trace| &&
      0 <= l < |e.trace| && 0 <= m < |e.trace| && 0 <= c < |e.trace| &&
      0 <= v < |e.trace| && h < s < d < l < m < c < v &&
      e.trace[h] == HomeOpened && e.trace[s] == SearchSubmitted(q.documentTitle) &&
      e.trace[d] == DocumentOpened(id) && e.trace[l] == EditorLoaded(id) &&
      e.trace[m] == FileMenuOpened(id) && e.trace[c] == MoveToTrashClicked(id) &&
      e.trace[v] == ConfirmationSeen(id)
  }
  ghost predicate TargetFrame(b: Snapshot, a: Snapshot, id: string) {
    id in b.docs && id in a.docs &&
    (forall other: string | other in b.docs && other != id ::
       other in a.docs && a.docs[other] == b.docs[other]) &&
    (a.docs[id] == b.docs[id] ||
     a.docs[id] == DocData(b.docs[id].title, b.docs[id].visibleTo, true))
  }
  ghost predicate TargetMoved(b: Snapshot, a: Snapshot, id: string) {
    TargetFrame(b, a, id) && !b.docs[id].inTrash &&
    a.docs[id] == DocData(b.docs[id].title, b.docs[id].visibleTo, true)
  }

  // InteractionFailed represents an unconfirmed editor/menu operation; its partial target effect is bounded.
  ghost predicate Contract(q: Request, b: Snapshot, a: Snapshot, o: Outcome, e: Effects) {
    Requires(q, b) && b.profileId == a.profileId && b.accountId == a.accountId &&
    SameKeys(b, a) && EffectConsistent(b, a, e) &&
    (if !e.accountControlVisible then
       o.AuthenticationRequired? && HomeSeen(e) && NoSearchOrTrash(e) &&
       e.tiles == [] && b.docs == a.docs && NoOtherEffects(e, {})
     else
       b.accountId != "" && TileCoherent(b, e) && SearchFlow(q, e) &&
       (if |MatchIndices(q, e)| == 0 then
          o.Returned? && o.titleEcho == q.documentTitle && !o.trashed &&
          b.docs == a.docs && NoTrashClick(e) && NoOtherEffects(e, {})
        else if |MatchIndices(q, e)| > 1 then
          o.TitleAmbiguous? && b.docs == a.docs && NoTrashClick(e) &&
          NoOtherEffects(e, {})
        else
          exists i: int :: 0 <= i < |e.tiles| && i in MatchIndices(q, e) &&
                           NoOtherEffects(e, {e.tiles[i].docId}) &&
                           (if o.Returned? then
                              o.titleEcho == q.documentTitle && o.trashed &&
                              TargetMoved(b, a, e.tiles[i].docId) &&
                              MoveFlow(q, e, e.tiles[i].docId)
                            else
                              o.InteractionFailed? && TargetFrame(b, a, e.tiles[i].docId) &&
                              !MoveFlow(q, e, e.tiles[i].docId))))
  }
}
