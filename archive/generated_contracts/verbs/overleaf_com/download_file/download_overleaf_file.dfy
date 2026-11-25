// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/overleaf_com/download_file/download_overleaf_file.py

module Contract_download_overleaf_file_676c6694 {

  // Projects and file bytes are abstract domain state. Browser interaction is represented only by download events.
  datatype Entry = Entry(entryId: string, entryPath: string, leafName: string, isFolder: bool, bytes: seq<nat>)
  datatype Project = Project(projectId: string, visibleName: string, entries: seq<Entry>)
  datatype Request = Request(projectName: string, filePath: string, destinationFolder: string, filename: string)
  datatype DownloadError = AuthenticationRequired | ProjectNotFound | ProjectNameAmbiguous | FileNotFound | FilePathAmbiguous | NotADownloadableFile
  datatype Result = Downloaded(resultProject: string, resultFilePath: string, resultFolder: string, savedPath: string, fileName: string, downloaded: bool) | Failed(error: DownloadError)
  datatype DownloadEvent = DownloadEvent(sourceProjectId: string, sourceEntryId: string)
  datatype State = State(projects: seq<Project>, files: map<string, seq<nat>>, folders: set<string>, loginRedirect: bool, browserOpen: bool, separator: char)
  datatype Effects = Effects(downloads: seq<DownloadEvent>, writes: seq<string>, browserClosed: bool)

  ghost predicate AbsoluteFolder(s: string, sep: char) {
    (|s| > 0 && s[0] == sep) || (|s| >= 3 && s[1] == ':' && s[2] == sep)
  }
  ghost predicate Requires(r: Request, before: State) {
    |r.filePath| > 0 && r.filePath[0] != '/' && AbsoluteFolder(r.destinationFolder, before.separator)
  }
  ghost function ChosenName(r: Request, e: Entry): string {
    if r.filename == "" then e.leafName else r.filename
  }
  ghost predicate SafeLeafName(n: string) {
    |n| > 0 && n != "." && n != ".." &&
    (forall i: int | 0 <= i < |n| :: n[i] != '/' && n[i] != '\\')
  }
  ghost function TargetPath(r: Request, e: Entry, sep: char): string {
    if |r.destinationFolder| > 0 && r.destinationFolder[|r.destinationFolder| - 1] == sep
    then r.destinationFolder + ChosenName(r, e)
    else r.destinationFolder + [sep] + ChosenName(r, e)
  }
  ghost predicate AncestorFolder(a: string, b: string, sep: char) {
    |a| > 0 && |a| <= |b| && b[..|a|] == a &&
    (|a| == |b| || a[|a| - 1] == sep || b[|a|] == sep)
  }
  ghost predicate HasProject(s: State, name: string) {
    exists i: int | 0 <= i < |s.projects| :: s.projects[i].visibleName == name
  }
  ghost predicate TwoProjects(s: State, name: string) {
    exists i: int, j: int | 0 <= i < j < |s.projects| ::
      s.projects[i].visibleName == name && s.projects[j].visibleName == name
  }
  ghost predicate UniqueProject(s: State, name: string, i: int) {
    0 <= i < |s.projects| && s.projects[i].visibleName == name &&
    (forall k: int | 0 <= k < |s.projects| && s.projects[k].visibleName == name :: k == i)
  }
  ghost predicate HasEntry(p: Project, path: string) {
    exists j: int | 0 <= j < |p.entries| :: p.entries[j].entryPath == path
  }
  ghost predicate TwoEntries(p: Project, path: string) {
    exists j: int, k: int | 0 <= j < k < |p.entries| ::
      p.entries[j].entryPath == path && p.entries[k].entryPath == path
  }
  ghost predicate UniqueEntry(p: Project, path: string, j: int) {
    0 <= j < |p.entries| && p.entries[j].entryPath == path &&
    (forall k: int | 0 <= k < |p.entries| && p.entries[k].entryPath == path :: k == j)
  }
  ghost predicate ProjectAndBrowserFrame(before: State, after: State, fx: Effects) {
    after.projects == before.projects && after.separator == before.separator &&
    after.browserOpen == before.browserOpen && !fx.browserClosed
  }
  ghost predicate FailureFrame(before: State, after: State, fx: Effects) {
    after.files == before.files && after.folders == before.folders &&
    fx.writes == [] && fx.downloads == []
  }
  ghost predicate FailureReason(s: State, r: Request, err: DownloadError) {
    (err == AuthenticationRequired && s.loginRedirect) ||
    (err == ProjectNotFound && !s.loginRedirect && !HasProject(s, r.projectName)) ||
    (err == ProjectNameAmbiguous && !s.loginRedirect && TwoProjects(s, r.projectName)) ||
    (err == FileNotFound && !s.loginRedirect &&
     (exists i: int | UniqueProject(s, r.projectName, i) :: !HasEntry(s.projects[i], r.filePath))) ||
    (err == FilePathAmbiguous && !s.loginRedirect &&
     (exists i: int | UniqueProject(s, r.projectName, i) :: TwoEntries(s.projects[i], r.filePath))) ||
    (err == NotADownloadableFile && !s.loginRedirect &&
     (exists i: int | UniqueProject(s, r.projectName, i) ::
        exists j: int | UniqueEntry(s.projects[i], r.filePath, j) :: s.projects[i].entries[j].isFolder))
  }
  ghost predicate LocalSuccess(before: State, after: State, fx: Effects, r: Request, e: Entry) {
    var target := TargetPath(r, e, before.separator);
    SafeLeafName(ChosenName(r, e)) &&
    fx.writes == [target] && target in after.files && after.files[target] == e.bytes &&
    r.destinationFolder in after.folders &&
    (forall d: string | d in before.folders :: d in after.folders) &&
    (forall d: string | d in after.folders && d !in before.folders ::
       AncestorFolder(d, r.destinationFolder, before.separator)) &&
    (forall path: string | path != target ::
       (path in before.files <==> path in after.files) &&
       (path in before.files ==> before.files[path] == after.files[path]))
  }
  ghost predicate Successful(before: State, after: State, r: Request, result: Result, fx: Effects) {
    result.Downloaded? && !before.loginRedirect &&
    (exists i: int | UniqueProject(before, r.projectName, i) ::
       exists j: int | UniqueEntry(before.projects[i], r.filePath, j) ::
         var p := before.projects[i];
         var e := p.entries[j];
         !e.isFolder && fx.downloads == [DownloadEvent(p.projectId, e.entryId)] &&
         LocalSuccess(before, after, fx, r, e) &&
         result.resultProject == r.projectName && result.resultFilePath == r.filePath &&
         result.resultFolder == r.destinationFolder &&
         result.fileName == ChosenName(r, e) &&
         result.savedPath == TargetPath(r, e, before.separator) && result.downloaded)
  }
  ghost predicate Contract(r: Request, before: State, after: State, result: Result, fx: Effects) {
    Requires(r, before) && ProjectAndBrowserFrame(before, after, fx) &&
    (Successful(before, after, r, result, fx) ||
     (result.Failed? && FailureReason(before, r, result.error) && FailureFrame(before, after, fx)))
  }
}
