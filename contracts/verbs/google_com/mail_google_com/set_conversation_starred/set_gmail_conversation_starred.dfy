// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/set_conversation_starred/set_gmail_conversation_starred.py

module Contract_set_gmail_conversation_starred_2a36d087 {

  // Abstract Gmail state and effects; UI selectors and CDP mechanics are outside this contract.
  datatype Request = Request(sender: string, subject: string, starred: bool)
  datatype Result = Success(outSender: string, outSubject: string, outStarred: bool, changed: bool) | AuthenticationRequired | ConversationNotFound | ConversationAmbiguous | VerificationFailed
  datatype Conversation = Conversation(owner: string, visibleSender: string, visibleSubject: string, inboxVisible: bool, actualStarred: bool, rowStarred: bool, unread: bool, archived: bool, deleted: bool, folder: string, labels: set<string>, replyCount: nat)
  datatype State = State(account: string, accountControlVisible: bool, redirectedToSignin: bool, conversations: map<string, Conversation>, starredViewMembers: set<string>)
  datatype Effect = VisitInbox | VisitStarred | ClickStar(clickAccount: string, clickId: string) | OpenConversation | ArchiveConversation | DeleteConversation | ChangeReadState | MoveConversation | ReplyConversation | RelabelConversation
  ghost predicate Authenticated(s: State) { s.accountControlVisible && !s.redirectedToSignin }
  ghost function Matches(s: State, r: Request): set<string> { set id | id in s.conversations.Keys && s.conversations[id].inboxVisible && s.conversations[id].visibleSender == r.sender && s.conversations[id].visibleSubject == r.subject :: id }
  // The invocation starts from a coherent visible Inbox snapshot.
  ghost predicate Requires(r: Request, b: State) { forall id | id in b.conversations.Keys :: b.conversations[id].owner == b.account && ((id in b.starredViewMembers) <==> b.conversations[id].actualStarred) && (!b.conversations[id].inboxVisible || b.conversations[id].rowStarred == b.conversations[id].actualStarred) }
  ghost predicate AfterCoherent(a: State) { forall id | id in a.conversations.Keys :: a.conversations[id].owner == a.account && ((id in a.starredViewMembers) <==> a.conversations[id].actualStarred) }
  ghost predicate SafeEffects(es: seq<Effect>) { forall i | 0 <= i < |es| :: es[i].VisitInbox? || es[i].VisitStarred? || es[i].ClickStar? }
  ghost predicate NoMutation(b: State, a: State) { a.account == b.account && a.conversations == b.conversations && a.starredViewMembers == b.starredViewMembers }
  ghost predicate TargetFrame(b: State, a: State, id: string) {
    id in b.conversations.Keys && id in a.conversations.Keys &&
    a.account == b.account && a.conversations.Keys == b.conversations.Keys &&
    (forall k | k in b.conversations.Keys && k != id :: k in a.conversations.Keys && a.conversations[k] == b.conversations[k]) &&
    a.starredViewMembers - {id} == b.starredViewMembers - {id} &&
    a.conversations[id].owner == b.conversations[id].owner &&
    a.conversations[id].visibleSender == b.conversations[id].visibleSender &&
    a.conversations[id].visibleSubject == b.conversations[id].visibleSubject &&
    a.conversations[id].inboxVisible == b.conversations[id].inboxVisible &&
    a.conversations[id].unread == b.conversations[id].unread &&
    a.conversations[id].archived == b.conversations[id].archived &&
    a.conversations[id].deleted == b.conversations[id].deleted &&
    a.conversations[id].folder == b.conversations[id].folder &&
    a.conversations[id].labels == b.conversations[id].labels &&
    a.conversations[id].replyCount == b.conversations[id].replyCount
  }
  ghost function BaseEffects(b: State, r: Request, id: string): seq<Effect> { if id in b.conversations.Keys && b.conversations[id].rowStarred != r.starred then [VisitInbox, ClickStar(b.account, id)] else [VisitInbox] }
  ghost predicate SuccessBranch(b: State, a: State, r: Request, id: string, result: Result, es: seq<Effect>) {
    id in b.conversations.Keys && id in a.conversations.Keys &&
    result.Success? && result.outSender == r.sender && result.outSubject == r.subject &&
    result.outStarred == r.starred && result.changed == (b.conversations[id].rowStarred != r.starred) &&
    TargetFrame(b, a, id) && AfterCoherent(a) && a.conversations[id].actualStarred == r.starred &&
    (b.conversations[id].rowStarred == r.starred ==> a.conversations[id] == b.conversations[id]) &&
    (if a.conversations[id].rowStarred == r.starred then es == BaseEffects(b, r, id)
     else r.starred && id in a.starredViewMembers && es == BaseEffects(b, r, id) + [VisitStarred])
  }
  ghost predicate FailedVerification(b: State, a: State, r: Request, id: string, result: Result, es: seq<Effect>) {
    id in b.conversations.Keys && id in a.conversations.Keys &&
    result.VerificationFailed? && TargetFrame(b, a, id) && AfterCoherent(a) &&
    a.conversations[id].rowStarred != r.starred &&
    (if r.starred then id !in a.starredViewMembers && es == BaseEffects(b, r, id) + [VisitStarred]
     else es == BaseEffects(b, r, id))
  }
  ghost predicate Contract(r: Request, b: State, a: State, result: Result, es: seq<Effect>) {
    Requires(r, b) && SafeEffects(es) &&
    (if !Authenticated(b) then result.AuthenticationRequired? && NoMutation(b, a) && es == [VisitInbox]
     else if |Matches(b, r)| == 0 then result.ConversationNotFound? && NoMutation(b, a) && es == [VisitInbox]
     else if |Matches(b, r)| > 1 then result.ConversationAmbiguous? && NoMutation(b, a) && es == [VisitInbox]
     else |Matches(b, r)| == 1 &&
          (forall id | id in Matches(b, r) :: SuccessBranch(b, a, r, id, result, es) || FailedVerification(b, a, r, id, result, es)))
  }
}
