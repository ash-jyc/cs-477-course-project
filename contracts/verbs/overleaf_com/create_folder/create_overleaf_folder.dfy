// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/overleaf_com/create_folder/create_overleaf_folder.py

module Contract_create_overleaf_folder_9449e6c2 {

  // State models a complete project tree; browser timing and clicks are outside this abstraction.
  datatype EntryKind = Folder | NonFolder
  datatype Entry = Entry(entryId: string, entryPath: string, entryName: string, entryParent: string, entryKind: EntryKind, fileData: seq<nat>)
  datatype Project = Project(projectId: string, visibleName: string, items: seq<Entry>, settings: map<string, string>)
  datatype State = State(projects: seq<Project>, browserOpen: bool, dashboardRedirectsToLogin: bool)
  datatype Request = Request(projectName: string, folderName: string, parentPath: string)
  datatype FolderResult = FolderResult(projectName: string, folderPath: string, folderId: string, created: bool)
  datatype ErrorCode = InvalidFolderName | AuthenticationRequired | ProjectNotFound | ProjectNameAmbiguous | ParentFolderNotFound | ParentFolderAmbiguous
  datatype Result = Success(value: FolderResult) | Failure(error: ErrorCode)
  datatype Effect = NoWrite | FolderAdded(affectedProject: string, affectedFolder: string, affectedPath: string)

  ghost function ParentPath(path: string): string { if path == "/" then "" else path }
  ghost function ChildPath(parent: string, name: string): string { if parent == "" then name else parent + "/" + name }
  ghost predicate ValidName(name: string) {
    name != "" && forall i | 0 <= i < |name| :: name[i] != '/' && name[i] != '\\'
  }
  ghost function ProjectMatches(s: State, name: string): set<int> {
    set i | 0 <= i < |s.projects| && s.projects[i].visibleName == name :: i
  }
  ghost function ParentMatches(p: Project, path: string): set<int> {
    set i | 0 <= i < |p.items| && p.items[i].entryPath == path && p.items[i].entryKind == Folder :: i
  }
  ghost function ChildMatches(p: Project, path: string): set<int> {
    set i | 0 <= i < |p.items| && p.items[i].entryPath == path :: i
  }
  ghost predicate FirstChild(p: Project, path: string, i: int) {
    0 <= i < |p.items| && p.items[i].entryPath == path &&
    forall j | 0 <= j < i :: p.items[j].entryPath != path
  }
  // Project IDs distinguish projects with the same visible name; folder IDs are opaque handles.
  ghost predicate Requires(req: Request, before: State) {
    before.browserOpen &&
    (forall i | 0 <= i < |before.projects| :: before.projects[i].projectId != "") &&
    (forall i, j | 0 <= i < j < |before.projects| :: before.projects[i].projectId != before.projects[j].projectId) &&
    (forall i | 0 <= i < |before.projects| ::
       forall j | 0 <= j < |before.projects[i].items| ::
         before.projects[i].items[j].entryKind == Folder ==> before.projects[i].items[j].entryId != "")
  }
  ghost predicate Frame(before: State, after: State) {
    after.browserOpen == before.browserOpen &&
    after.dashboardRedirectsToLogin == before.dashboardRedirectsToLogin
  }
  ghost predicate FailedAs(before: State, after: State, result: Result, effect: Effect, code: ErrorCode) {
    after == before && result == Failure(code) && effect == NoWrite
  }
  ghost predicate ExistingResult(req: Request, before: State, after: State, result: Result, effect: Effect, entry: Entry) {
    after == before && effect == NoWrite &&
    result == Success(FolderResult(req.projectName, entry.entryPath, entry.entryId, false))
  }
  ghost predicate CreatedState(before: State, after: State, projectIndex: int, req: Request, id: string) {
    0 <= projectIndex < |before.projects| &&
    after.projects == before.projects[projectIndex := Project(
      before.projects[projectIndex].projectId,
      before.projects[projectIndex].visibleName,
      before.projects[projectIndex].items + [Entry(id, ChildPath(ParentPath(req.parentPath), req.folderName), req.folderName, ParentPath(req.parentPath), Folder, [])],
      before.projects[projectIndex].settings)]
  }
  ghost predicate NewResult(req: Request, before: State, after: State, result: Result, effect: Effect, projectIndex: int) {
    0 <= projectIndex < |before.projects| &&
    exists id: string :: id != "" &&
                         (forall k | 0 <= k < |before.projects[projectIndex].items| :: before.projects[projectIndex].items[k].entryId != id) &&
                         CreatedState(before, after, projectIndex, req, id) &&
                         effect == FolderAdded(before.projects[projectIndex].projectId, id, ChildPath(ParentPath(req.parentPath), req.folderName)) &&
                         result == Success(FolderResult(req.projectName, ChildPath(ParentPath(req.parentPath), req.folderName), id, true))
  }
  ghost predicate ChildContract(req: Request, before: State, after: State, result: Result, effect: Effect, projectIndex: int) {
    0 <= projectIndex < |before.projects| &&
    (if |ChildMatches(before.projects[projectIndex], ChildPath(ParentPath(req.parentPath), req.folderName))| == 0
     then NewResult(req, before, after, result, effect, projectIndex)
     else exists k | 0 <= k < |before.projects[projectIndex].items| &&
                     FirstChild(before.projects[projectIndex], ChildPath(ParentPath(req.parentPath), req.folderName), k) ::
         if before.projects[projectIndex].items[k].entryKind == Folder
         then ExistingResult(req, before, after, result, effect, before.projects[projectIndex].items[k])
         else FailedAs(before, after, result, effect, InvalidFolderName))
  }
  ghost predicate ProjectContract(req: Request, before: State, after: State, result: Result, effect: Effect, projectIndex: int) {
    0 <= projectIndex < |before.projects| &&
    (if ParentPath(req.parentPath) == ""
     then ChildContract(req, before, after, result, effect, projectIndex)
     else if |ParentMatches(before.projects[projectIndex], ParentPath(req.parentPath))| == 0
       then FailedAs(before, after, result, effect, ParentFolderNotFound)
       else if |ParentMatches(before.projects[projectIndex], ParentPath(req.parentPath))| > 1
         then FailedAs(before, after, result, effect, ParentFolderAmbiguous)
         else ChildContract(req, before, after, result, effect, projectIndex))
  }
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effect: Effect) {
    Requires(req, before) && Frame(before, after) &&
    (if !ValidName(req.folderName)
     then FailedAs(before, after, result, effect, InvalidFolderName)
     else if before.dashboardRedirectsToLogin
       then FailedAs(before, after, result, effect, AuthenticationRequired)
       else if |ProjectMatches(before, req.projectName)| == 0
         then FailedAs(before, after, result, effect, ProjectNotFound)
         else if |ProjectMatches(before, req.projectName)| > 1
           then FailedAs(before, after, result, effect, ProjectNameAmbiguous)
           else exists i | 0 <= i < |before.projects| && i in ProjectMatches(before, req.projectName) ::
               ProjectContract(req, before, after, result, effect, i))
  }
}
