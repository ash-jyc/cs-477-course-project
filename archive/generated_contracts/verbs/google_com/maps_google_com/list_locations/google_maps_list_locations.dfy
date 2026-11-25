// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/maps_google_com/list_locations/google_maps_list_locations.py

module Contract_google_maps_list_locations_549a20a1 {

  // Saved lists and browser effects are abstract observations, not a browser implementation.
  datatype Request = Request(listName: string)
  datatype Result = Success(resultListName: string, totalLocations: nat, locations: seq<string>) | AuthenticationRequired | ListNotFound | ListNameAmbiguous
  datatype SavedList = SavedList(ownerId: string, listId: string, title: string, places: seq<string>)
  datatype State = State(profileId: string, pageId: string, pageAttached: bool, accountId: string, accountControlVisible: bool, savedLists: seq<SavedList>)
  datatype Effects = Effects(navigatedTo: seq<string>, openedSaved: bool, openedLists: bool, openedListIndices: seq<int>, scrolledListIndices: seq<int>, openedPlaces: seq<string>, notesAdded: nat, placesAdded: nat, renamedListIndices: seq<int>, sharedListIndices: seq<int>, deleteClicks: nat)

  ghost function MatchingIndices(s: State, name: string): set<int> {
    set i: int | 0 <= i < |s.savedLists| && s.savedLists[i].ownerId == s.accountId && s.savedLists[i].title == name :: i
  }

  // The caller owns an existing browser page; authentication is checked by the action.
  ghost predicate Requires(req: Request, before: State) {
    before.pageAttached
  }

  ghost predicate ReadOnlyFrame(before: State, after: State, effects: Effects) {
    after.profileId == before.profileId && after.pageId == before.pageId &&
    after.pageAttached && after.accountId == before.accountId &&
    after.savedLists == before.savedLists &&
    effects.openedPlaces == [] && effects.notesAdded == 0 &&
    effects.placesAdded == 0 && effects.renamedListIndices == [] &&
    effects.sharedListIndices == [] && effects.deleteClicks == 0
  }

  // The selected list's places are its complete display-order sequence, including equal names.
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effects: Effects) {
    Requires(req, before) && ReadOnlyFrame(before, after, effects) &&
    |effects.navigatedTo| > 0 && effects.navigatedTo[0] == "https://www.google.com/maps" &&
    (if !before.accountControlVisible then
       result.AuthenticationRequired? && !effects.openedSaved && !effects.openedLists &&
       effects.openedListIndices == [] && effects.scrolledListIndices == []
     else if |MatchingIndices(before, req.listName)| == 0 then
       result.ListNotFound? && effects.openedSaved && effects.openedLists &&
       effects.openedListIndices == [] && effects.scrolledListIndices == []
     else if |MatchingIndices(before, req.listName)| > 1 then
       result.ListNameAmbiguous? && effects.openedSaved && effects.openedLists &&
       effects.openedListIndices == [] && effects.scrolledListIndices == []
     else
       result.Success? && effects.openedSaved && effects.openedLists &&
       (exists i: int | 0 <= i < |before.savedLists| ::
          i in MatchingIndices(before, req.listName) &&
          effects.openedListIndices == [i] &&
          |effects.scrolledListIndices| > 0 &&
          (forall j: int | 0 <= j < |effects.scrolledListIndices| :: effects.scrolledListIndices[j] == i) &&
          result.resultListName == req.listName &&
          result.resultListName == before.savedLists[i].title &&
          result.locations == before.savedLists[i].places &&
          result.totalLocations == |result.locations|))
  }
}
