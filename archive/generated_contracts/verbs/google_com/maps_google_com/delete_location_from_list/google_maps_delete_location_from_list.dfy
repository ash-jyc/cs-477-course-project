// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/maps_google_com/delete_location_from_list/google_maps_delete_location_from_list.py

module Contract_google_maps_delete_location_from_list_8f3753d4 {

  // Domain identities and stored rows are abstract; browser selectors and scrolling are implementation details.
  datatype Request = Request(listName: string, locationName: string)
  datatype Place = Place(placeId: string, placeName: string, placeNotes: string)
  datatype SavedList = SavedList(listId: string, ownerId: string, listName: string, sharing: string, listNotes: string, places: seq<Place>)
  datatype State = State(browserId: string, accountId: string, accountControlVisible: bool, lists: seq<SavedList>)
  datatype Outcome = Returned(returnedListName: string, returnedLocationName: string, deleted: bool) | AuthenticationRequired | ListNotFound | ListNameAmbiguous | LocationNameAmbiguous | DeletionUnconfirmable | VerificationFailed
  datatype View = SavedView | ListsView | ListDetail(detailListId: string)
  datatype Navigation = Navigation(navBrowserId: string, url: string)
  datatype DeleteClick = DeleteClick(clickListId: string, clickPlaceId: string)
  datatype Dialog = NoDialog | DialogShown(dialogListId: string, dialogPlaceId: string)
  datatype Effects = Effects(navigations: seq<Navigation>, views: seq<View>, clicks: seq<DeleteClick>, confirmations: seq<DeleteClick>, dialog: Dialog)

