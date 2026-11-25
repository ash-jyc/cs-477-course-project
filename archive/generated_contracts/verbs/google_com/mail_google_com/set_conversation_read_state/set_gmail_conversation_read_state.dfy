// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/set_conversation_read_state/set_gmail_conversation_read_state.py

module Contract_set_gmail_conversation_read_state_514286e7 {

  // Rows and effects model account-visible behavior, not browser or DOM mechanics.
  datatype Request = Request(sender: string, subject: string, unread: bool)
  datatype Result = Result(sender: string, subject: string, unread: bool, changed: bool)
  datatype Conversation = Conversation(rowId: string, accountId: string, sender: string, subject: string, inInbox: bool, visible: bool, unread: bool, starred: bool, archived: bool, deleted: bool, spam: bool, folder: string, labels: set<string>, replies: seq<string>)
  datatype State = State(accountId: string, accountControlVisible: bool, redirectedToSignIn: bool, rows: map<string, Conversation>)
  datatype ReadAction = ReadAction(accountId: string, rowId: string, unread: bool)
  datatype ForbiddenAction = Star | Archive | Delete | ReportSpam | Move | Reply | Relabel
  datatype Effects = Effects(openedInbox: bool, readActions: seq<ReadAction>, forbiddenActions: seq<ForbiddenAction>)
  datatype Outcome = Success(value: Result) | AuthenticationRequired | ConversationNotFound | ConversationAmbiguous | VerificationFailed

  ghost predicate Requires(req: Request, before: State) {
    forall key: string | key in before.rows :: before.rows[key].rowId == key
  }

  ghost predicate Authenticated(st: State) {
    st.accountControlVisible && !st.redirectedToSignIn
  }

  ghost predicate Match(req: Request, st: State, key: string) {
    key in st.rows && st.rows[key].accountId == st.accountId &&
    st.rows[key].inInbox && st.rows[key].visible &&
    st.rows[key].sender == req.sender && st.rows[key].subject == req.subject
  }

  ghost predicate NoMatch(req: Request, st: State) {
    forall key: string | key in st.rows :: !Match(req, st, key)
  }

  ghost predicate ManyMatches(req: Request, st: State) {
    exists first: string, second: string ::
      first != second && Match(req, st, first) && Match(req, st, second)
  }

  ghost predicate UniqueMatch(req: Request, st: State, key: string) {
    Match(req, st, key) &&
    (forall other: string | Match(req, st, other) :: other == key)
  }

  ghost predicate SameExceptUnread(before: Conversation, after: Conversation) {
    before.rowId == after.rowId && before.accountId == after.accountId &&
    before.sender == after.sender && before.subject == after.subject &&
    before.inInbox == after.inInbox && before.visible == after.visible &&
    before.starred == after.starred && before.archived == after.archived &&
    before.deleted == after.deleted && before.spam == after.spam &&
    before.folder == after.folder && before.labels == after.labels &&
    before.replies == after.replies
  }

  ghost predicate ReadActionFor(effects: Effects, key: string) {
    exists i: int :: 0 <= i < |effects.readActions| && effects.readActions[i].rowId == key
  }

  ghost predicate Safety(req: Request, before: State, after: State, effects: Effects) {
    after.accountId == before.accountId &&
    after.rows.Keys == before.rows.Keys &&
    |effects.forbiddenActions| == 0 &&
    |effects.readActions| <= 1 &&
    (forall i: int | 0 <= i < |effects.readActions| ::
       exists key: string :: UniqueMatch(req, before, key) &&
                             effects.readActions[i].accountId == before.accountId &&
                             effects.readActions[i].rowId == key &&
                             effects.readActions[i].unread == req.unread &&
                             before.rows[key].unread != req.unread) &&
    (forall key: string | key in before.rows && key in after.rows ::
       if ReadActionFor(effects, key) then
         SameExceptUnread(before.rows[key], after.rows[key])
       else before.rows[key] == after.rows[key])
  }

  ghost predicate SuccessFor(req: Request, before: State, after: State, effects: Effects, outcome: Outcome, key: string) {
    outcome.Success? && key in before.rows && key in after.rows &&
    after.rows[key].unread == req.unread &&
    outcome.value.sender == before.rows[key].sender &&
    outcome.value.subject == before.rows[key].subject &&
    outcome.value.unread == after.rows[key].unread &&
    outcome.value.changed == (before.rows[key].unread != req.unread) &&
    (if outcome.value.changed then |effects.readActions| == 1 else |effects.readActions| == 0)
  }

  ghost predicate Contract(req: Request, before: State, after: State, effects: Effects, outcome: Outcome) {
    Requires(req, before) && effects.openedInbox &&
    Safety(req, before, after, effects) &&
    (if !Authenticated(before) then
       outcome.AuthenticationRequired? && |effects.readActions| == 0
     else if NoMatch(req, before) then
       outcome.ConversationNotFound? && |effects.readActions| == 0
     else if ManyMatches(req, before) then
       outcome.ConversationAmbiguous? && |effects.readActions| == 0
     else
       exists key: string :: UniqueMatch(req, before, key) &&
                             (SuccessFor(req, before, after, effects, outcome, key) ||
                              (outcome.VerificationFailed? && key in after.rows &&
                               before.rows[key].unread != req.unread &&
                               |effects.readActions| == 1 && after.rows[key].unread != req.unread)))
  }
}
