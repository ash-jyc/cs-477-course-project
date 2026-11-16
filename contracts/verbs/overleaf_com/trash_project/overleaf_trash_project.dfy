// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/overleaf_com/trash_project/overleaf_trash_project.py

module Contract_overleaf_trash_project_f778465d {

  // Abstract project identities and locations model the dashboard state.
  // UI navigation and modal text are observations; only confirmation may move a project.
  datatype Location = Main | Trash
  datatype Project = Project(id: string, owner: string, title: string, location: Location)
  datatype State = State(account: string, signedIn: bool, projects: seq<Project>)
  datatype Request = Request(projectName: string)
  datatype Result = Result(projectName: string, trashed: bool)
  datatype Outcome = Returned(answer: Result) | InvalidName | AuthenticationRequired | AmbiguousName | ModalMismatch | VerificationFailed | OtherFailure
  datatype Effect = NoTrash | OpenedModal(openedId: string, openedNames: seq<string>) | ConfirmedTrash(confirmedId: string, confirmedNames: seq<string>)

  // This compact trim model covers common edge whitespace; full Python Unicode strip is unresolved.
  ghost predicate EdgeWhitespace(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate Normalized(raw: string, name: string) {
    exists lo, hi :: 0 <= lo <= hi <= |raw| && name == raw[lo..hi] &&
                     (forall k | 0 <= k < |raw| && (k < lo || hi <= k) :: EdgeWhitespace(raw[k])) &&
                     (lo == hi || (!EdgeWhitespace(raw[lo]) && !EdgeWhitespace(raw[hi - 1])))
  }
  ghost predicate WellFormed(s: State) {
    (forall i | 0 <= i < |s.projects| :: s.projects[i].id != "") &&
    (forall i, j | 0 <= i < |s.projects| && 0 <= j < |s.projects| && i != j ::
       s.projects[i].id != s.projects[j].id)
  }
  ghost predicate MainMatch(s: State, name: string, i: int) {
    0 <= i < |s.projects| && s.projects[i].owner == s.account &&
    s.projects[i].location == Main && s.projects[i].title == name
  }
  ghost predicate NoMatch(s: State, name: string) {
    forall i | 0 <= i < |s.projects| :: !MainMatch(s, name, i)
  }
  ghost predicate UniqueMatch(s: State, name: string, i: int) {
    MainMatch(s, name, i) &&
    (forall j | 0 <= j < |s.projects| && j != i :: !MainMatch(s, name, j))
  }
  ghost predicate AmbiguousMatch(s: State, name: string) {
    exists i, j :: 0 <= i < |s.projects| && 0 <= j < |s.projects| &&
                   i != j && MainMatch(s, name, i) && MainMatch(s, name, j)
  }
  ghost predicate TrashContainsId(s: State, projectId: string) {
    exists i :: 0 <= i < |s.projects| && s.projects[i].id == projectId &&
                s.projects[i].owner == s.account && s.projects[i].location == Trash
  }
  ghost function AffectedId(e: Effect): string {
    if e.OpenedModal? then e.openedId else if e.ConfirmedTrash? then e.confirmedId else ""
  }
  ghost predicate BoundEffect(before: State, name: string, e: Effect) {
    e.NoTrash? || (before.signedIn &&
                   (exists i :: UniqueMatch(before, name, i) && AffectedId(e) == before.projects[i].id) &&
                   (e.ConfirmedTrash? ==> name in e.confirmedNames))
  }
  ghost predicate Frame(before: State, after: State, e: Effect) {
    after.account == before.account && after.signedIn == before.signedIn &&
    |after.projects| == |before.projects| &&
    (forall i | 0 <= i < |before.projects| ::
       after.projects[i].id == before.projects[i].id &&
       after.projects[i].owner == before.projects[i].owner &&
       after.projects[i].title == before.projects[i].title &&
       (if e.ConfirmedTrash? && before.projects[i].id == e.confirmedId
        then after.projects[i].location == before.projects[i].location ||
             after.projects[i].location == Trash
        else after.projects[i].location == before.projects[i].location))
  }
  ghost predicate Requires(req: Request, before: State) { WellFormed(before) }
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, e: Effect) {
    Requires(req, before) && Frame(before, after, e) &&
    (exists name :: Normalized(req.projectName, name) && BoundEffect(before, name, e) &&
                    ((outcome.InvalidName? && name == "" && e.NoTrash?) ||
                     (outcome.AuthenticationRequired? && name != "" && !before.signedIn && e.NoTrash?) ||
                     (outcome.AmbiguousName? && name != "" && before.signedIn &&
                      AmbiguousMatch(before, name) && e.NoTrash?) ||
                     (outcome.ModalMismatch? && name != "" && e.OpenedModal? &&
                      name !in e.openedNames) ||
                     (outcome.VerificationFailed? && name != "" && e.ConfirmedTrash?) ||
                     (outcome.Returned? && name != "" && before.signedIn &&
                      outcome.answer.projectName == name &&
                      (if outcome.answer.trashed
                       then e.ConfirmedTrash? &&
                            (exists i :: UniqueMatch(before, name, i) &&
                                         e.confirmedId == before.projects[i].id &&
                                         NoMatch(after, name) && TrashContainsId(after, e.confirmedId))
                       else NoMatch(before, name) && e.NoTrash?)) ||
                     (outcome.OtherFailure? && name != "")))
  }
}
