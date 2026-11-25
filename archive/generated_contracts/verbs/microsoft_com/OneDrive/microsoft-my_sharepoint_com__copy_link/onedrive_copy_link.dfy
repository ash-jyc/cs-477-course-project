// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/OneDrive/microsoft-my_sharepoint_com__copy_link/onedrive_copy_link.py

module Contract_onedrive_copy_link_85817939 {

  // Abstract folder, sharing, clipboard, and visible dialog effects; browser mechanics remain outside this model.
  datatype FolderChoice = DefaultFolder | FolderUrl(folderUrl: string)
  datatype Request = Request(fileName: string, copy: bool, folder: FolderChoice)
  datatype Result = Result(fileName: string, found: bool, link: string, copied: bool)
  datatype FileItem = FileItem(itemId: string, displayName: string)
  datatype Folder = Folder(accountId: string, items: map<string, FileItem>)
  datatype ShareInfo = ShareInfo(url: string, permissionScope: string, recipients: set<string>)
  datatype State = State(accountId: string, folders: map<string, Folder>, sharing: map<string, ShareInfo>, clipboard: string, sentEmails: seq<string>)
  datatype MaybeItem = NoItem | Selected(selectedId: string)
  datatype MaybeText = NoText | TextValue(value: string)
  datatype Event = RightClick(clickId: string) | MenuCopyLink(menuId: string) | DialogOpened(openId: string, mode: string, itemName: string) | DialogCopyLink(copyId: string) | ClipboardRead(readValue: MaybeText) | RestoreClipboard(restoredValue: string) | DialogClosed(closeId: string)
  datatype Effect = Effect(windows: seq<seq<string>>, reachedBottom: bool, actedItem: MaybeItem, observed: MaybeText, events: seq<Event>)
  ghost function Origin(): string { "https://microsoft-my.sharepoint.com" }
  ghost function MyFiles(): string { "https://microsoft-my.sharepoint.com/my" }
  ghost function TargetUrl(r: Request): string { if r.folder.FolderUrl? then r.folder.folderUrl else MyFiles() }
  ghost predicate OneDriveUrl(u: string) { u == Origin() || (|u| > |Origin()| && u[..|Origin()|] == Origin() && u[|Origin()|] == '/') }
  ghost predicate Requires(r: Request, s: State) {
    r.fileName != "" && OneDriveUrl(TargetUrl(r)) && TargetUrl(r) in s.folders && s.folders[TargetUrl(r)].accountId == s.accountId
  }
  ghost predicate SearchValid(f: Folder, e: Effect) {
    1 <= |e.windows| <= 13 &&
    (forall wi | 0 <= wi < |e.windows| ::
       forall ri | 0 <= ri < |e.windows[wi]| :: e.windows[wi][ri] in f.items)
  }
  ghost predicate Located(f: Folder, name: string, e: Effect) {
    exists wi: int, ri: int :: 0 <= wi < |e.windows| && 0 <= ri < |e.windows[wi]| &&
                               e.windows[wi][ri] in f.items && f.items[e.windows[wi][ri]].displayName == name
  }
  ghost predicate SelectedMatch(f: Folder, name: string, e: Effect, id: string) {
    exists wi: int, ri: int :: 0 <= wi < |e.windows| && 0 <= ri < |e.windows[wi]| &&
                               e.windows[wi][ri] == id && id in f.items && f.items[id].displayName == name
  }
  ghost predicate Frame(before: State, after: State) {
    after.accountId == before.accountId && after.folders == before.folders &&
    after.sharing == before.sharing && after.sentEmails == before.sentEmails
  }
  ghost predicate FoundFlow(r: Request, before: State, res: Result, e: Effect, id: string) {
    e.actedItem == Selected(id) &&
    (if r.copy then
       e.events == [RightClick(id), MenuCopyLink(id), DialogOpened(id, "copy", r.fileName), DialogCopyLink(id), ClipboardRead(e.observed), DialogClosed(id)]
     else
       e.events == [RightClick(id), MenuCopyLink(id), DialogOpened(id, "copy", r.fileName), DialogCopyLink(id), ClipboardRead(e.observed), RestoreClipboard(before.clipboard), DialogClosed(id)]) &&
    (res.link == "" || (id in before.sharing && res.link == before.sharing[id].url && e.observed == TextValue(res.link)))
  }
  ghost predicate Contract(r: Request, before: State, after: State, res: Result, e: Effect) {
    Requires(r, before) && TargetUrl(r) in before.folders &&
    SearchValid(before.folders[TargetUrl(r)], e) && Frame(before, after) &&
    res.fileName == r.fileName &&
    res.found == Located(before.folders[TargetUrl(r)], r.fileName, e) &&
    (if !res.found then
       (e.reachedBottom || |e.windows| == 13) && e.actedItem == NoItem && e.events == [] &&
       res.link == "" && !res.copied && after.clipboard == before.clipboard
     else
       (exists id: string :: SelectedMatch(before.folders[TargetUrl(r)], r.fileName, e, id) &&
                             FoundFlow(r, before, res, e, id)) &&
       (!r.copy ==> after.clipboard == before.clipboard) &&
       (r.copy && res.link != "" ==> after.clipboard == res.link) &&
       res.copied == (r.copy && res.link != "" && after.clipboard == res.link))
  }
}
