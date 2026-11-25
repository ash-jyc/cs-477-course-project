// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/maps_google_com/add_location_to_list/google_maps_add_location_to_list.py

module Contract_google_maps_add_location_to_list_248bcf52 {

  // Abstract state records Maps domain data and observations available to this invocation.
  // It specifies outcomes and effects, not browser automation or remote persistence proof.
  datatype Maybe<T> = None | Some(item: T)
  datatype Request = Request(locationQuery: string, listName: string)
  datatype AddLocationResult = AddLocationResult(locationName: string, listName: string, added: bool)
  datatype Outcome = Succeeded(value: AddLocationResult) | AuthenticationRequired | ListNotFound | ListNameAmbiguous | LocationAmbiguous
  datatype SavedList = SavedList(title: string, visibleTo: set<string>)
  datatype SavedEntry = SavedEntry(placeId: nat, listId: nat)
  datatype State = State(browserId: string, pageId: string, accountId: string, accountVisible: bool, lists: map<nat, SavedList>, places: map<nat, string>, saved: set<SavedEntry>, searchMatches: map<string, set<nat>>, pickerListIds: set<nat>)
  datatype Effect = Effect(browserId: string, pageId: string, openedMaps: bool, searchedText: Maybe<string>, openedPlaceId: Maybe<nat>, clickedListId: Maybe<nat>, clickedNewList: bool, createdBrowser: bool, closedBrowser: bool, pickerChecked: bool)

  ghost predicate Requires(s: State, r: Request) {
    (forall entry | entry in s.saved :: entry.placeId in s.places && entry.listId in s.lists) &&
    (forall q | q in s.searchMatches ::
       (forall pid | pid in s.searchMatches[q] :: pid in s.places)) &&
    (forall lid | lid in s.pickerListIds :: lid in s.lists)
  }

  ghost function MatchingLists(s: State, name: string): set<nat> {
    set lid | lid in s.lists && s.accountId in s.lists[lid].visibleTo && s.lists[lid].title == name :: lid
  }

  ghost function SearchMatches(s: State, query: string): set<nat> {
    if query in s.searchMatches then s.searchMatches[query] else {}
  }

  ghost predicate PickerHasTarget(s: State, r: Request) {
    exists lid | lid in MatchingLists(s, r.listName) :: lid in s.pickerListIds
  }

  ghost predicate DomainFrame(before: State, after: State) {
    after.browserId == before.browserId && after.pageId == before.pageId &&
    after.accountId == before.accountId && after.lists == before.lists &&
    after.places == before.places
  }

  ghost predicate FailureFrame(before: State, after: State, e: Effect) {
    after.saved == before.saved && e.clickedListId == None
  }

  ghost predicate SuccessCase(r: Request, before: State, after: State, o: Outcome, e: Effect) {
    o.Succeeded? && e.searchedText == Some(r.locationQuery) &&
    e.pickerChecked &&
    (exists lid | lid in MatchingLists(before, r.listName) ::
       lid in before.pickerListIds &&
       (exists pid | pid in SearchMatches(before, r.locationQuery) ::
          pid in before.places && e.openedPlaceId == Some(pid) &&
          o.value.locationName == before.places[pid] &&
          o.value.listName == r.listName &&
          SavedEntry(pid, lid) in after.saved &&
          (if SavedEntry(pid, lid) in before.saved then
             !o.value.added && after.saved == before.saved && e.clickedListId == None
           else
             o.value.added &&
             after.saved == before.saved + {SavedEntry(pid, lid)} &&
             e.clickedListId == Some(lid))))
  }

  ghost predicate Contract(r: Request, before: State, after: State, o: Outcome, e: Effect) {
    Requires(before, r) && DomainFrame(before, after) &&
    e.browserId == before.browserId && e.pageId == before.pageId &&
    e.openedMaps && !e.clickedNewList && !e.createdBrowser && !e.closedBrowser &&
    (if !before.accountVisible then
       o.AuthenticationRequired? && FailureFrame(before, after, e)
     else if |MatchingLists(before, r.listName)| == 0 then
       o.ListNotFound? && FailureFrame(before, after, e)
     else if |MatchingLists(before, r.listName)| > 1 then
       o.ListNameAmbiguous? && FailureFrame(before, after, e)
     else if |SearchMatches(before, r.locationQuery)| != 1 then
       o.LocationAmbiguous? && e.searchedText == Some(r.locationQuery) &&
       FailureFrame(before, after, e)
     else if !PickerHasTarget(before, r) then
       o.ListNotFound? && FailureFrame(before, after, e)
     else
       SuccessCase(r, before, after, o, e))
  }
}
