// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/overleaf_com/list_folder/list_overleaf_folder.py

module Contract_list_overleaf_folder_7667aac1 {

  // Project records are abstract snapshots of the rendered dashboard and tree; browser timing is outside this model.
  datatype Request = ListRequest(projectName: string, folderPath: string, maxFiles: int)
  datatype Entry = FolderEntry(name: string, path: string, fileType: string, fileId: string)
  datatype Listing = FolderListing(projectName: string, folderPath: string, entries: seq<Entry>, totalFound: int, truncated: bool)
  datatype ErrorKind = InvalidLimit | AuthRequired | ProjectMissing | ProjectAmbiguous | FolderMissing | FolderAmbiguous
  datatype Result = Listed(value: Listing) | Rejected(error: ErrorKind)
  datatype Node = TreeNode(nodeId: string, parentId: string, name: string, path: string, fileType: string, fileId: string)
  datatype Project = ProjectRecord(projectId: string, visibleName: string, nodes: seq<Node>)
  datatype FolderKey = ExpandedFolder(projectId: string, nodeId: string)
  datatype State = Snapshot(projects: seq<Project>, expanded: set<FolderKey>, loginRedirect: bool)
  datatype Destination = Dashboard | Editor(projectId: string)
  datatype DomainEffect = CreateNode | RenameNode | MoveNode | DeleteNode | UploadNode | DownloadNode | EditSource | ChangeSetting
  datatype Effects = ObservedEffects(navigation: seq<Destination>, clicks: set<FolderKey>, operations: seq<DomainEffect>, rounds: nat)

  // Inference: non-root request paths are canonical. The implementation accepts further spellings.
  ghost predicate CanonicalPath(s: string) {
    s == "" || s == "/" ||
    (|s| > 0 && s[0] != '/' && s[|s|-1] != '/' &&
     s[0] != ' ' && s[|s|-1] != ' ' &&
     (forall i | 0 <= i < |s| :: s[i] != '\\' && s[i] != '\t' && s[i] != '\n' && s[i] != '\r') &&
     (forall i | 0 <= i < |s|-1 :: !(s[i] == '/' && s[i+1] == '/')))
  }
  ghost function NormalPath(s: string): string { if s == "/" then "" else s }

  ghost predicate ValidProject(p: Project) {
    p.projectId != "" &&
    (forall i | 0 <= i < |p.nodes| ::
       p.nodes[i].nodeId != "" &&
       ((p.nodes[i].parentId == "" && p.nodes[i].path == p.nodes[i].name) ||
        (exists j | 0 <= j < i ::
           p.nodes[j].nodeId == p.nodes[i].parentId &&
           p.nodes[j].fileType == "folder" &&
           p.nodes[i].path == p.nodes[j].path + "/" + p.nodes[i].name))) &&
    (forall i, j | 0 <= i < j < |p.nodes| :: p.nodes[i].nodeId != p.nodes[j].nodeId)
  }
  ghost predicate Requires(r: Request, b: State) {
    CanonicalPath(r.folderPath) &&
    (forall i | 0 <= i < |b.projects| :: ValidProject(b.projects[i])) &&
    (forall i, j | 0 <= i < j < |b.projects| :: b.projects[i].projectId != b.projects[j].projectId)
  }

  ghost function ProjectMatches(b: State, r: Request): set<int> {
    set i | 0 <= i < |b.projects| && b.projects[i].visibleName == r.projectName :: i
  }
  ghost function FolderMatches(p: Project, folderPath: string): set<int> {
    set i | 0 <= i < |p.nodes| && p.nodes[i].path == folderPath && p.nodes[i].fileType == "folder" :: i
  }
  ghost function DirectCount(p: Project, parentId: string): int {
    |(set i | 0 <= i < |p.nodes| && p.nodes[i].parentId == parentId :: i)|
  }
  ghost function Rank(p: Project, parentId: string, index: int): int {
    |(set j | 0 <= j < index && j < |p.nodes| && p.nodes[j].parentId == parentId :: j)|
  }
  ghost function AsEntry(n: Node): Entry { FolderEntry(n.name, n.path, n.fileType, n.fileId) }

  ghost predicate ExactListing(r: Request, p: Project, folderPath: string, parentId: string, v: Listing) {
    v.projectName == r.projectName && v.folderPath == folderPath &&
    v.totalFound == DirectCount(p, parentId) &&
    v.truncated == (v.totalFound > r.maxFiles) &&
    |v.entries| == (if v.totalFound > r.maxFiles then r.maxFiles else v.totalFound) &&
    (forall i | 0 <= i < |p.nodes| && p.nodes[i].parentId == parentId && Rank(p, parentId, i) < |v.entries| ::
       v.entries[Rank(p, parentId, i)] == AsEntry(p.nodes[i]))
  }
  ghost predicate ClicksInProject(b: State, p: Project, e: Effects) {
    forall k | k in e.clicks ::
      k.projectId == p.projectId && k !in b.expanded &&
      (exists i | 0 <= i < |p.nodes| :: p.nodes[i].nodeId == k.nodeId && p.nodes[i].fileType == "folder")
  }
  ghost predicate ProjectOutcome(r: Request, b: State, p: Project, x: Result, e: Effects) {
    e.navigation == [Dashboard, Editor(p.projectId)] &&
    1 <= e.rounds <= 20 && ClicksInProject(b, p, e) &&
    (if NormalPath(r.folderPath) == "" then
       x.Listed? && ExactListing(r, p, "", "", x.value)
     else if |FolderMatches(p, NormalPath(r.folderPath))| == 0 then
       x == Rejected(FolderMissing)
     else if |FolderMatches(p, NormalPath(r.folderPath))| > 1 then
       x == Rejected(FolderAmbiguous)
     else
       (exists i | 0 <= i < |p.nodes| && i in FolderMatches(p, NormalPath(r.folderPath)) ::
          x.Listed? && ExactListing(r, p, NormalPath(r.folderPath), p.nodes[i].nodeId, x.value)))
  }

  ghost predicate Contract(r: Request, b: State, a: State, x: Result, e: Effects) {
    Requires(r, b) &&
    a.projects == b.projects && a.loginRedirect == b.loginRedirect &&
    a.expanded == b.expanded + e.clicks && e.operations == [] &&
    (if r.maxFiles <= 0 then
       x == Rejected(InvalidLimit) && e.navigation == [] && e.clicks == {} && e.rounds == 0
     else if b.loginRedirect then
       x == Rejected(AuthRequired) && e.navigation == [Dashboard] && e.clicks == {} && e.rounds == 0
     else if |ProjectMatches(b, r)| == 0 then
       x == Rejected(ProjectMissing) && e.navigation == [Dashboard] && e.clicks == {} && e.rounds == 0
     else if |ProjectMatches(b, r)| > 1 then
       x == Rejected(ProjectAmbiguous) && e.navigation == [Dashboard] && e.clicks == {} && e.rounds == 0
     else
       (exists i | 0 <= i < |b.projects| && i in ProjectMatches(b, r) ::
          ProjectOutcome(r, b, b.projects[i], x, e)))
  }
}
