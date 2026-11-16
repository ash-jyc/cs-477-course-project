// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/overleaf_com/rename_entity/rename_overleaf_entity.py

module Contract_rename_overleaf_entity_461ea7ec {

  // Persistent project data and domain effects; browser interaction is abstracted.
  datatype Request = Request(projectName: string, entityPath: string, newName: string)
  datatype Result = Result(projectName: string, oldPath: string, newPath: string, fileType: string, fileId: string, renamed: bool)
  datatype ErrorKind = InvalidName | AuthenticationRequired | ProjectNotFound | ProjectNameAmbiguous | EntityNotFound | EntityAmbiguous | TargetNameExists | VerificationFailed
  datatype Outcome = Success(value: Result) | Failure(error: ErrorKind)
  datatype Entry = Entry(entryKey: string, fileId: string, parentPath: string, leaf: string, fileType: string, contents: seq<int>)
  datatype Project = Project(projectKey: string, visibleName: string, entries: seq<Entry>, settings: string)
  datatype State = State(projects: seq<Project>, accountData: string)
  datatype Context = Context(loginRedirect: bool)
  datatype Effect = RenameEntry(projectKey: string, entryKey: string, fromPath: string, toPath: string) | MoveEntry | DeleteEntry | Upload | Download | EditContents | ChangeSettings | RenameProject | CloseBrowser

  ghost function EntryPath(e: Entry): string { if e.parentPath == "" then e.leaf else e.parentPath + "/" + e.leaf }
  ghost function NewPath(e: Entry, r: Request): string { if e.parentPath == "" then r.newName else e.parentPath + "/" + r.newName }
  ghost predicate ValidLeaf(s: string) { s != "" && forall i | 0 <= i < |s| :: s[i] != '/' && s[i] != '\\' }
  ghost predicate ValidRequest(r: Request) { r.entityPath != "" && ValidLeaf(r.newName) }
  ghost function ProjectMatches(s: State, r: Request): set<int> { set i | 0 <= i < |s.projects| && s.projects[i].visibleName == r.projectName :: i }
  ghost function EntryMatches(p: Project, r: Request): set<int> { set j | 0 <= j < |p.entries| && EntryPath(p.entries[j]) == r.entityPath :: j }
  ghost predicate SiblingCollision(p: Project, e: Entry, r: Request) { exists x | x in p.entries && x.entryKey != e.entryKey :: x.parentPath == e.parentPath && x.leaf == r.newName }
  ghost predicate WellFormed(s: State) {
    (forall i, j | 0 <= i < |s.projects| && 0 <= j < |s.projects| && i != j :: s.projects[i].projectKey != s.projects[j].projectKey) &&
    (forall i | 0 <= i < |s.projects| ::
       forall j, k | 0 <= j < |s.projects[i].entries| && 0 <= k < |s.projects[i].entries| && j != k ::
         s.projects[i].entries[j].entryKey != s.projects[i].entries[k].entryKey)
  }
  ghost predicate Requires(r: Request, before: State, ctx: Context) { WellFormed(before) }
  ghost predicate NoChange(before: State, after: State, fx: seq<Effect>) { after == before && fx == [] }
  ghost predicate AllowedEffects(fx: seq<Effect>) { forall i | 0 <= i < |fx| :: fx[i].RenameEntry? }

  // The stable entry key binds the returned observed ID to the affected resource.
  ghost predicate RenameState(before: State, after: State, p: Project, e: Entry, r: Request, postId: string) {
    after.accountData == before.accountData && |after.projects| == |before.projects| &&
    (forall i | 0 <= i < |before.projects| && i < |after.projects| ::
       if before.projects[i].projectKey != p.projectKey then after.projects[i] == before.projects[i]
       else after.projects[i].projectKey == p.projectKey &&
            after.projects[i].visibleName == p.visibleName &&
            after.projects[i].settings == p.settings &&
            |after.projects[i].entries| == |before.projects[i].entries| &&
            (forall j | 0 <= j < |before.projects[i].entries| && j < |after.projects[i].entries| ::
               if before.projects[i].entries[j].entryKey != e.entryKey then
                 after.projects[i].entries[j] == before.projects[i].entries[j]
               else after.projects[i].entries[j] ==
                    Entry(e.entryKey, postId, e.parentPath, r.newName, e.fileType, e.contents)))
  }
  ghost predicate RenameAttempt(r: Request, before: State, after: State, p: Project, e: Entry, out: Outcome, fx: seq<Effect>) {
    (exists postId: string ::
       fx == [RenameEntry(p.projectKey, e.entryKey, EntryPath(e), NewPath(e, r))] &&
       RenameState(before, after, p, e, r, postId) &&
       (out == Success(Result(r.projectName, r.entityPath, NewPath(e, r), e.fileType, postId, true)) ||
        out == Failure(VerificationFailed))) ||
    (out == Failure(VerificationFailed) && NoChange(before, after, fx))
  }
  ghost predicate EntryCase(r: Request, before: State, after: State, p: Project, out: Outcome, fx: seq<Effect>) {
    if |EntryMatches(p, r)| == 0 then out == Failure(EntityNotFound) && NoChange(before, after, fx)
    else if |EntryMatches(p, r)| > 1 then out == Failure(EntityAmbiguous) && NoChange(before, after, fx)
    else forall e | e in p.entries && EntryPath(e) == r.entityPath ::
           if e.leaf == r.newName then
             out == Success(Result(r.projectName, r.entityPath, r.entityPath, e.fileType, e.fileId, false)) && NoChange(before, after, fx)
           else if SiblingCollision(p, e, r) then out == Failure(TargetNameExists) && NoChange(before, after, fx)
           else RenameAttempt(r, before, after, p, e, out, fx)
  }
  ghost predicate ProjectCase(r: Request, before: State, after: State, out: Outcome, fx: seq<Effect>) {
    if |ProjectMatches(before, r)| == 0 then out == Failure(ProjectNotFound) && NoChange(before, after, fx)
    else if |ProjectMatches(before, r)| > 1 then out == Failure(ProjectNameAmbiguous) && NoChange(before, after, fx)
    else forall p | p in before.projects && p.visibleName == r.projectName :: EntryCase(r, before, after, p, out, fx)
  }
  ghost predicate Contract(r: Request, before: State, after: State, ctx: Context, out: Outcome, fx: seq<Effect>) {
    Requires(r, before, ctx) && AllowedEffects(fx) &&
    (if !ValidRequest(r) then out == Failure(InvalidName) && NoChange(before, after, fx)
     else if ctx.loginRedirect then out == Failure(AuthenticationRequired) && NoChange(before, after, fx)
     else ProjectCase(r, before, after, out, fx))
  }
}