  ghost predicate WellFormed(s: State) {
    forall i | 0 <= i < |s.lists| ::
      s.lists[i].listId != "" && s.lists[i].ownerId == s.accountId &&
      (forall j | 0 <= j < |s.lists| && j != i :: s.lists[j].listId != s.lists[i].listId) &&
      (forall p | 0 <= p < |s.lists[i].places| ::
         s.lists[i].places[p].placeId != "" &&
         (forall q | 0 <= q < |s.lists[i].places| && q != p ::
            s.lists[i].places[q].placeId != s.lists[i].places[p].placeId))
  }
  ghost predicate Requires(r: Request, before: State) {
    before.browserId != "" && before.accountId != "" && WellFormed(before)
  }
  ghost predicate NoList(before: State, r: Request) {
    forall i | 0 <= i < |before.lists| :: before.lists[i].listName != r.listName
  }
  ghost predicate UniqueListAt(before: State, r: Request, i: int) {
    0 <= i < |before.lists| && before.lists[i].listName == r.listName &&
    (forall j | 0 <= j < |before.lists| && j != i :: before.lists[j].listName != r.listName)
  }
  ghost predicate AmbiguousLists(before: State, r: Request) {
    exists i, j | 0 <= i < |before.lists| && 0 <= j < |before.lists| && i != j ::
      before.lists[i].listName == r.listName && before.lists[j].listName == r.listName
  }
  ghost predicate NoPlace(before: State, r: Request, i: int) {
    0 <= i < |before.lists| &&
    (forall p | 0 <= p < |before.lists[i].places| :: before.lists[i].places[p].placeName != r.locationName)
  }
  ghost predicate UniquePlaceAt(before: State, r: Request, i: int, p: int) {
    0 <= i < |before.lists| && 0 <= p < |before.lists[i].places| &&
    before.lists[i].places[p].placeName == r.locationName &&
    (forall q | 0 <= q < |before.lists[i].places| && q != p ::
       before.lists[i].places[q].placeName != r.locationName)
  }
  ghost predicate AmbiguousPlaces(before: State, r: Request, i: int) {
    0 <= i < |before.lists| &&
    (exists p, q | 0 <= p < |before.lists[i].places| && 0 <= q < |before.lists[i].places| && p != q ::
       before.lists[i].places[p].placeName == r.locationName &&
       before.lists[i].places[q].placeName == r.locationName)
  }
  // Frame permits only removal of the selected place after its Delete control is clicked.
  ghost predicate Frame(before: State, after: State, selectedListId: string, selectedPlaceId: string) {
    after.browserId == before.browserId && after.accountId == before.accountId &&
    after.accountControlVisible == before.accountControlVisible && |after.lists| == |before.lists| &&
    (forall i | 0 <= i < |before.lists| ::
       after.lists[i].listId == before.lists[i].listId &&
       after.lists[i].ownerId == before.lists[i].ownerId &&
       after.lists[i].listName == before.lists[i].listName &&
       after.lists[i].sharing == before.lists[i].sharing &&
       after.lists[i].listNotes == before.lists[i].listNotes &&
       (if before.lists[i].listId == selectedListId then
          after.lists[i].places == before.lists[i].places ||
          (exists p | 0 <= p < |before.lists[i].places| && before.lists[i].places[p].placeId == selectedPlaceId ::
             after.lists[i].places == before.lists[i].places[..p] + before.lists[i].places[p+1..])
        else after.lists[i].places == before.lists[i].places))
  }
  ghost predicate Removed(before: State, after: State, i: int, p: int) {
    0 <= i < |before.lists| && 0 <= i < |after.lists| && 0 <= p < |before.lists[i].places| &&
    after.lists[i].places == before.lists[i].places[..p] + before.lists[i].places[p+1..]
  }
  ghost predicate CommonNavigation(before: State, e: Effects) {
    e.navigations == [Navigation(before.browserId, "https://www.google.com/maps")]
  }
  ghost predicate AuthenticationCase(before: State, after: State, out: Outcome, e: Effects) {
    !before.accountControlVisible && out.AuthenticationRequired? && after == before &&
    e.views == [] && e.clicks == [] && e.confirmations == [] && e.dialog.NoDialog?
  }
  ghost predicate NoListCase(before: State, after: State, r: Request, out: Outcome, e: Effects) {
    before.accountControlVisible && NoList(before, r) && out.ListNotFound? && after == before &&
    e.views == [SavedView, ListsView] && e.clicks == [] && e.confirmations == [] && e.dialog.NoDialog?
  }
  ghost predicate AmbiguousListCase(before: State, after: State, r: Request, out: Outcome, e: Effects) {
    before.accountControlVisible && AmbiguousLists(before, r) && out.ListNameAmbiguous? && after == before &&
    e.views == [SavedView, ListsView] && e.clicks == [] && e.confirmations == [] && e.dialog.NoDialog?
  }
  ghost predicate MissingPlaceCase(before: State, after: State, r: Request, out: Outcome, e: Effects) {
    before.accountControlVisible && (exists i | 0 <= i < |before.lists| ::
                                       UniqueListAt(before, r, i) && NoPlace(before, r, i) &&
                                       out == Returned(r.listName, r.locationName, false) && after == before &&
                                       e.views == [SavedView, ListsView, ListDetail(before.lists[i].listId)] &&
                                       e.clicks == [] && e.confirmations == [] && e.dialog.NoDialog?)
  }
  ghost predicate AmbiguousPlaceCase(before: State, after: State, r: Request, out: Outcome, e: Effects) {
    before.accountControlVisible && (exists i | 0 <= i < |before.lists| ::
                                       UniqueListAt(before, r, i) && AmbiguousPlaces(before, r, i) &&
                                       out.LocationNameAmbiguous? && after == before &&
                                       e.views == [SavedView, ListsView, ListDetail(before.lists[i].listId)] &&
                                       e.clicks == [] && e.confirmations == [] && e.dialog.NoDialog?)
  }
  ghost predicate DeleteCase(before: State, after: State, r: Request, out: Outcome, e: Effects) {
    before.accountControlVisible && (exists i, p | 0 <= i < |before.lists| && 0 <= p < |before.lists[i].places| ::
                                       UniqueListAt(before, r, i) && UniquePlaceAt(before, r, i, p) &&
                                       Frame(before, after, before.lists[i].listId, before.lists[i].places[p].placeId) &&
                                       e.views == [SavedView, ListsView, ListDetail(before.lists[i].listId)] &&
                                       e.clicks == [DeleteClick(before.lists[i].listId, before.lists[i].places[p].placeId)] &&
                                       (
                                         (e.dialog.NoDialog? && e.confirmations == [] &&
                                          ((Removed(before, after, i, p) && out == Returned(r.listName, r.locationName, true)) ||
                                           (after == before && out.VerificationFailed?))) ||
                                         (e.dialog.DialogShown? && e.dialog.dialogListId == before.lists[i].listId &&
                                          e.dialog.dialogPlaceId == before.lists[i].places[p].placeId &&
                                          e.confirmations == [DeleteClick(before.lists[i].listId, before.lists[i].places[p].placeId)] &&
                                          ((Removed(before, after, i, p) && out == Returned(r.listName, r.locationName, true)) ||
                                           (after == before && out.VerificationFailed?))) ||
                                         (e.dialog.DialogShown? &&
                                          (e.dialog.dialogListId != before.lists[i].listId ||
                                           e.dialog.dialogPlaceId != before.lists[i].places[p].placeId) &&
                                          e.confirmations == [] && out.DeletionUnconfirmable?)
                                       ))
  }
  // Conditional contract: browser operations are modeled when they produce a described outcome.
  ghost predicate Contract(r: Request, before: State, after: State, out: Outcome, e: Effects) {
    Requires(r, before) && CommonNavigation(before, e) &&
    (AuthenticationCase(before, after, out, e) ||
     NoListCase(before, after, r, out, e) ||
     AmbiguousListCase(before, after, r, out, e) ||
     MissingPlaceCase(before, after, r, out, e) ||
     AmbiguousPlaceCase(before, after, r, out, e) ||
     DeleteCase(before, after, r, out, e))
  }
}
