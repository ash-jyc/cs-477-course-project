// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/create_draft/create_gmail_draft.py

module Contract_create_gmail_draft_48233ea4 {

  // Abstract mail state and browser effects. Gmail persistence and account binding need runtime evidence.
  datatype Account = Account(address: string)
  datatype DraftKey = DraftKey(owner: Account, token: string)
  datatype Draft = Draft(toAddrs: seq<string>, ccAddrs: seq<string>, bccAddrs: seq<string>, subject: string, body: string)
  datatype State = MailState(drafts: map<DraftKey, Draft>, sent: set<DraftKey>)
  datatype Request = CreateRequest(account: Account, allowedRead: set<DraftKey>, toAddrs: seq<string>, ccAddrs: seq<string>, bccAddrs: seq<string>, subject: string, body: string)
  datatype ErrorCode = BadRequest | NeedAuth | BadRecipient | Ambiguous | NotFound | OperationalFailure
  datatype Result = Succeeded(resultKey: DraftKey, resultSubject: string, recipientAddrs: seq<string>, draftUrl: string, created: bool) | Failed(error: ErrorCode)
  datatype Effect = VisitInbox | CheckAuth | StartCompose | EnterRecipients | InspectRecipients | WriteSubject | WriteBody | SaveNew(savedKey: DraftKey) | VisitDrafts | ReadList(visible: set<DraftKey>) | OpenCandidate(openKey: DraftKey) | ReadCandidate(readKey: DraftKey) | CloseCandidate(closeKey: DraftKey) | SendMessage | AttachFile | InsertLink | InsertDriveFile | EnableConfidential | InsertSignature | WriteOther(otherKey: DraftKey)
  datatype Run = Observed(newKey: DraftKey, subjectMatches: seq<DraftKey>, committed: set<string>, residual: set<string>, trace: seq<Effect>)
  ghost function RequestedRecipients(r: Request): set<string> { set a | a in r.toAddrs + r.ccAddrs + r.bccAddrs :: a }
  ghost function StoredRecipients(d: Draft): set<string> { set a | a in d.toAddrs + d.ccAddrs + d.bccAddrs :: a }
  ghost predicate ValidInput(r: Request) { |r.toAddrs| > 0 && r.subject != "" }
  ghost predicate Accepted(r: Request, run: Run) { RequestedRecipients(r) <= run.committed && run.residual == {} }
  ghost predicate Requires(r: Request, before: State, run: Run) {
    run.newKey.owner == r.account && run.newKey !in before.drafts &&
    (forall k | k in r.allowedRead :: k.owner == r.account)
  }
  ghost predicate Match(k: DraftKey, r: Request, after: State) {
    k in after.drafts && after.drafts[k].subject == r.subject && StoredRecipients(after.drafts[k]) == RequestedRecipients(r)
  }
  ghost function Matching(run: Run, r: Request, after: State): set<DraftKey> {
    set k | k in run.subjectMatches && Match(k, r, after) :: k
  }
  ghost predicate Earlier(t: seq<Effect>, i: int, e: Effect) {
    exists j | 0 <= j < i && j < |t| :: t[j] == e
  }
  ghost predicate Ordered(run: Run) {
    forall i | 0 <= i < |run.trace| ::
      (run.trace[i].CheckAuth? ==> Earlier(run.trace, i, VisitInbox)) &&
      (run.trace[i].StartCompose? ==> Earlier(run.trace, i, CheckAuth)) &&
      (run.trace[i].InspectRecipients? ==> Earlier(run.trace, i, StartCompose)) &&
      (run.trace[i].WriteSubject? ==> Earlier(run.trace, i, InspectRecipients)) &&
      (run.trace[i].WriteBody? ==> Earlier(run.trace, i, WriteSubject)) &&
      (run.trace[i].SaveNew? ==> Earlier(run.trace, i, WriteBody)) &&
      (run.trace[i].VisitDrafts? ==> Earlier(run.trace, i, SaveNew(run.newKey))) &&
      (run.trace[i].ReadList? ==> Earlier(run.trace, i, VisitDrafts)) &&
      (run.trace[i].OpenCandidate? ==> (exists j | 0 <= j < i :: run.trace[j].ReadList?)) &&
      (run.trace[i].ReadCandidate? ==> (exists j | 0 <= j < i :: run.trace[j].OpenCandidate? && run.trace[j].openKey == run.trace[i].readKey)) &&
      (run.trace[i].CloseCandidate? ==> (exists j | 0 <= j < i :: run.trace[j].ReadCandidate? && run.trace[j].readKey == run.trace[i].closeKey))
  }
  ghost predicate Confined(r: Request, before: State, after: State, run: Run) {
    after.sent == before.sent &&
    (forall k | k != run.newKey ::
       (k in before.drafts <==> k in after.drafts) &&
       (k in before.drafts && k in after.drafts ==> before.drafts[k] == after.drafts[k])) &&
    (forall e | e in run.trace ::
       !(e.SendMessage? || e.AttachFile? || e.InsertLink? || e.InsertDriveFile? || e.EnableConfidential? || e.InsertSignature? || e.WriteOther?) &&
       (e.SaveNew? ==> e.savedKey == run.newKey) &&
       (e.ReadList? ==> e.visible <= r.allowedRead + {run.newKey}) &&
       (e.OpenCandidate? ==> e.openKey in r.allowedRead + {run.newKey}) &&
       (e.ReadCandidate? ==> e.readKey in r.allowedRead + {run.newKey}) &&
       (e.CloseCandidate? ==> e.closeKey in r.allowedRead + {run.newKey})) &&
    (forall i, j | 0 <= i < |run.trace| && 0 <= j < |run.trace| && run.trace[i].SaveNew? && run.trace[j].SaveNew? :: i == j)
  }
  ghost predicate Successful(r: Request, after: State, run: Run, out: Result) {
    out.Succeeded? ==>
      ValidInput(r) && Accepted(r, run) && out.created &&
      out.resultKey == run.newKey && out.resultKey in after.drafts &&
      after.drafts[out.resultKey] == Draft(r.toAddrs, r.ccAddrs, r.bccAddrs, r.subject, r.body) &&
      out.resultSubject == r.subject &&
      (set a | a in out.recipientAddrs :: a) == RequestedRecipients(r) &&
      out.draftUrl == "https://mail.google.com/mail/u/0/#drafts/" + out.resultKey.token &&
      out.resultKey in run.subjectMatches && |Matching(run, r, after)| == 1 &&
      SaveNew(run.newKey) in run.trace &&
      (exists i | 0 <= i < |run.trace| :: run.trace[i].ReadList? && run.newKey in run.trace[i].visible)
  }
  ghost predicate FailureBranches(r: Request, after: State, run: Run, out: Result) {
    (!ValidInput(r) <==> (out.Failed? && out.error == BadRequest)) &&
    (!ValidInput(r) ==> |run.trace| == 0) &&
    (out.Failed? && out.error == BadRecipient ==> !Accepted(r, run)) &&
    (out.Failed? && out.error == Ambiguous ==> |Matching(run, r, after)| > 1) &&
    (out.Failed? && out.error == NotFound ==> |run.subjectMatches| == 0)
  }
  ghost predicate Contract(r: Request, before: State, after: State, run: Run, out: Result) {
    Requires(r, before, run) && Ordered(run) && Confined(r, before, after, run) &&
    Successful(r, after, run, out) && FailureBranches(r, after, run, out)
  }
}
