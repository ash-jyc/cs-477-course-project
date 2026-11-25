// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/overleaf_com/read_project_source_file/overleaf_read_project_source_file.py

module Contract_overleaf_read_project_source_file_68f1fc42 {

  // Snapshot and trace model observable Overleaf resources and navigation, not browser internals.
  datatype Request = ReadRequest(reqProjectName: string, reqFilePath: string, reqMaxChars: int)
  datatype Result = ReadResult(resProjectName: string, resFilePath: string, resContent: string, resCharCount: int, resTruncated: bool)
  datatype Outcome = Ok(okValue: Result) | InvalidMaxChars | AuthenticationRequired | ProjectNotFound | ProjectNameAmbiguous | FileNotFoundInProject | FilePathAmbiguous | OperationalFailure
  datatype Project = ProjectRecord(projId: string, projName: string, projAccountId: string)
  datatype SourceFile = FileRecord(fileId: string, fileProjectId: string, filePathText: string, fileSource: string)
  datatype State = Snapshot(stAccountId: string, stProjects: seq<Project>, stFiles: seq<SourceFile>, stSettings: map<string, string>)
  datatype MaybeId = NoId | Id(idValue: string)
  datatype Write = Typed | Formatted | Uploaded | Renamed | Moved | Deleted | Recompiled | ChangedSetting | OtherMutation
  datatype Effects = Trace(efAccountId: string, efOpenedDashboard: bool, efLoadedDashboard: bool, efLoginRedirect: bool, efOpenedProject: MaybeId, efOpenedFile: MaybeId, efReadDocument: bool, efDocumentText: string, efWrites: seq<Write>)

  ghost function DefaultMaxChars(): int { 50000 }

  ghost predicate Requires(r: Request, s: State) {
    (forall i, j | 0 <= i && i < j && j < |s.stProjects| :: s.stProjects[i].projId != s.stProjects[j].projId) &&
    (forall i, j | 0 <= i && i < j && j < |s.stFiles| :: s.stFiles[i].fileId != s.stFiles[j].fileId) &&
    (forall i | 0 <= i < |s.stFiles| ::
       exists j | 0 <= j < |s.stProjects| :: s.stFiles[i].fileProjectId == s.stProjects[j].projId)
  }

  ghost function ProjectMatches(r: Request, s: State): set<int> {
    set i | 0 <= i < |s.stProjects| && s.stProjects[i].projAccountId == s.stAccountId &&
            s.stProjects[i].projName == r.reqProjectName :: i
  }

  ghost function FileMatches(r: Request, s: State, projectId: string): set<int> {
    set i | 0 <= i < |s.stFiles| && s.stFiles[i].fileProjectId == projectId &&
            s.stFiles[i].filePathText == r.reqFilePath :: i
  }

  ghost function Limited(src: string, limit: int): string {
    if limit <= 0 then "" else if |src| <= limit then src else src[..limit]
  }

  ghost predicate ObservedDocument(e: Effects, f: SourceFile) {
    e.efReadDocument && e.efDocumentText == f.fileSource
  }

  ghost predicate NoFileAction(e: Effects) {
    e.efOpenedFile.NoId? && !e.efReadDocument
  }

  ghost predicate ResourceFrame(before: State, after: State, e: Effects) {
    e.efAccountId == before.stAccountId && after == before && |e.efWrites| == 0
  }

  ghost predicate FileBranch(r: Request, s: State, pi: int, o: Outcome, e: Effects)
    requires 0 <= pi < |s.stProjects|
  {
    e.efOpenedProject == Id(s.stProjects[pi].projId) &&
    (if |FileMatches(r, s, s.stProjects[pi].projId)| == 0 then
       o.FileNotFoundInProject? && NoFileAction(e)
     else if |FileMatches(r, s, s.stProjects[pi].projId)| > 1 then
       o.FilePathAmbiguous? && NoFileAction(e)
     else
       forall fi | 0 <= fi < |s.stFiles| && fi in FileMatches(r, s, s.stProjects[pi].projId) ::
         (if e.efOpenedFile != Id(s.stFiles[fi].fileId) || !e.efReadDocument then
            o.OperationalFailure? && !e.efReadDocument
          else
            ObservedDocument(e, s.stFiles[fi]) &&
            o == Ok(ReadResult(r.reqProjectName, r.reqFilePath,
                               Limited(s.stFiles[fi].fileSource, r.reqMaxChars),
                               |s.stFiles[fi].fileSource|,
                               |s.stFiles[fi].fileSource| > r.reqMaxChars))))
  }

  ghost predicate ProjectBranch(r: Request, s: State, o: Outcome, e: Effects) {
    if |ProjectMatches(r, s)| == 0 then
      o.ProjectNotFound? && e.efOpenedProject.NoId? && NoFileAction(e)
    else if |ProjectMatches(r, s)| > 1 then
      o.ProjectNameAmbiguous? && e.efOpenedProject.NoId? && NoFileAction(e)
    else
      forall pi | 0 <= pi < |s.stProjects| && pi in ProjectMatches(r, s) ::
        (if e.efOpenedProject != Id(s.stProjects[pi].projId) then
           o.OperationalFailure? && NoFileAction(e)
         else FileBranch(r, s, pi, o, e))
  }

  ghost predicate Contract(r: Request, before: State, after: State, o: Outcome, e: Effects) {
    Requires(r, before) && ResourceFrame(before, after, e) &&
    (if r.reqMaxChars <= 0 then
       o.InvalidMaxChars? && !e.efOpenedDashboard && e.efOpenedProject.NoId? && NoFileAction(e)
     else if !e.efOpenedDashboard then
       o.OperationalFailure? && e.efOpenedProject.NoId? && NoFileAction(e)
     else if e.efLoginRedirect then
       o.AuthenticationRequired? && e.efOpenedProject.NoId? && NoFileAction(e)
     else if !e.efLoadedDashboard then
       o.OperationalFailure? && e.efOpenedProject.NoId? && NoFileAction(e)
     else ProjectBranch(r, before, o, e))
  }
}
