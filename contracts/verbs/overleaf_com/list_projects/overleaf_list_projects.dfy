// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/overleaf_com/list_projects/overleaf_list_projects.py

module Contract_overleaf_list_projects_bb3fd90f {

  // The location is a parsed path; browser navigation and DOM reads remain abstract.
  datatype Request = Request(maxResults: int)
  datatype ProjectRecord = ProjectRecord(projectId: string, projectName: string, archived: bool, trashed: bool)
  datatype OverleafProject = OverleafProject(name: string, url: string)
  datatype Selection = NoneSelected | ProjectSelected(selectedId: string)
  datatype State = State(accountId: string, pagePath: string, navigationSucceeded: bool, dashboardRendered: bool, dashboard: seq<string>, catalog: map<string, ProjectRecord>, selectedProject: Selection)
  datatype Action = Navigate(target: string) | ReadDashboard | SelectProject | OpenProject | RenameProject | ArchiveProject | TrashProject | CopyProject | CreateProject
  datatype Result = Listed(projects: seq<OverleafProject>, totalReturned: int, truncated: bool) | AuthenticationRequired | InvalidLimit | BrowserFailure(reason: string)

  ghost function DashboardUrl(): string { "https://www.overleaf.com/project" }
  ghost function ProjectUrl(id: string): string { DashboardUrl() + "/" + id }
  ghost predicate Hex24(id: string) {
    |id| == 24 &&
    (forall i | 0 <= i < |id| ::
       ('0' <= id[i] && id[i] <= '9') ||
       ('a' <= id[i] && id[i] <= 'f') ||
       ('A' <= id[i] && id[i] <= 'F'))
  }

  ghost predicate LoginRedirect(s: State) { s.navigationSucceeded && s.pagePath == "/login" }

  // The catalog is account-scoped; dashboard is its rendered All-projects order.
  ghost predicate MainDashboard(s: State) {
    s.dashboardRendered &&
    (forall i | 0 <= i < |s.dashboard| ::
       s.dashboard[i] in s.catalog &&
       s.catalog[s.dashboard[i]].projectId == s.dashboard[i] &&
       Hex24(s.dashboard[i]) &&
       !s.catalog[s.dashboard[i]].archived &&
       !s.catalog[s.dashboard[i]].trashed) &&
    (forall id | id in s.catalog && !s.catalog[id].archived && !s.catalog[id].trashed ::
       exists i | 0 <= i < |s.dashboard| :: s.dashboard[i] == id)
  }

  // Effects record attempted interactions; account, project data, and selection are framed.
  ghost predicate ReadOnly(before: State, after: State, effects: seq<Action>) {
    after.accountId == before.accountId &&
    after.catalog == before.catalog &&
    after.selectedProject == before.selectedProject &&
    (forall i | 0 <= i < |effects| ::
       (effects[i].Navigate? && effects[i].target == DashboardUrl()) ||
       effects[i].ReadDashboard?)
  }

  ghost predicate Requires(req: Request, before: State) { req.maxResults > 0 }

  // The invalid-limit branch is outside Requires; every other branch is conditional on it.
  ghost predicate Contract(req: Request, before: State, after: State, out: Result, effects: seq<Action>) {
    ReadOnly(before, after, effects) &&
    (if !Requires(req, before) then
       out.InvalidLimit? && after == before && |effects| == 0
     else
       !out.InvalidLimit? &&
       |effects| > 0 && effects[0].Navigate? && effects[0].target == DashboardUrl() &&
       (LoginRedirect(after) ==> out.AuthenticationRequired?) &&
       (out.AuthenticationRequired? ==> LoginRedirect(after)) &&
       (out.Listed? ==>
          after.navigationSucceeded && !LoginRedirect(after) &&
          MainDashboard(after) &&
          |out.projects| == (if |after.dashboard| <= req.maxResults then |after.dashboard| else req.maxResults) &&
          out.totalReturned == |out.projects| &&
          out.truncated == (|after.dashboard| > req.maxResults) &&
          (exists i | 0 <= i < |effects| :: effects[i].ReadDashboard?) &&
          (forall i | 0 <= i < |out.projects| ::
             out.projects[i].name == after.catalog[after.dashboard[i]].projectName &&
             out.projects[i].url == ProjectUrl(after.dashboard[i]))))
  }
}
