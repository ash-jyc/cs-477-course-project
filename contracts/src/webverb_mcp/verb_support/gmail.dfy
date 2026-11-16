// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: src/webverb_mcp/verb_support/gmail.py

module Contract_gmail_faec77e1 {

// Parsed links, filesystem facts, and UI readiness enter at this boundary; browser timing is abstracted.
datatype GmailDraftAttachment = GmailDraftAttachment(name: string, size_text: string)
datatype DraftKey = DraftKey(account: string, thread_id: string)
datatype DialogRef = DialogRef(key: DraftKey, message_id: string)
datatype DraftSnapshot = DraftSnapshot(subject: string, body_text: string, body_html: string, message_id: string, to: seq<string>, cc: seq<string>, bcc: seq<string>, attachments: seq<GmailDraftAttachment>)
datatype GmailState = GmailState(saved: map<DraftKey, DraftSnapshot>, editors: map<DialogRef, DraftSnapshot>, readable: set<DialogRef>, signed_in: set<string>)
datatype DraftLink = DraftLink(scheme: string, host: string, path: string, account: string, thread_id: string, plural: bool, query: string)
datatype GmailError = InvalidDraftUrl | AuthenticationRequired | DraftNotFound | DraftStateFailure
datatype OpenResult = Opened(dialog: DialogRef, canonical: DraftLink) | OpenError(reason: GmailError)
datatype ReadResult = ReadOk(value: DraftSnapshot) | ReadFailure
datatype SaveResult = SavedClosed | SaveFailure
datatype AttachResult = AttachOk | AttachUploadFailed
datatype FileRef = FileRef(path: string, name: string)
datatype LocalFs = LocalFs(canonical: map<string, string>, expanded_absolute: set<string>, regular: set<string>, readable: set<string>, file_names: map<string, string>)
datatype PathResult = PathsOk(files: seq<FileRef>) | PathsInvalid
datatype VerifyResult = Verified | DraftChanged | AttachmentsChanged

ghost function HexChar(c: char): bool { '0' <= c <= '9' || 'a' <= c <= 'f' }
ghost function DigitText(s: string): bool { |s| > 0 && forall i: int | 0 <= i < |s| :: '0' <= s[i] <= '9' }
ghost function HexText(s: string): bool { |s| > 0 && forall i: int | 0 <= i < |s| :: HexChar(s[i]) }
// The parsing boundary has already lowercased the thread id.
ghost function ValidDraftLink(link: DraftLink): bool {
  link.scheme == "https" && link.host == "mail.google.com" && HexText(link.thread_id) &&
  ((link.account == "" && link.path == "/mail/") ||
   (DigitText(link.account) && link.path == "/mail/u/" + link.account + "/"))
}
ghost function LinkKey(link: DraftLink): DraftKey { DraftKey(link.account, link.thread_id) }
ghost function CanonicalLink(link: DraftLink): DraftLink {
  DraftLink(link.scheme, link.host, link.path, link.account, link.thread_id, false, link.query)
}
ghost predicate OtherEditorsSame(a: GmailState, b: GmailState, focus: DialogRef) {
  forall d: DialogRef | d != focus ::
    (d in a.editors) == (d in b.editors) && (d in a.editors ==> a.editors[d] == b.editors[d])
}
ghost predicate OtherSavedSame(a: GmailState, b: GmailState, focus: DraftKey) {
  forall k: DraftKey | k != focus ::
    (k in a.saved) == (k in b.saved) && (k in a.saved ==> a.saved[k] == b.saved[k])
}

ghost predicate open_draft(before: GmailState, after: GmailState, link: DraftLink, result: OpenResult) {
  match result
  case Opened(dialog, canonical) =>
    ValidDraftLink(link) && link.account in before.signed_in &&
    LinkKey(link) in before.saved && before.saved[LinkKey(link)].message_id != "" &&
    dialog == DialogRef(LinkKey(link), before.saved[LinkKey(link)].message_id) &&
    canonical == CanonicalLink(link) &&
    after.saved == before.saved && after.signed_in == before.signed_in &&
    after.editors == before.editors[dialog := before.saved[LinkKey(link)]]
  case OpenError(reason) =>
    after.saved == before.saved &&
    (match reason
     case InvalidDraftUrl => !ValidDraftLink(link)
     case AuthenticationRequired => ValidDraftLink(link) && !(link.account in before.signed_in)
     case DraftNotFound => ValidDraftLink(link) && link.account in before.signed_in && !(LinkKey(link) in before.saved)
     case DraftStateFailure => ValidDraftLink(link) && link.account in before.signed_in)
}

ghost predicate read_draft_state(state: GmailState, dialog: DialogRef, result: ReadResult) {
  match result
  case ReadOk(value) => dialog in state.editors && dialog in state.readable &&
    dialog.message_id == state.editors[dialog].message_id && value == state.editors[dialog]
  case ReadFailure =>
    (!(dialog in state.editors) || !(dialog in state.readable) ||
     (dialog in state.editors && dialog.message_id != state.editors[dialog].message_id))
}

ghost predicate save_and_close(before: GmailState, after: GmailState, dialog: DialogRef, result: SaveResult) {
  OtherSavedSame(before, after, dialog.key) && OtherEditorsSame(before, after, dialog) &&
  after.signed_in == before.signed_in &&
  (match result
   case SavedClosed => dialog in before.editors && dialog.key in after.saved &&
     after.saved[dialog.key] == before.editors[dialog] && !(dialog in after.editors) &&
     after.readable == before.readable - {dialog}
   case SaveFailure => true)
}

ghost function ValidFile(fs: LocalFs, raw: string): bool {
  raw != "" && raw in fs.canonical && raw in fs.expanded_absolute &&
  fs.canonical[raw] in fs.regular && fs.canonical[raw] in fs.readable &&
  fs.canonical[raw] in fs.file_names
}
ghost function ValidPaths(fs: LocalFs, raw: seq<string>): bool {
  |raw| > 0 &&
  (forall i: int | 0 <= i < |raw| :: ValidFile(fs, raw[i])) &&
  (forall i: int, j: int | 0 <= i < j < |raw| ::
    raw[i] in fs.canonical && raw[j] in fs.canonical &&
    fs.canonical[raw[i]] != fs.canonical[raw[j]])
}
ghost predicate validate_attachment_paths(fs: LocalFs, raw: seq<string>, result: PathResult) {
  match result
  case PathsOk(files) => ValidPaths(fs, raw) && |files| == |raw| &&
    (forall i: int | 0 <= i < |raw| ::
      raw[i] in fs.canonical && fs.canonical[raw[i]] in fs.file_names &&
      files[i] == FileRef(fs.canonical[raw[i]], fs.file_names[fs.canonical[raw[i]]]))
  case PathsInvalid => !ValidPaths(fs, raw)
}

ghost function Names(xs: seq<GmailDraftAttachment>): seq<string> { seq(|xs|, i requires 0 <= i < |xs| => xs[i].name) }
ghost function Pairs(xs: seq<GmailDraftAttachment>): seq<(string, string)> {
  seq(|xs|, i requires 0 <= i < |xs| => (xs[i].name, xs[i].size_text))
}
ghost function FileNames(xs: seq<FileRef>): seq<string> { seq(|xs|, i requires 0 <= i < |xs| => xs[i].name) }
ghost function SameCore(a: DraftSnapshot, b: DraftSnapshot): bool {
  a.subject == b.subject && a.body_text == b.body_text && a.body_html == b.body_html &&
  a.message_id == b.message_id && a.to == b.to && a.cc == b.cc && a.bcc == b.bcc
}
ghost function SameNamesWithAdded(before: DraftSnapshot, after: DraftSnapshot, added: seq<string>): bool {
  multiset(Names(after.attachments)) == multiset(Names(before.attachments)) + multiset(added)
}
ghost function AttachmentChange(before: DraftSnapshot, saved: DraftSnapshot, added: seq<string>): bool {
  SameNamesWithAdded(before, saved, added) &&
  multiset(Pairs(before.attachments)) <= multiset(Pairs(saved.attachments))
}
ghost predicate attach_files(before: GmailState, after: GmailState, dialog: DialogRef, paths: seq<FileRef>, observed: DraftSnapshot, result: AttachResult) {
  OtherSavedSame(before, after, dialog.key) && OtherEditorsSame(before, after, dialog) &&
  after.signed_in == before.signed_in &&
  (match result
   case AttachOk => dialog in before.editors && before.editors[dialog] == observed &&
     dialog in after.editors && SameCore(observed, after.editors[dialog]) &&
     SameNamesWithAdded(observed, after.editors[dialog], FileNames(paths))
   case AttachUploadFailed => true)
}
ghost function verify_attachment_change(before: DraftSnapshot, saved: DraftSnapshot, added_names: seq<string>): VerifyResult {
  if !SameCore(before, saved) then DraftChanged
  else if !AttachmentChange(before, saved, added_names) then AttachmentsChanged
  else Verified
}
}
