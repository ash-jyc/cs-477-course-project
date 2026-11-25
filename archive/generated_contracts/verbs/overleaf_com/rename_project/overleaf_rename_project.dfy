// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/overleaf_com/rename_project/overleaf_rename_project.py

module Contract_overleaf_rename_project_3f442cdd {

  // Projects are abstract state; steps record the invocation's observable UI actions.
  datatype ProjectId = ProjectId(number: nat)
  datatype AccountId = AccountId(number: nat)
  datatype Project = Project(owner: AccountId, visibleName: string)
  datatype Request = Request(currentName: string, newName: string)
  datatype Result = Result(oldName: string, newName: string, renamed: bool)
  datatype State = State(account: AccountId, projects: map<ProjectId, Project>)
  datatype DashboardView = LoginRedirect | VisibleRows(rows: set<ProjectId>) | DashboardUnavailable
  datatype UiStep = OpenDashboard
                  | SelectProject(selected: ProjectId)
                  | MoreMenu | ChooseRename | EnterName(entered: string)
                  | SubmitRename | ReloadDashboard
                  | OpenProject(openedProject: ProjectId) | CopyProject(copied: ProjectId)
                  | ArchiveProject(archived: ProjectId) | TrashProject(trashed: ProjectId)
                  | EditContent(edited: ProjectId)
  datatype Effect = Effect(initialView: DashboardView, finalView: DashboardView, steps: seq<UiStep>)
  datatype Outcome = Returned(value: Result) | InvalidName | AuthenticationRequired
                   | ProjectNameAmbiguous | TargetNameAlreadyExists | VerificationFailed | InteractionFailed

  ghost predicate Requires(req: Request, before: State) {
    req.currentName != "" && req.newName != ""
  }
  ghost predicate ViewFor(s: State, v: DashboardView) {
    v.VisibleRows? ==>
      (forall p | p in v.rows :: p in s.projects.Keys && s.projects[p].owner == s.account)
  }
  ghost function Matches(s: State, v: DashboardView, name: string): set<ProjectId> {
    if v.VisibleRows? then
      set p | p in v.rows && p in s.projects.Keys && s.projects[p].visibleName == name :: p
    else {}
  }
  ghost predicate Unchanged(before: State, after: State) { after == before }
  ghost predicate FrameExcept(before: State, after: State, p: ProjectId) {
    p in before.projects.Keys && before.account == after.account &&
    before.projects.Keys == after.projects.Keys &&
    (forall k | k in before.projects.Keys && k != p :: before.projects[k] == after.projects[k])
  }
  ghost predicate RenamedState(before: State, after: State, p: ProjectId, name: string) {
    FrameExcept(before, after, p) &&
    after.projects[p] == Project(before.projects[p].owner, name)
  }
  ghost predicate NoForbidden(e: Effect) {
    forall i | 0 <= i < |e.steps| ::
      !e.steps[i].OpenProject? && !e.steps[i].CopyProject? &&
      !e.steps[i].ArchiveProject? && !e.steps[i].TrashProject? &&
      !e.steps[i].EditContent?
  }
  ghost function RenameSteps(p: ProjectId, name: string): seq<UiStep> {
    [OpenDashboard, SelectProject(p), MoreMenu, ChooseRename, EnterName(name),
     SubmitRename, ReloadDashboard]
  }
  ghost predicate StepsPrefix(e: Effect, p: ProjectId, name: string) {
    1 <= |e.steps| <= |RenameSteps(p, name)| &&
    e.steps == RenameSteps(p, name)[..|e.steps|]
  }
  ghost predicate Verified(after: State, e: Effect, p: ProjectId, req: Request) {
    e.finalView.VisibleRows? && p in e.finalView.rows &&
    p in after.projects.Keys && after.projects[p].visibleName == req.newName &&
    Matches(after, e.finalView, req.currentName) == {}
  }
  ghost predicate RenameOutcome(req: Request, before: State, after: State,
                                e: Effect, out: Outcome, p: ProjectId) {
    if out.Returned? then
      out.value == Result(req.currentName, req.newName, true) &&
      e.steps == RenameSteps(p, req.newName) &&
      RenamedState(before, after, p, req.newName) && Verified(after, e, p, req)
    else if out.VerificationFailed? then
      e.steps == RenameSteps(p, req.newName) && e.finalView.VisibleRows? &&
      (Unchanged(before, after) || RenamedState(before, after, p, req.newName)) &&
      !Verified(after, e, p, req)
    else if out.AuthenticationRequired? then
      e.steps == RenameSteps(p, req.newName) && e.finalView.LoginRedirect? &&
      (Unchanged(before, after) || RenamedState(before, after, p, req.newName))
    else
      out.InteractionFailed? && StepsPrefix(e, p, req.newName) &&
      (if SubmitRename in e.steps then
         Unchanged(before, after) || RenamedState(before, after, p, req.newName)
       else Unchanged(before, after))
  }
  // Invalid input is modeled separately; all other branches require Requires.
  ghost predicate Contract(req: Request, before: State, after: State,
                           e: Effect, out: Outcome) {
    ViewFor(before, e.initialView) && ViewFor(after, e.finalView) && NoForbidden(e) &&
    (if !Requires(req, before) then
       out.InvalidName? && Unchanged(before, after) && e.steps == []
     else if e.initialView.LoginRedirect? then
       out.AuthenticationRequired? && Unchanged(before, after) && e.steps == [OpenDashboard]
     else if e.initialView.DashboardUnavailable? then
       out.InteractionFailed? && Unchanged(before, after) && e.steps == [OpenDashboard]
     else if |Matches(before, e.initialView, req.currentName)| == 0 then
       out.Returned? && out.value == Result(req.currentName, req.newName, false) &&
       Unchanged(before, after) && e.steps == [OpenDashboard]
     else if |Matches(before, e.initialView, req.currentName)| > 1 then
       out.ProjectNameAmbiguous? && Unchanged(before, after) && e.steps == [OpenDashboard]
     else if req.currentName == req.newName then
       out.Returned? && out.value == Result(req.currentName, req.newName, false) &&
       Unchanged(before, after) && e.steps == [OpenDashboard]
     else if |Matches(before, e.initialView, req.newName)| > 0 then
       out.TargetNameAlreadyExists? && Unchanged(before, after) && e.steps == [OpenDashboard]
     else
       forall p | p in Matches(before, e.initialView, req.currentName) ::
         RenameOutcome(req, before, after, e, out, p))
  }
}
