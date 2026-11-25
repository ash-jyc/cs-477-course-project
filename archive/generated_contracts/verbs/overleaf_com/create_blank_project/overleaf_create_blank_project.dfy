// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/overleaf_com/create_blank_project/overleaf_create_blank_project.py

module Contract_overleaf_create_blank_project_22e61b64 {

  // The state models dashboard-visible projects for one browser profile. Navigation and UI observations are abstract; effects record Overleaf mutations caused by this invocation.
  datatype Request = Request(projectName: string)
  datatype ProjectResult = ProjectResult(projectName: string, projectUrl: string, created: bool)
  datatype Outcome = Success(answer: ProjectResult) | InvalidName | AuthenticationRequired | ProjectNameAmbiguous | EditorNameMismatch | OperationalFailure
  datatype Project = Project(projectId: string, visibleName: string, projectUrl: string, blank: bool)
  datatype State = State(profileId: string, projects: map<string, Project>, loginRedirect: bool, dashboardReady: bool, editorOpen: bool, editorProjectId: string, editorName: string, editorUrl: string)
  datatype Effect = Created(createdId: string) | TexEdited(texId: string) | Recompiled(compileId: string) | Shared(shareId: string) | Renamed(renameId: string) | Archived(archiveId: string) | Trashed(trashId: string)

  ghost function ProjectUrlPrefix(): string { "https://www.overleaf.com/project/" }
  ghost predicate IsProjectUrl(url: string) {
    |url| > |ProjectUrlPrefix()| && url[..|ProjectUrlPrefix()|] == ProjectUrlPrefix()
  }
  ghost predicate ValidState(s: State) {
    s.profileId != "" &&
    (forall id | id in s.projects.Keys ::
       id != "" && s.projects[id].projectId == id && IsProjectUrl(s.projects[id].projectUrl))
  }
  ghost predicate Requires(req: Request, before: State) { ValidState(before) }
  ghost predicate NoMatch(s: State, name: string) {
    forall id | id in s.projects.Keys :: s.projects[id].visibleName != name
  }
  ghost predicate HasOneMatch(s: State, name: string) {
    exists id | id in s.projects.Keys ::
      s.projects[id].visibleName == name &&
      (forall other | other in s.projects.Keys ::
         s.projects[other].visibleName == name ==> other == id)
  }
  ghost predicate HasTwoMatches(s: State, name: string) {
    exists first, second | first in s.projects.Keys && second in s.projects.Keys ::
      first != second && s.projects[first].visibleName == name &&
      s.projects[second].visibleName == name
  }
  ghost predicate NoForbiddenEffects(effects: seq<Effect>) {
    forall i | 0 <= i < |effects| :: effects[i].Created?
  }
  ghost predicate NoMutation(before: State, after: State, effects: seq<Effect>) {
    after.projects == before.projects && effects == []
  }
  ghost predicate SingleCreation(before: State, after: State, effects: seq<Effect>, id: string) {
    id !in before.projects.Keys && id in after.projects.Keys &&
    after.projects.Keys == before.projects.Keys + {id} &&
    (forall prior | prior in before.projects.Keys :: after.projects[prior] == before.projects[prior]) &&
    after.projects[id].blank && effects == [Created(id)]
  }
  ghost predicate ExistingProjectSuccess(req: Request, before: State, after: State, out: Outcome, effects: seq<Effect>) {
    out.Success? && !out.answer.created && out.answer.projectName == req.projectName &&
    NoMutation(before, after, effects) &&
    (exists id | id in before.projects.Keys ::
       before.projects[id].visibleName == req.projectName &&
       out.answer.projectUrl == before.projects[id].projectUrl)
  }
  ghost predicate NewProjectSuccess(req: Request, before: State, after: State, out: Outcome, effects: seq<Effect>) {
    out.Success? && out.answer.created && out.answer.projectName == req.projectName &&
    (exists id | id in after.projects.Keys ::
       SingleCreation(before, after, effects, id) &&
       after.projects[id].visibleName == req.projectName &&
       after.editorOpen && after.editorProjectId == id &&
       after.editorName == req.projectName &&
       after.editorUrl == after.projects[id].projectUrl &&
       out.answer.projectUrl == after.projects[id].projectUrl)
  }
  ghost predicate BoundedFailure(before: State, after: State, effects: seq<Effect>) {
    NoMutation(before, after, effects) ||
    (exists id | id in after.projects.Keys :: SingleCreation(before, after, effects, id))
  }
  // A failed editor check may follow a Create click; the abstract model permits that project to persist.
  ghost predicate Contract(req: Request, before: State, after: State, out: Outcome, effects: seq<Effect>) {
    Requires(req, before) && ValidState(after) &&
    after.profileId == before.profileId && NoForbiddenEffects(effects) &&
    (if req.projectName == "" then
       out.InvalidName? && NoMutation(before, after, effects)
     else if before.loginRedirect then
       out.AuthenticationRequired? && NoMutation(before, after, effects)
     else if !before.dashboardReady then
       out.OperationalFailure? && NoMutation(before, after, effects)
     else if HasTwoMatches(before, req.projectName) then
       out.ProjectNameAmbiguous? && NoMutation(before, after, effects)
     else if HasOneMatch(before, req.projectName) then
       ExistingProjectSuccess(req, before, after, out, effects)
     else
       NoMatch(before, req.projectName) &&
       (NewProjectSuccess(req, before, after, out, effects) ||
        (out.EditorNameMismatch? && after.editorOpen &&
         after.editorName != req.projectName && BoundedFailure(before, after, effects)) ||
        (out.OperationalFailure? && BoundedFailure(before, after, effects))))
  }
}
