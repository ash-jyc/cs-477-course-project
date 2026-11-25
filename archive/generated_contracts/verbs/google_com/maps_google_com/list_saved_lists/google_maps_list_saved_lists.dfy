// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/maps_google_com/list_saved_lists/google_maps_list_saved_lists.py

module Contract_google_maps_list_saved_lists_b66b6901 {

  // Abstract saved rows represent the visible Lists panel, not a browser implementation.
  datatype Request = ListSavedListsRequest
  datatype ListRow = Row(listId: string, displayName: string)
  datatype AuthState = SignedIn | SignInPrompt | AuthUnknown
  datatype View = ListsRendered(rows: seq<ListRow>) | ListsUnavailable
  datatype State = State(browserAccount: string, saved: map<string, seq<ListRow>>, auth: AuthState, view: View)
  datatype Effect = MapOpened | SavedOpened(savedAccount: string) | ListsSelected | ListOpened(openAccount: string, openId: string) | ListCreated(createAccount: string, createId: string) | ListEdited(editAccount: string, editId: string) | ListShared(shareAccount: string, shareId: string) | ListDeleted(deleteAccount: string, deleteId: string)
  datatype FailureReason = AuthenticationUncertain | ListsViewUnavailable | NamesUnavailable
  datatype Result = Returned(loginRequired: bool, totalLists: int, listNames: seq<string>) | Raised(reason: FailureReason)

  ghost predicate WellFormedCatalog(saved: map<string, seq<ListRow>>) {
    forall account | account in saved ::
      forall i, j | 0 <= i && i < j && j < |saved[account]| ::
        saved[account][i].listId != saved[account][j].listId
  }

  ghost predicate Requires(req: Request, before: State) {
    WellFormedCatalog(before.saved) &&
    (before.auth.SignedIn? ==> before.browserAccount in before.saved)
  }

  ghost predicate ValidRenderedView(s: State) {
    if s.auth.SignedIn? && s.view.ListsRendered? then
      s.browserAccount in s.saved &&
      (forall i | 0 <= i && i < |s.view.rows| ::
         s.view.rows[i] in s.saved[s.browserAccount])
    else true
  }

  ghost function NamesOfRows(rows: seq<ListRow>): seq<string> {
    seq(|rows|, i requires 0 <= i < |rows| => rows[i].displayName)
  }

  ghost predicate UsableNames(rows: seq<ListRow>) {
    forall i | 0 <= i && i < |rows| :: rows[i].displayName != ""
  }

  ghost predicate NoListOperations(effects: seq<Effect>) {
    forall i | 0 <= i && i < |effects| ::
      !effects[i].ListOpened? && !effects[i].ListCreated? &&
      !effects[i].ListEdited? && !effects[i].ListShared? &&
      !effects[i].ListDeleted?
  }

  ghost predicate SawMap(effects: seq<Effect>) {
    exists i | 0 <= i && i < |effects| :: effects[i].MapOpened?
  }

  ghost predicate ReachedLists(account: string, effects: seq<Effect>) {
    exists i, j | 0 <= i && i < j && j < |effects| ::
      effects[i].MapOpened? && effects[j].SavedOpened? &&
      effects[j].savedAccount == account
  }

  ghost predicate LoginOutcome(result: Result) {
    result.Returned? && result.loginRequired &&
    result.totalLists == 0 && result.listNames == []
  }

  ghost predicate SuccessOutcome(view: View, result: Result) {
    view.ListsRendered? && result.Returned? &&
    !result.loginRequired && result.listNames == NamesOfRows(view.rows) &&
    result.totalLists == |view.rows|
  }

  // Persistent saved data and list operations are framed on every outcome.
  // Empty rendered lists remain unresolved: the description permits zero; source raises.
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effects: seq<Effect>) {
    Requires(req, before) &&
    before.browserAccount == after.browserAccount &&
    before.saved == after.saved &&
    ValidRenderedView(after) && NoListOperations(effects) &&
    (if after.auth.SignInPrompt? then
       LoginOutcome(result) && SawMap(effects)
     else if after.auth.SignedIn? && after.view.ListsRendered? then
       ReachedLists(after.browserAccount, effects) &&
       (if |after.view.rows| == 0 then
          result.Raised? || SuccessOutcome(after.view, result)
        else if UsableNames(after.view.rows) then
          SuccessOutcome(after.view, result)
        else result.Raised?)
     else result.Raised?)
  }
}
