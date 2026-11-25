// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/overleaf_com/upload_file/upload_overleaf_file.py

module Contract_upload_overleaf_file_685c3889 {

  // Project IDs key the live projects; paths key files within each project. UI actions are abstracted.
  datatype Request = Request(projectName: string, localFilePath: string, parentPath: string)
  datatype LocalFile = LocalFile(baseName: string, fileBytes: seq<int>)
  datatype FileEntry = FileEntry(fileId: string, storedBytes: seq<int>)
  datatype Folder = Folder(folderId: string, folderPath: string)
  datatype Project = Project(visibleName: string, folders: seq<Folder>, files: map<string, FileEntry>)
  datatype State = State(projects: map<string, Project>, localFiles: map<string, LocalFile>, absolutePaths: set<string>, loginRedirect: bool)
  datatype UploadError = LocalFileNotFound | AuthenticationRequired | ProjectNotFound | ProjectNameAmbiguous | ParentFolderNotFound | ParentFolderAmbiguous | UploadVerifyFailed
  datatype Result = Success(returnProjectName: string, returnParentPath: string, returnUploadedName: string, returnUploadedPath: string, returnFileId: string, returnOverwrote: bool) | Failure(errorKind: UploadError)
  datatype Effect = NoUpload | UploadAction(effectProjectId: string, effectParentPath: string, effectFolderId: string, effectPath: string, effectLocalPath: string)

  ghost function Parent(r: Request): string { if r.parentPath == "/" then "" else r.parentPath }
  ghost function Target(r: Request, f: LocalFile): string {
    if Parent(r) == "" then f.baseName else Parent(r) + "/" + f.baseName
  }
  ghost predicate Requires(r: Request, b: State) {
    r.localFilePath in b.absolutePaths &&
    (r.localFilePath in b.localFiles ==> b.localFiles[r.localFilePath].baseName != "")
  }
  ghost function ProjectMatches(r: Request, b: State): set<string> {
    set pid | pid in b.projects && b.projects[pid].visibleName == r.projectName :: pid
  }
  ghost function FolderMatches(p: Project, parent: string): set<int> {
    set i | 0 <= i < |p.folders| && p.folders[i].folderPath == parent :: i
  }
  ghost predicate UniqueProject(r: Request, b: State, pid: string) {
    pid in ProjectMatches(r, b) && |ProjectMatches(r, b)| == 1
  }
  ghost predicate Ready(r: Request, b: State, pid: string) {
    pid in b.projects && r.localFilePath in b.localFiles && !b.loginRedirect &&
    UniqueProject(r, b, pid) &&
    (Parent(r) == "" || |FolderMatches(b.projects[pid], Parent(r))| == 1)
  }
  ghost predicate SameExceptAt(x: map<string, FileEntry>, y: map<string, FileEntry>, target: string) {
    (target in x ==> target in y) &&
    (forall path | path in x || path in y ::
       path == target || ((path in x <==> path in y) &&
                          (path in x && path in y ==> x[path] == y[path])))
  }
  ghost predicate Frame(b: State, a: State, e: Effect) {
    a.localFiles == b.localFiles && a.absolutePaths == b.absolutePaths &&
    (if e.NoUpload? then a.projects == b.projects else
     e.UploadAction? && e.effectProjectId in b.projects &&
     (forall pid :: pid in b.projects <==> pid in a.projects) &&
     (forall pid | pid in b.projects && pid in a.projects ::
        a.projects[pid].visibleName == b.projects[pid].visibleName &&
        a.projects[pid].folders == b.projects[pid].folders &&
        (if pid == e.effectProjectId then
           SameExceptAt(b.projects[pid].files, a.projects[pid].files, e.effectPath)
         else a.projects[pid].files == b.projects[pid].files)))
  }
  ghost predicate NoUploadChange(b: State, a: State, e: Effect) {
    e.NoUpload? && a.projects == b.projects
  }
  ghost predicate ScopedUpload(r: Request, b: State, pid: string, e: Effect) {
    e.UploadAction? && pid in b.projects && r.localFilePath in b.localFiles &&
    e.effectProjectId == pid && e.effectParentPath == Parent(r) &&
    e.effectLocalPath == r.localFilePath &&
    e.effectPath == Target(r, b.localFiles[r.localFilePath]) &&
    (if Parent(r) == "" then e.effectFolderId == "" else
     exists i :: 0 <= i < |b.projects[pid].folders| &&
                 b.projects[pid].folders[i].folderPath == Parent(r) &&
                 e.effectFolderId == b.projects[pid].folders[i].folderId)
  }
  ghost predicate PreUploadFailure(r: Request, b: State, a: State, result: Result, e: Effect) {
    NoUploadChange(b, a, e) && result.Failure? && (
      (r.localFilePath !in b.localFiles && result.errorKind == LocalFileNotFound) ||
      (r.localFilePath in b.localFiles && b.loginRedirect && result.errorKind == AuthenticationRequired) ||
      (r.localFilePath in b.localFiles && !b.loginRedirect &&
       |ProjectMatches(r, b)| == 0 && result.errorKind == ProjectNotFound) ||
      (r.localFilePath in b.localFiles && !b.loginRedirect &&
       |ProjectMatches(r, b)| > 1 && result.errorKind == ProjectNameAmbiguous) ||
      (exists pid :: pid in b.projects && r.localFilePath in b.localFiles &&
                     !b.loginRedirect && UniqueProject(r, b, pid) && Parent(r) != "" &&
                     ((|FolderMatches(b.projects[pid], Parent(r))| == 0 && result.errorKind == ParentFolderNotFound) ||
                      (|FolderMatches(b.projects[pid], Parent(r))| > 1 && result.errorKind == ParentFolderAmbiguous))))
  }
  ghost predicate SuccessfulUpload(r: Request, b: State, a: State, pid: string, result: Result) {
    result.Success? && pid in b.projects && pid in a.projects &&
    r.localFilePath in b.localFiles &&
    result.returnProjectName == b.projects[pid].visibleName &&
    result.returnParentPath == Parent(r) &&
    result.returnUploadedName == b.localFiles[r.localFilePath].baseName &&
    result.returnUploadedPath == Target(r, b.localFiles[r.localFilePath]) &&
    result.returnFileId != "" &&
    result.returnOverwrote == (Target(r, b.localFiles[r.localFilePath]) in b.projects[pid].files) &&
    (Target(r, b.localFiles[r.localFilePath]) in b.projects[pid].files ==>
       result.returnFileId != b.projects[pid].files[Target(r, b.localFiles[r.localFilePath])].fileId) &&
    a.projects[pid].files == b.projects[pid].files[
    Target(r, b.localFiles[r.localFilePath]) :=
    FileEntry(result.returnFileId, b.localFiles[r.localFilePath].fileBytes)]
  }
  // Conditional on Requires. Verification failure can follow a scoped upload attempt.
  ghost predicate Contract(r: Request, b: State, a: State, result: Result, e: Effect) {
    Requires(r, b) && Frame(b, a, e) &&
    (PreUploadFailure(r, b, a, result, e) ||
     (exists pid :: pid in b.projects && Ready(r, b, pid) &&
                    ScopedUpload(r, b, pid, e) &&
                    (SuccessfulUpload(r, b, a, pid, result) ||
                     (result.Failure? && result.errorKind == UploadVerifyFailed))))
  }
}
