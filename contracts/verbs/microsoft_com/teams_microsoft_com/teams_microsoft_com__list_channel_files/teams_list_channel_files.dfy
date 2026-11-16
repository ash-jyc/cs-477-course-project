// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/teams_microsoft_com/teams_microsoft_com__list_channel_files/teams_list_channel_files.py

module Contract_teams_list_channel_files_2b7bf6fe {

  // Abstract rows describe the channel grid after DOM extraction; browser parsing and bounded capture are outside this model.
  datatype Request = Request(channelUrl: string, maxResults: int)
  datatype ChannelId = ChannelId(tenantId: string, groupId: string, threadId: string)
  datatype GridRow = GridRow(selectionIndex: int, gridPosition: int, nameTitle: string, heroText: string, cellText: string, iconFolder: bool, iconExtension: string, trailingExtension: string, modifiedText: string, hasEditorPill: bool, editorText: string, editorAriaName: string, plainEditorText: string, sizeText: string, sizeIsItemCount: bool)
  datatype TeamsChannelFile = TeamsChannelFile(name: string, itemType: string, fileType: string, modifiedAt: string, modifiedBy: string, size: string)
  datatype Result = Listed(echoUrl: string, files: seq<TeamsChannelFile>, totalReturned: int, truncated: bool) | InvalidMax | InvalidUrl | TabTimeout | OtherFailure
  datatype ReadStatus = Populated | EmptyFolder | FrameMissing | GridMissing | GridNotReady | TabMissing | NavigationFailed | UnexpectedFailure
  datatype BrowserAction = Navigate | TabClick | Scroll | DismissDialog | OpenItem | PreviewItem | DownloadItem | RenameItem | DeleteItem | ShareItem | UploadItem | ModifyItem | OpenProfile | ChangeLayout | ChangeSort | ChangeFilter | ChangeView | NewTab | CloseBrowser
  datatype BrowserState = BrowserState(channelAt: map<string, ChannelId>, gridAt: map<ChannelId, seq<GridRow>>, signedIn: bool, tabCount: nat, browserOpen: bool, sortAt: map<ChannelId, string>, filterAt: map<ChannelId, string>, viewAt: map<ChannelId, string>, layoutAt: map<ChannelId, string>)
  datatype Effects = Effects(status: ReadStatus, actions: set<BrowserAction>, initialTarget: string, clickedChannel: ChannelId)

  ghost predicate Starts(s: string, prefix: string) { |s| >= |prefix| && s[..|prefix|] == prefix }
  ghost function Normalize(s: string): string {
    if Starts(s, "https://teams.microsoft.com/l/channel/") then "https://teams.cloud.microsoft/v2/#/l/channel/" + s[|"https://teams.microsoft.com/l/channel/"|..]
    else if Starts(s, "https://teams.cloud.microsoft/l/channel/") then "https://teams.cloud.microsoft/v2/#/l/channel/" + s[|"https://teams.cloud.microsoft/l/channel/"|..]
    else if Starts(s, "http://teams.microsoft.com/l/channel/") then "https://teams.cloud.microsoft/v2/#/l/channel/" + s[|"http://teams.microsoft.com/l/channel/"|..]
    else s
  }
  // ASCII whitespace approximates Python strip for validation.
  ghost predicate Blank(s: string) { forall i | 0 <= i < |s| :: s[i] == ' ' || s[i] == '\t' || s[i] == '\n' || s[i] == '\r' }
  ghost function NameOf(row: GridRow): string { if row.nameTitle != "" then row.nameTitle else if row.heroText != "" then row.heroText else row.cellText }
  ghost function KindOf(row: GridRow): string { if row.iconFolder || row.sizeIsItemCount then "folder" else "file" }
  ghost function ExtensionOf(row: GridRow): string { if KindOf(row) == "folder" then "" else if row.iconExtension != "" then row.iconExtension else row.trailingExtension }
  ghost function EditorOf(row: GridRow): string { if row.hasEditorPill then (if row.editorText != "" then row.editorText else row.editorAriaName) else row.plainEditorText }
  ghost function Project(row: GridRow): TeamsChannelFile { TeamsChannelFile(NameOf(row), KindOf(row), ExtensionOf(row), row.modifiedText, EditorOf(row), if KindOf(row) == "folder" then "" else row.sizeText) }

