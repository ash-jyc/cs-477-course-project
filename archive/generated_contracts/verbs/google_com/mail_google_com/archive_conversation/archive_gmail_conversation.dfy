// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/archive_conversation/archive_gmail_conversation.py

module Contract_archive_gmail_conversation_366e7dbc {

  // Mailbox state abstracts one signed-in account; row sets are deduplicated UI observations.
  // The effect sequence records mailbox mutations, not navigation or button clicks.
  datatype Request = Request(reqSender: string, reqSubject: string)
  datatype ThreadKey = ThreadKey(accountId: string, threadId: string)
  datatype Thread = Thread(storedSender: string, storedSubject: string, inInbox: bool,
                           inAllMail: bool, otherLabels: set<string>, starred: bool, readFlag: bool,
                           spamFlag: bool, deletedFlag: bool, folderName: string, replyCount: nat)
  datatype State = State(activeAccount: string, accountVisible: bool,
                         redirectedToSignIn: bool, threads: map<ThreadKey, Thread>,
                         inboxRows: set<ThreadKey>, allRows: set<ThreadKey>,
                         inboxChipRows: set<ThreadKey>)
  datatype Effect = ArchiveEffect(archiveThread: ThreadKey)
                  | DeleteEffect(deleteThread: ThreadKey) | SpamEffect(spamThread: ThreadKey)
                  | StarEffect(starThread: ThreadKey) | ReadEffect(readThread: ThreadKey)
                  | MoveEffect(moveThread: ThreadKey, destination: string)
                  | ReplyEffect(replyThread: ThreadKey)
                  | RelabelEffect(relabelThread: ThreadKey, changedLabel: string)
  datatype Result = Success(outSender: string, outSubject: string, archived: bool)
                  | AuthenticationRequired | ConversationNotFound
                  | ConversationAmbiguous | OperationFailed

  ghost predicate ValidState(s: State) {
    s.inboxRows <= s.threads.Keys && s.allRows <= s.threads.Keys &&
    s.inboxChipRows <= s.allRows &&
    (forall k | k in s.threads :: s.threads[k].inInbox ==> s.threads[k].inAllMail)
  }
  ghost predicate Authenticated(s: State) {
    s.accountVisible && !s.redirectedToSignIn
  }
  ghost predicate Matches(s: State, q: Request, k: ThreadKey) {
    k in s.threads && k.accountId == s.activeAccount &&
    s.threads[k].storedSender == q.reqSender &&
    s.threads[k].storedSubject == q.reqSubject
  }
  ghost function InboxMatches(s: State, q: Request): set<ThreadKey> {
    set k | k in s.inboxRows && Matches(s, q, k) :: k
  }
  ghost function AllMatches(s: State, q: Request): set<ThreadKey> {
    set k | k in s.allRows && Matches(s, q, k) :: k
  }
  ghost predicate Selected(s: State, q: Request, k: ThreadKey) {
    (|InboxMatches(s, q)| == 1 && k in InboxMatches(s, q)) ||
    (|InboxMatches(s, q)| == 0 && |AllMatches(s, q)| == 1 &&
     k in AllMatches(s, q))
  }
  ghost function WithoutInbox(t: Thread): Thread {
    Thread(t.storedSender, t.storedSubject, false, t.inAllMail,
           t.otherLabels, t.starred, t.readFlag, t.spamFlag,
           t.deletedFlag, t.folderName, t.replyCount)
  }
  ghost predicate ArchiveUpdate(b: State, a: State, k: ThreadKey) {
    k in b.threads && a.threads.Keys == b.threads.Keys &&
    (forall j | j in b.threads ::
       if j == k then a.threads[j] == WithoutInbox(b.threads[j])
       else a.threads[j] == b.threads[j])
  }
  ghost predicate SafeFrame(q: Request, b: State, a: State, effects: seq<Effect>) {
    a.activeAccount == b.activeAccount &&
    ((effects == [] && a.threads == b.threads) ||
     (exists k :: Selected(b, q, k) && k in b.threads && b.threads[k].inInbox &&
                  effects == [ArchiveEffect(k)] && ArchiveUpdate(b, a, k)))
  }
  ghost predicate Verified(a: State, q: Request, k: ThreadKey) {
    |InboxMatches(a, q)| == 0 && |AllMatches(a, q)| == 1 &&
    k in AllMatches(a, q) && k !in a.inboxChipRows &&
    k in a.threads && !a.threads[k].inInbox && a.threads[k].inAllMail
  }
  ghost predicate Requires(q: Request, b: State) { ValidState(b) }
  ghost predicate Contract(q: Request, b: State, a: State,
                           result: Result, effects: seq<Effect>) {
    Requires(q, b) && ValidState(a) && SafeFrame(q, b, a, effects) &&
    ((result.AuthenticationRequired? &&
      (!Authenticated(b) || !Authenticated(a)) &&
      (!Authenticated(b) ==> effects == [])) ||
     (result.ConversationNotFound? && Authenticated(b) &&
      |InboxMatches(b, q)| == 0 && |AllMatches(b, q)| == 0 &&
      effects == []) ||
     (result.ConversationAmbiguous? && Authenticated(b) &&
      (|InboxMatches(b, q)| > 1 ||
       (|InboxMatches(b, q)| == 0 && |AllMatches(b, q)| > 1)) &&
      effects == []) ||
     (result.Success? && Authenticated(b) && Authenticated(a) &&
      result.outSender == q.reqSender && result.outSubject == q.reqSubject &&
      (if result.archived then
         (exists k :: Selected(b, q, k) && k in b.threads && b.threads[k].inInbox &&
                      effects == [ArchiveEffect(k)] && Verified(a, q, k))
       else
         |InboxMatches(b, q)| == 0 && |AllMatches(b, q)| == 1 &&
         effects == [] &&
         (exists k :: k in AllMatches(b, q) && k in b.threads &&
                      !b.threads[k].inInbox && k !in b.inboxChipRows))) ||
     (result.OperationFailed? && Authenticated(b) &&
      (exists k :: Selected(b, q, k) && k in b.threads && b.threads[k].inInbox)))
  }
}
