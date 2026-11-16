// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/drive_google_com/create_folder/create_drive_folder.py

module Contract_create_drive_folder_24f74e0c {

  // Abstract Drive state records the account, stored items, and folders shown in My Drive.
  // UI clicks and CDP attachment are outside this model; effects record invocation actions.
  datatype Location = MyDriveRoot | ChildOf(parentFolderId: int)
  datatype Folder = Folder(ownerAccount: int, folderLocation: Location, folderName: string, folderShares: set<int>)
  datatype FileEntry = FileEntry(fileOwnerAccount: int, fileLocation: Location, fileShares: set<int>)
  datatype Request = Request(requestedName: string)
  datatype Result = Result(returnedName: string, created: bool)
  datatype Outcome = Success(value: Result) | InvalidName | AuthenticationRequired | NotVerified | InteractionFailed
  datatype State = State(accountId: int, signInRedirected: bool, accountControlVisible: bool, visibleFolderIds: set<int>, folders: map<int, Folder>, files: map<int, FileEntry>)
  datatype Effect = Effect(newFolderIds: set<int>, uploadedFileIds: set<int>, movedItemIds: set<int>, changedSharesIds: set<int>, affectedFolderId: int)

  ghost predicate CommonWhitespace(c: char) { c == ' ' || ('\t' <= c && c <= '\r') }
  ghost predicate Requires(req: Request) { exists i :: 0 <= i < |req.requestedName| && !CommonWhitespace(req.requestedName[i]) }
  ghost predicate Authenticated(s: State) { !s.signInRedirected && s.accountControlVisible }
  ghost predicate TopLevelForAccount(s: State, id: int) {
    id in s.folders && s.folders[id].ownerAccount == s.accountId && s.folders[id].folderLocation == MyDriveRoot
  }
  ghost predicate WellFormed(s: State) {
    forall id | id in s.visibleFolderIds :: id in s.folders && TopLevelForAccount(s, id)
  }
  ghost predicate VisibleMatching(s: State, req: Request) {
    exists id | id in s.visibleFolderIds ::
      id in s.folders && TopLevelForAccount(s, id) && s.folders[id].folderName == req.requestedName
  }
  ghost predicate SafeFrame(req: Request, before: State, after: State, e: Effect) {
    before.accountId == after.accountId && before.files == after.files &&
    e.uploadedFileIds == {} && e.movedItemIds == {} && e.changedSharesIds == {} &&
    e.newFolderIds == after.folders.Keys - before.folders.Keys && |e.newFolderIds| <= 1 &&
    (forall id | id in before.folders :: id in after.folders && after.folders[id] == before.folders[id]) &&
    (forall id | id in e.newFolderIds ::
       id in after.folders && after.folders[id].ownerAccount == before.accountId &&
       after.folders[id].folderLocation == MyDriveRoot && after.folders[id].folderName == req.requestedName)
  }
  ghost predicate DriveUnchanged(before: State, after: State, e: Effect) {
    before.folders == after.folders && before.files == after.files && e.newFolderIds == {}
  }
  ghost predicate ExistingResult(req: Request, before: State, r: Result, e: Effect) {
    r.returnedName == req.requestedName && !r.created &&
    e.affectedFolderId in before.visibleFolderIds && e.affectedFolderId in before.folders &&
    TopLevelForAccount(before, e.affectedFolderId) &&
    before.folders[e.affectedFolderId].folderName == req.requestedName
  }
  ghost predicate CreatedResult(req: Request, after: State, r: Result, e: Effect) {
    r.returnedName == req.requestedName && r.created &&
    e.newFolderIds == {e.affectedFolderId} &&
    e.affectedFolderId in after.visibleFolderIds && e.affectedFolderId in after.folders &&
    TopLevelForAccount(after, e.affectedFolderId) &&
    after.folders[e.affectedFolderId].folderName == req.requestedName
  }
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, e: Effect) {
    WellFormed(before) && WellFormed(after) && SafeFrame(req, before, after, e) &&
    (if !Requires(req) then
       outcome.InvalidName? && DriveUnchanged(before, after, e)
     else if !Authenticated(before) then
       outcome.AuthenticationRequired? && DriveUnchanged(before, after, e)
     else if VisibleMatching(before, req) then
       outcome.Success? && ExistingResult(req, before, outcome.value, e) && DriveUnchanged(before, after, e)
     else
       (outcome.Success? && CreatedResult(req, after, outcome.value, e)) ||
       (outcome.NotVerified? && !VisibleMatching(after, req)) ||
       outcome.InteractionFailed?)
  }
}
