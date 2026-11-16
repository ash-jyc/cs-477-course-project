// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/maps_google_com/create_list/create_saved_list.py

module Contract_create_saved_list_e0a9a8c8 {

  // Abstract persistent lists belong to the account in the existing browser profile.
  // UI observations describe Maps after navigation; no browser automation is modeled.
  datatype Sharing = Private | Shared
  datatype SavedList = SavedList(displayName: string, places: set<string>, sharing: Sharing)
  datatype Request = Request(listName: string)
  datatype Result = Returned(returnedName: string, created: bool) | AuthenticationRequired | Failure
  datatype Effect = NoCreation | ListCreated(creationAccount: string, creationId: nat)
  datatype State = State(activeAccount: string, accountControlVisible: bool, mapsOpen: bool, listsTabSelected: bool, savedLists: map<string, map<nat, SavedList>>, otherPersistent: map<string, string>)

  // Inference: each account's map represents the complete list set inspected in Saved > Lists.
  ghost predicate Requires(req: Request, before: State) {
    before.activeAccount in before.savedLists
  }

  ghost predicate ExactPresent(s: State, name: string) {
    s.activeAccount in s.savedLists &&
    (exists id: nat | id in s.savedLists[s.activeAccount] ::
       s.savedLists[s.activeAccount][id].displayName == name)
  }

  ghost predicate NewListEmpty(s: State, effect: Effect) {
    effect.ListCreated? &&
    effect.creationAccount in s.savedLists &&
    effect.creationId in s.savedLists[effect.creationAccount] &&
    s.savedLists[effect.creationAccount][effect.creationId].places == {}
  }

  ghost predicate NewListNamed(s: State, effect: Effect, name: string) {
    NewListEmpty(s, effect) &&
    s.savedLists[effect.creationAccount][effect.creationId].displayName == name
  }

  ghost predicate PersistentFrame(before: State, after: State, effect: Effect) {
    after.activeAccount == before.activeAccount &&
    after.otherPersistent == before.otherPersistent &&
    (forall account: string ::
       account in after.savedLists <==> account in before.savedLists) &&
    (if effect.NoCreation? then
       after.savedLists == before.savedLists
     else
       effect.ListCreated? &&
       effect.creationAccount == before.activeAccount &&
       before.activeAccount in before.savedLists &&
       after.activeAccount in after.savedLists &&
       effect.creationId !in before.savedLists[before.activeAccount] &&
       effect.creationId in after.savedLists[after.activeAccount] &&
       (forall account: string | account in before.savedLists && account != before.activeAccount ::
          after.savedLists[account] == before.savedLists[account]) &&
       (forall id: nat | id in before.savedLists[before.activeAccount] ::
          id in after.savedLists[after.activeAccount] &&
          after.savedLists[after.activeAccount][id] == before.savedLists[before.activeAccount][id]) &&
       (forall id: nat | id in after.savedLists[after.activeAccount] ::
          id in before.savedLists[before.activeAccount] || id == effect.creationId))
  }

  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effect: Effect) {
    Requires(req, before) &&
    PersistentFrame(before, after, effect) &&
    (if !before.accountControlVisible then
       result.AuthenticationRequired? && effect.NoCreation? && after.mapsOpen
     else if result.Returned? then
       after.mapsOpen && after.listsTabSelected &&
       result.returnedName == req.listName &&
       (if ExactPresent(before, req.listName) then
          !result.created && effect.NoCreation?
        else
          result.created && NewListNamed(after, effect, req.listName) &&
          ExactPresent(after, req.listName))
     else
       result.Failure? &&
       (ExactPresent(before, req.listName) ==> effect.NoCreation?) &&
       (effect.ListCreated? ==> NewListEmpty(after, effect)))
  }
}