  ghost predicate GoodGrid(rows: seq<GridRow>) {
    (forall i | 0 <= i < |rows| :: rows[i].selectionIndex >= 0 && rows[i].gridPosition >= 1 && NameOf(rows[i]) != "") &&
    (forall i, j | 0 <= i < |rows| && 0 <= j < |rows| && i < j ::
       rows[i].selectionIndex != rows[j].selectionIndex &&
       (rows[i].gridPosition < rows[j].gridPosition ||
        (rows[i].gridPosition == rows[j].gridPosition && rows[i].selectionIndex < rows[j].selectionIndex)))
  }
  ghost predicate Requires(req: Request, before: BrowserState) { before.browserOpen && before.signedIn }
  ghost predicate Frame(before: BrowserState, after: BrowserState, eff: Effects) {
    after.channelAt == before.channelAt && after.gridAt == before.gridAt &&
    after.signedIn == before.signedIn && after.tabCount == before.tabCount &&
    after.browserOpen == before.browserOpen && after.sortAt == before.sortAt &&
    after.filterAt == before.filterAt && after.viewAt == before.viewAt &&
    after.layoutAt == before.layoutAt &&
    eff.actions <= {Navigate, TabClick, Scroll, DismissDialog}
  }
  ghost predicate EmptyResult(req: Request, res: Result) {
    res.Listed? && res.echoUrl == req.channelUrl && res.files == [] &&
    res.totalReturned == 0 && !res.truncated
  }
  ghost predicate MatchesGrid(req: Request, before: BrowserState, res: Result) {
    req.channelUrl in before.channelAt &&
    before.channelAt[req.channelUrl] in before.gridAt &&
    GoodGrid(before.gridAt[before.channelAt[req.channelUrl]]) &&
    |before.gridAt[before.channelAt[req.channelUrl]]| > 0 &&
    res.Listed? && res.echoUrl == req.channelUrl &&
    |res.files| == (if req.maxResults < |before.gridAt[before.channelAt[req.channelUrl]]| then req.maxResults else |before.gridAt[before.channelAt[req.channelUrl]]|) &&
    |res.files| <= |before.gridAt[before.channelAt[req.channelUrl]]| &&
    res.totalReturned == |res.files| &&
    res.truncated == (|before.gridAt[before.channelAt[req.channelUrl]]| > req.maxResults) &&
    (forall i | 0 <= i < |res.files| && i < |before.gridAt[before.channelAt[req.channelUrl]]| ::
       res.files[i] == Project(before.gridAt[before.channelAt[req.channelUrl]][i]))
  }
  // Status records the observed UI stage; it is not a field of the Python result.
  ghost predicate Contract(req: Request, before: BrowserState, after: BrowserState, res: Result, eff: Effects) {
    Requires(req, before) && Frame(before, after, eff) &&
    (if req.maxResults <= 0 then res.InvalidMax? && eff.actions == {}
     else if Blank(req.channelUrl) then res.InvalidUrl? && eff.actions == {}
     else eff.initialTarget == Normalize(req.channelUrl) && Navigate in eff.actions &&
          (if eff.status == NavigationFailed || eff.status == UnexpectedFailure then res.OtherFailure?
           else if eff.status == TabMissing then res.TabTimeout?
           else TabClick in eff.actions && req.channelUrl in before.channelAt &&
                eff.clickedChannel == before.channelAt[req.channelUrl] &&
                (if eff.status == Populated then MatchesGrid(req, before, res)
                 else EmptyResult(req, res))))
  }
}
