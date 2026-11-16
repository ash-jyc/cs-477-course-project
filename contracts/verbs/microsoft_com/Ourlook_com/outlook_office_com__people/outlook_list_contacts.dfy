// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/Ourlook_com/outlook_office_com__people/outlook_list_contacts.py

module Contract_outlook_list_contacts_ca32ea90 {

  // GridRow is an abstract observation of rendered, cleaned People grid content.
  // These relations specify observable behavior, not browser extraction steps.
  datatype Request = Request(maxResults: int)
  datatype Contact = Contact(displayName: string, primaryEmail: string, companyName: string, jobTitle: string)
  datatype Button = Button(buttonText: string, parsedAddress: string)
  datatype GridRow = GridRow(rowContactId: string, personaName: string, fallbackName: string, shownTitle: string, shownCompany: string, buttons: seq<Button>)
  datatype Page = Page(pageUrl: string, currentView: string, mainPresent: bool, gridReady: bool, emptyPanel: bool, displayedRows: seq<GridRow>)
  datatype SavedContact = SavedContact(savedId: string)
  datatype AccountData = AccountData(saved: seq<SavedContact>, lists: seq<string>, categories: seq<string>, messages: seq<string>, calls: seq<string>)
  datatype State = State(activeAccount: string, signedIn: bool, browserOpen: bool, accounts: map<string, AccountData>, page: Page)
  datatype Action = Navigate(navigationUrl: string) | DismissOverlay | OpenContact | ChangeFilter | ChangeSort | SwitchList | WriteContact | ChangeFavorite | SendMessage | PlaceCall | ImportContacts | ExportContacts | SignIn | CloseBrowser
  datatype Effects = Effects(actions: seq<Action>)
  datatype FailureReason = InvalidLimit | PageFailure | LoadTimedOut | ExtractionFailed
  datatype Result = Listed(echoMax: int, contacts: seq<Contact>, totalReturned: int, isEmptyState: bool) | Failed(failureReason: FailureReason)
  ghost function DefaultRequest(): Request { Request(30) }
  ghost function PeopleUrl(): string { "https://outlook.office.com/people/" }
  ghost function CloudUrl(): string { "https://outlook.cloud.microsoft/people/" }
  ghost predicate Requires(r: Request, before: State) {
    r.maxResults > 0 && before.signedIn && before.activeAccount in before.accounts
  }
  ghost predicate HasAt(s: string) {
    exists i | 0 <= i < |s| :: s[i] == '@'
  }
  ghost predicate Embedded(txt: string, addr: string) {
    |addr| > 0 && exists i {:trigger txt[i..i + |addr|]} |
      0 <= i && i + |addr| <= |txt| :: txt[i..i + |addr|] == addr
  }
  ghost predicate EmailFromRow(row: GridRow, email: string) {
    ((forall i | 0 <= i < |row.buttons| :: !HasAt(row.buttons[i].buttonText)) && email == "") ||
    (exists i | 0 <= i < |row.buttons| ::
       HasAt(row.buttons[i].buttonText) &&
       (forall j | 0 <= j < i :: !HasAt(row.buttons[j].buttonText)) &&
       email == row.buttons[i].parsedAddress && HasAt(email) &&
       Embedded(row.buttons[i].buttonText, email))
  }
  ghost predicate ContactFromRow(row: GridRow, c: Contact) {
    c.displayName == (if row.personaName != "" then row.personaName else row.fallbackName) &&
    EmailFromRow(row, c.primaryEmail) &&
    c.jobTitle == row.shownTitle && c.companyName == row.shownCompany
  }
  ghost predicate SafeEffects(eff: Effects) {
    forall i | 0 <= i < |eff.actions| ::
      (eff.actions[i].Navigate? && eff.actions[i].navigationUrl == PeopleUrl()) ||
      eff.actions[i].DismissOverlay?
  }
  ghost predicate Frame(before: State, after: State, eff: Effects) {
    before.activeAccount == after.activeAccount &&
    before.signedIn == after.signedIn &&
    before.browserOpen == after.browserOpen &&
    before.accounts == after.accounts && SafeEffects(eff)
  }
  ghost predicate PageLoaded(after: State) {
    after.page.mainPresent && after.page.currentView == "Your contacts" &&
    (after.page.pageUrl == PeopleUrl() || after.page.pageUrl == CloudUrl()) &&
    (if after.page.emptyPanel then |after.page.displayedRows| == 0
     else after.page.gridReady && |after.page.displayedRows| > 0)
  }
  ghost predicate RowsAreSaved(before: State, after: State) {
    before.activeAccount in before.accounts &&
    (forall i | 0 <= i < |after.page.displayedRows| ::
       exists j | 0 <= j < |before.accounts[before.activeAccount].saved| ::
         after.page.displayedRows[i].rowContactId ==
         before.accounts[before.activeAccount].saved[j].savedId)
  }
  ghost predicate Success(r: Request, before: State, after: State, out: Result, eff: Effects) {
    out.Listed? && PageLoaded(after) && RowsAreSaved(before, after) &&
    (exists i | 0 <= i < |eff.actions| :: eff.actions[i].Navigate?) &&
    out.echoMax == r.maxResults && out.totalReturned == |out.contacts| &&
    out.isEmptyState == after.page.emptyPanel &&
    |out.contacts| == (if |after.page.displayedRows| < r.maxResults
                       then |after.page.displayedRows| else r.maxResults) &&
    (forall i | 0 <= i < |out.contacts| && i < |after.page.displayedRows| ::
       ContactFromRow(after.page.displayedRows[i], out.contacts[i]))
  }
  // Requires is mandatory for success. The read-only frame applies to every outcome.
  ghost predicate Contract(r: Request, before: State, after: State, out: Result, eff: Effects) {
    Frame(before, after, eff) &&
    (if r.maxResults <= 0 then
       out.Failed? && out.failureReason == InvalidLimit &&
       after == before && |eff.actions| == 0
     else if out.Listed? then Requires(r, before) && Success(r, before, after, out, eff)
     else out.Failed? && out.failureReason != InvalidLimit)
  }
}
