// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/Ourlook_com/outlook_list_inbox/outlook_list_inbox.py

module Contract_outlook_list_inbox_b65b0633 {

  // Rows are the loaded Focused Inbox option rows for an account in document order.
  // DOM recognition and text normalization occur at the observation boundary.
  datatype AttachmentSignal = AttachIcon | AttachmentAriaLabel | AttachmentTitle
  datatype InboxRow = InboxRow(avatarLabel: string, firstTextDiv: string, subjectText: string, previewText: string, timestampText: string, buttonTitles: set<string>, attachmentSignals: set<AttachmentSignal>)
  datatype Request = Request(maxResults: int)
  datatype InboxMessage = InboxMessage(fromName: string, subject: string, snippet: string, receivedAt: string, isUnread: bool, hasAttachment: bool)
  datatype InboxListing = InboxListing(requestedMaximum: int, messages: seq<InboxMessage>, totalReturned: int)
  datatype Result = Listed(listing: InboxListing) | InvalidLimit | InboxTimeout | ExtractionError | OtherFailure
  datatype State = State(activeAccount: string, signedIn: bool, userLaunchedBrowser: bool, browserOpen: bool, focusedRowsByAccount: map<string, seq<InboxRow>>, currentFolder: string, currentTab: string, paneVisible: bool, scrollPosition: nat, modalVisible: bool)
  datatype Effects = Effects(navigationTarget: string, loginAttempts: nat, messageClicks: nat, paneOpens: nat, scrollBeyondLoaded: bool, folderSwitches: nat, tabSwitches: nat, outlookWrites: nat, dialogDismissals: nat, browserCloseAttempts: nat)

  ghost function DefaultRequest(): Request { Request(10) }

  ghost predicate Requires(req: Request, before: State) {
    before.userLaunchedBrowser && before.browserOpen && before.signedIn &&
    before.activeAccount in before.focusedRowsByAccount &&
    before.currentFolder == "Inbox" && before.currentTab == "Focused"
  }

  ghost function PrefixCount(limit: int, rows: seq<InboxRow>): int {
    if limit <= 0 then 0 else if limit < |rows| then limit else |rows|
  }

  ghost function Preview(txt: string): string {
    if |txt| <= 120 then txt else txt[..120]
  }

  ghost function MessageOf(row: InboxRow): InboxMessage {
    InboxMessage(
      if row.avatarLabel != "" then row.avatarLabel else row.firstTextDiv,
      row.subjectText, Preview(row.previewText), row.timestampText,
      "Mark as read" in row.buttonTitles, row.attachmentSignals != {})
  }

  ghost predicate ListingMatches(req: Request, rows: seq<InboxRow>, listing: InboxListing) {
    |rows| > 0 && listing.requestedMaximum == req.maxResults &&
    listing.totalReturned == |listing.messages| &&
    |listing.messages| == PrefixCount(req.maxResults, rows) &&
    (forall i | 0 <= i < |listing.messages| && i < |rows| ::
       listing.messages[i] == MessageOf(rows[i]))
  }

  ghost predicate SafeEffects(eff: Effects) {
    eff.loginAttempts == 0 && eff.messageClicks == 0 &&
    eff.paneOpens == 0 && !eff.scrollBeyondLoaded &&
    eff.folderSwitches == 0 && eff.tabSwitches == 0 &&
    eff.outlookWrites == 0 && eff.dialogDismissals == 0 &&
    eff.browserCloseAttempts == 0
  }

  // Navigation records the requested URL. State equality frames the account, mailbox,
  // selected view, browser lifetime, and modal on every outcome.
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, eff: Effects) {
    Requires(req, before) && after == before && SafeEffects(eff) &&
    (if req.maxResults <= 0 then
       result.InvalidLimit? && eff.navigationTarget == ""
     else
       eff.navigationTarget == "https://outlook.office.com/mail/" &&
       ((result.Listed? &&
         ListingMatches(req, before.focusedRowsByAccount[before.activeAccount], result.listing)) ||
        result.InboxTimeout? || result.ExtractionError? || result.OtherFailure?))
  }
}
