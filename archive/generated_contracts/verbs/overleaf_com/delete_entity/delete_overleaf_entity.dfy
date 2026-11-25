// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/overleaf_com/delete_entity/delete_overleaf_entity.py

module Contract_delete_overleaf_entity_e336b962 {

  // Domain snapshots and effects abstract Overleaf state, not Playwright or server internals.
  // Request.reqEntityPath is the canonical root-relative path used for lookup.
  datatype Request = DeleteRequest(reqProjectName: string, reqEntityPath: string)
  datatype DeleteResult = Report(resultProjectName: string, resultEntityPath: string, resultFileType: string, deleted: bool)
  datatype DeleteError = AuthenticationRequiredError | ProjectNotFoundError | ProjectNameAmbiguousError | EntityAmbiguousError | VerificationFailed | InteractionFailed
  datatype Outcome = Returned(report: DeleteResult) | Raised(errorKind: DeleteError)
  datatype TreeEntry = TreeItem(rowId: string, fileId: string, treePath: string, fileType: string, isFolder: bool)
  datatype OverleafProject = ProjectData(displayName: string, entries: set<TreeEntry>)
  datatype TrashItem = TrashRecord(trashProjectId: string, trashFileId: string)
  datatype State = Snapshot(accountId: string, browserOpen: bool, loginRedirect: bool, projects: map<string, OverleafProject>, recoverableTrash: set<TrashItem>)
  datatype Effect = NoDeletion | Removed(removedProjectId: string, removedRowId: string, removedFileId: string)

  ghost predicate Requires(r: Request, before: State) {
    before.browserOpen && r.reqEntityPath != ""
  }

  ghost predicate NoProject(s: State, name: string) {
    forall pid: string | pid in s.projects :: s.projects[pid].displayName != name
  }

  ghost predicate AmbiguousProject(s: State, name: string) {
    exists a: string, b: string :: a in s.projects && b in s.projects && a != b &&
                                   s.projects[a].displayName == name && s.projects[b].displayName == name
  }

  ghost predicate UniqueProject(s: State, name: string, pid: string) {
    pid in s.projects && s.projects[pid].displayName == name &&
    (forall other: string | other in s.projects && s.projects[other].displayName == name :: other == pid)
  }

  ghost predicate NoEntry(p: OverleafProject, path: string) {
    forall e: TreeEntry | e in p.entries :: e.treePath != path
  }

  ghost predicate AmbiguousEntry(p: OverleafProject, path: string) {
    exists a: TreeEntry, b: TreeEntry :: a in p.entries && b in p.entries &&
                                         a != b && a.treePath == path && b.treePath == path
  }

  ghost predicate UniqueEntry(p: OverleafProject, path: string, e: TreeEntry) {
    e in p.entries && e.treePath == path &&
    (forall other: TreeEntry | other in p.entries && other.treePath == path :: other == e)
  }

  ghost predicate InSubtree(path: string, root: string, folder: bool) {
    path == root || (folder && |path| >= |root| + 1 && path[..|root| + 1] == root + "/")
  }

  ghost function Survivors(p: OverleafProject, e: TreeEntry): set<TreeEntry> {
    set item: TreeEntry | item in p.entries && !InSubtree(item.treePath, e.treePath, e.isFolder) :: item
  }

  ghost predicate NoEffect(before: State, after: State, effect: Effect) {
    effect.NoDeletion? && after.projects == before.projects
  }

  ghost predicate DeleteTransition(r: Request, before: State, after: State, effect: Effect) {
    exists pid: string, e: TreeEntry ::
      UniqueProject(before, r.reqProjectName, pid) &&
      UniqueEntry(before.projects[pid], r.reqEntityPath, e) &&
      effect == Removed(pid, e.rowId, e.fileId) &&
      after.projects == before.projects[pid := ProjectData(
        before.projects[pid].displayName, Survivors(before.projects[pid], e))]
  }

  ghost predicate Contract(r: Request, before: State, after: State, outcome: Outcome, effect: Effect) {
    Requires(r, before) &&
    after.accountId == before.accountId &&
    after.browserOpen == before.browserOpen &&
    after.recoverableTrash == before.recoverableTrash &&
    (NoEffect(before, after, effect) || DeleteTransition(r, before, after, effect)) &&
    (if before.loginRedirect then
       outcome == Raised(AuthenticationRequiredError) && NoEffect(before, after, effect)
     else if NoProject(before, r.reqProjectName) then
       outcome == Raised(ProjectNotFoundError) && NoEffect(before, after, effect)
     else if AmbiguousProject(before, r.reqProjectName) then
       outcome == Raised(ProjectNameAmbiguousError) && NoEffect(before, after, effect)
     else
       exists pid: string :: UniqueProject(before, r.reqProjectName, pid) &&
                             (if NoEntry(before.projects[pid], r.reqEntityPath) then
                                outcome == Returned(Report(r.reqProjectName, r.reqEntityPath, "", false)) &&
                                NoEffect(before, after, effect)
                              else if AmbiguousEntry(before.projects[pid], r.reqEntityPath) then
                                outcome == Raised(EntityAmbiguousError) && NoEffect(before, after, effect)
                              else
                                exists e: TreeEntry :: UniqueEntry(before.projects[pid], r.reqEntityPath, e) &&
                                                       ((outcome == Returned(Report(r.reqProjectName, r.reqEntityPath, e.fileType, true)) &&
                                                         DeleteTransition(r, before, after, effect)) ||
                                                        (outcome.Raised? &&
                                                         (outcome.errorKind == VerificationFailed || outcome.errorKind == InteractionFailed)))))
  }
}
