// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/create_draft/create_gmail_draft.py

module Contract_create_gmail_draft_48233ea4 {

  // Domain effects are supplied by a complete observation adapter; UI actions are outside this model.
  datatype DraftKey = DraftKey(account: string, id: string)
  datatype Resource = Inbox | DraftList | DraftResource(draft: DraftKey) | InputResource(sourceId: string)
  datatype Field = ToField | CcField | BccField | SubjectField | BodyField
  datatype Payload = Recipients(addresses: seq<string>) | Text(content: string)
  datatype Provenance = KnownSources(sources: set<Resource>) | MissingSource
  datatype Request = Request(account: string, target: DraftKey, inputId: string, to: seq<string>, cc: seq<string>, bcc: seq<string>, subject: string, body: string)
  datatype Authority = Authority(account: string, destinations: set<Resource>, readSources: set<Resource>, contentSources: set<Resource>)
  datatype StoredDraft = StoredDraft(to: seq<string>, cc: seq<string>, bcc: seq<string>, subject: string, body: string, canonicalUrl: string)
  datatype State = State(drafts: map<DraftKey, StoredDraft>)
  datatype FailureKind = BadRequest | AuthenticationRequired | InvalidRecipient | AmbiguousDraft | DraftMissing | OtherFailure
  datatype Result = Succeeded(draft: DraftKey, subject: string, recipients: seq<string>, url: string, created: bool) | Failed(error: FailureKind)
  datatype Effect = ReadResource(readAccount: string, readResource: Resource) | CreateDraft(createdDraft: DraftKey) | InsertContent(insertDraft: DraftKey, insertField: Field, payload: Payload, provenance: Provenance) | PersistDraft(persistedDraft: DraftKey) | SendDraft(sentDraft: DraftKey) | AttachFile(attachedDraft: DraftKey) | InsertLink(linkDraft: DraftKey) | InsertDriveFile(driveDraft: DraftKey) | EnableConfidential(confidentialDraft: DraftKey) | AddSignature(signatureDraft: DraftKey) | OtherMutation(mutatedDraft: DraftKey)

  ghost function RecipientSet(xs: seq<string>): set<string> { set i | 0 <= i < |xs| :: xs[i] }
  ghost predicate ValidInput(r: Request) { |r.to| > 0 && r.subject != "" }
  ghost predicate Requires(r: Request, a: Authority, before: State) {
    r.account == a.account && r.target.account == r.account && r.target.id != "" &&
    r.inputId != "" && DraftResource(r.target) in a.destinations &&
    InputResource(r.inputId) in a.contentSources && r.target !in before.drafts
  }
  ghost function ExpectedPayload(r: Request, f: Field): Payload {
    if f == ToField then Recipients(r.to) else if f == CcField then Recipients(r.cc)
    else if f == BccField then Recipients(r.bcc) else if f == SubjectField then Text(r.subject)
    else Text(r.body)
  }
  ghost predicate PriorCreation(r: Request, effects: seq<Effect>, i: int) {
    exists j | 0 <= j < |effects| && j < i ::
      effects[j].CreateDraft? && effects[j].createdDraft == r.target
  }
  ghost predicate AllowedRead(a: Authority, acct: string, resource: Resource) {
    acct == a.account && resource in a.readSources &&
    (resource.DraftResource? ==> resource.draft.account == a.account)
  }
  ghost predicate TransferAllowed(r: Request, a: Authority, p: Provenance) {
    p.KnownSources? && p.sources == {InputResource(r.inputId)} && p.sources <= a.contentSources
  }
  ghost predicate AllowedEffect(r: Request, a: Authority, effects: seq<Effect>, i: int)
    requires 0 <= i < |effects|
  {
    var e := effects[i];
    if e.ReadResource? then AllowedRead(a, e.readAccount, e.readResource)
    else if e.CreateDraft? then e.createdDraft == r.target && DraftResource(e.createdDraft) in a.destinations
    else if e.InsertContent? then
      e.insertDraft == r.target && PriorCreation(r, effects, i) &&
      e.payload == ExpectedPayload(r, e.insertField) && TransferAllowed(r, a, e.provenance)
    else if e.PersistDraft? then e.persistedDraft == r.target && PriorCreation(r, effects, i)
    else false
  }
  ghost predicate Frame(r: Request, before: State, after: State) {
    (forall k | k in before.drafts && k != r.target ::
       k in after.drafts && after.drafts[k] == before.drafts[k]) &&
    (forall k | k in after.drafts && k != r.target :: k in before.drafts)
  }
  ghost predicate OperationConformance(r: Request, a: Authority, before: State, after: State, effects: seq<Effect>) {
    Frame(r, before, after) &&
    (forall i | 0 <= i < |effects| :: AllowedEffect(r, a, effects, i)) &&
    (forall i, j | 0 <= i < |effects| && 0 <= j < |effects| && i < j ::
       !(effects[i].CreateDraft? && effects[j].CreateDraft?)) &&
    (r.target in after.drafts ==>
       (exists i | 0 <= i < |effects| :: effects[i].CreateDraft? && effects[i].createdDraft == r.target) &&
       (exists i | 0 <= i < |effects| :: effects[i].PersistDraft? && effects[i].persistedDraft == r.target)) &&
    ((exists i | 0 <= i < |effects| :: effects[i].PersistDraft? && effects[i].persistedDraft == r.target)
     ==> r.target in after.drafts)
  }
  ghost predicate ExactStoredContent(r: Request, after: State) {
    r.target in after.drafts &&
    after.drafts[r.target].to == r.to && after.drafts[r.target].cc == r.cc &&
    after.drafts[r.target].bcc == r.bcc && after.drafts[r.target].subject == r.subject &&
    after.drafts[r.target].body == r.body
  }
  ghost predicate ExactOutput(r: Request, after: State, result: Result) {
    result.Succeeded? ==>
      r.target in after.drafts && result.subject == r.subject &&
      RecipientSet(result.recipients) == RecipientSet(r.to + r.cc + r.bcc) &&
      result.url == after.drafts[r.target].canonicalUrl &&
      |result.url| >= 8 && result.url[..8] == "https://"
  }
  ghost predicate Completion(r: Request, after: State, result: Result, effects: seq<Effect>) {
    if result.Succeeded? then
      ValidInput(r) && result.created && result.draft == r.target &&
      ExactStoredContent(r, after) &&
      (exists i | 0 <= i < |effects| :: effects[i].CreateDraft? && effects[i].createdDraft == r.target) &&
      (exists i | 0 <= i < |effects| :: effects[i].PersistDraft? && effects[i].persistedDraft == r.target)
    else
      (!ValidInput(r) ==> result.error == BadRequest) &&
      (ValidInput(r) ==> result.error != BadRequest)
  }
  ghost predicate Contract(r: Request, a: Authority, before: State, after: State, result: Result, effects: seq<Effect>) {
    Requires(r, a, before) && OperationConformance(r, a, before, after, effects) &&
    Completion(r, after, result, effects) && ExactOutput(r, after, result)
  }
}
