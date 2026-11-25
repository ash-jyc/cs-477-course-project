// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/Ourlook_com/outlook_office_com__get_email/outlook_get_email.py

module Contract_outlook_get_email_e4eda0aa {

  // Render fields are abstract reading-pane observations, not a browser implementation.
  datatype Request = Request(index: int)
  datatype MailKey = MailKey(account: string, messageId: string)
  datatype Attachment = Attachment(name: string, sizeString: string)
  datatype Render = Standard(fromName: string, profileEmail: string, toNames: seq<string>, ccNames: seq<string>, standardSubject: string, receivedText: string, bodyText: string, chips: seq<Attachment>) | Digest(digestSubject: string, digestPaneText: string) | Unrendered | Broken
  datatype Other = Other(flagged: bool, deleted: bool, folder: string, categories: set<string>, replies: nat, forwards: nat)
  datatype Mail = Mail(view: Render, read: bool, other: Other)
  datatype Session = SignedIn(sessionAccount: string) | SignedOut
  datatype Selection = NoSelection | Selected(selectedKey: MailKey)
  datatype State = State(session: Session, rows: seq<MailKey>, mailbox: map<MailKey, Mail>, selected: Selection, profileOpen: bool)
  datatype EmailResult = EmailResult(index: int, fromName: string, fromEmail: string, toNames: seq<string>, ccNames: seq<string>, subject: string, receivedAt: string, body: string, attachments: seq<Attachment>)
  datatype Result = Success(email: EmailResult) | IndexOutOfRange | InboxTimeout | PaneTimeout | ExtractionFailure
  datatype Event = Navigate(url: string) | RowClick(clickedKey: MailKey) | ProfileShow | ProfileHide | Reply | Forward | Flag | Delete | Move | Categorize | Login | CloseBrowser | LoadMore
  ghost predicate Requires(req: Request, b: State) {
    b.session.SignedIn? &&
    (forall i | 0 <= i < |b.rows| :: b.rows[i] in b.mailbox.Keys && b.rows[i].account == b.session.sessionAccount) &&
    (forall i, j | 0 <= i < |b.rows| && 0 <= j < |b.rows| && i != j :: b.rows[i] != b.rows[j])
  }
  ghost predicate ValidTarget(req: Request, b: State) {
    1 <= req.index <= |b.rows| && b.rows[req.index - 1] in b.mailbox.Keys
  }
  ghost predicate Clicked(es: seq<Event>, k: MailKey) {
    exists i | 0 <= i < |es| :: es[i].RowClick? && es[i].clickedKey == k
  }
  ghost predicate AnyClick(es: seq<Event>) { exists i | 0 <= i < |es| :: es[i].RowClick? }
  ghost predicate Navigated(es: seq<Event>) {
    exists i | 0 <= i < |es| :: es[i].Navigate? && es[i].url == "https://outlook.office.com/mail/"
  }
  ghost predicate AllowedEvents(req: Request, b: State, es: seq<Event>) {
    forall i | 0 <= i < |es| ::
      (es[i].Navigate? && es[i].url == "https://outlook.office.com/mail/") ||
      (es[i].RowClick? && ValidTarget(req, b) && es[i].clickedKey == b.rows[req.index - 1]) ||
      es[i].ProfileShow? || es[i].ProfileHide?
  }
  ghost predicate Frame(req: Request, b: State, a: State, es: seq<Event>) {
    a.session == b.session && a.rows == b.rows && a.mailbox.Keys == b.mailbox.Keys &&
    (forall k | k in b.mailbox.Keys ::
       k in a.mailbox.Keys &&
       a.mailbox[k] == (if Clicked(es, k) then Mail(b.mailbox[k].view, true, b.mailbox[k].other) else b.mailbox[k])) &&
    (if AnyClick(es) then ValidTarget(req, b) && a.selected == Selected(b.rows[req.index - 1]) else a.selected == b.selected)
  }
  ghost predicate White(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost function Collapse(s: string): string decreases |s| {
    if |s| == 0 then "" else
    var tail := Collapse(s[1..]);
    if White(s[0]) then (if |tail| == 0 || tail[0] == ' ' then tail else " " + tail) else [s[0]] + tail
  }
  ghost function Normalize(s: string): string {
    var t := Collapse(s);
    if |t| > 0 && t[0] == ' ' then t[1..] else t
  }
  ghost function DropSubjectPrefix(subject: string, pane: string): string {
    if |subject| > 0 && |subject| <= |pane| && pane[..|subject|] == subject then pane[|subject|..] else pane
  }
  ghost function CutBody(s: string): string { if |s| <= 10000 then s else s[..10000] }
  ghost function Expected(req: Request, b: State): EmailResult
    requires ValidTarget(req, b)
    requires b.mailbox[b.rows[req.index - 1]].view.Standard? || b.mailbox[b.rows[req.index - 1]].view.Digest?
  {
    var v := b.mailbox[b.rows[req.index - 1]].view;
    if v.Standard? then EmailResult(req.index, v.fromName, v.profileEmail, v.toNames, v.ccNames, v.standardSubject, v.receivedText, CutBody(Normalize(v.bodyText)), v.chips)
    else EmailResult(req.index, "", "", [], [], v.digestSubject, "", CutBody(Normalize(DropSubjectPrefix(v.digestSubject, Normalize(v.digestPaneText)))), [])
  }
  ghost predicate Contract(req: Request, b: State, a: State, result: Result, es: seq<Event>) {
    Requires(req, b) && AllowedEvents(req, b, es) && Frame(req, b, a, es) &&
    (match result
     case Success(email) =>
       ValidTarget(req, b) &&
       (b.mailbox[b.rows[req.index - 1]].view.Standard? || b.mailbox[b.rows[req.index - 1]].view.Digest?) &&
       Navigated(es) && Clicked(es, b.rows[req.index - 1]) &&
       email == Expected(req, b) && email.subject != "" && !a.profileOpen
     case IndexOutOfRange =>
       (req.index < 1 || (|b.rows| > 0 && req.index > |b.rows|)) && !AnyClick(es) &&
       (req.index < 1 || Navigated(es))
     case InboxTimeout => req.index >= 1 && |b.rows| == 0 && Navigated(es) && !AnyClick(es)
     case PaneTimeout =>
       ValidTarget(req, b) && b.mailbox[b.rows[req.index - 1]].view.Unrendered? &&
       Navigated(es) && Clicked(es, b.rows[req.index - 1])
     case ExtractionFailure =>
       ValidTarget(req, b) && b.mailbox[b.rows[req.index - 1]].view.Broken? &&
       Navigated(es) && Clicked(es, b.rows[req.index - 1]))
  }
}
