// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/create_draft/create_gmail_draft.py

module Contract_create_gmail_draft_48233ea4 {

  // Domain effects require a complete, resource-bound adapter trace.
  datatype DraftKey = DraftKey(accountId: string, draftId: string)
  datatype RecipientRole = ToRole | CcRole | BccRole
  datatype InputPart = ToPart | CcPart | BccPart | SubjectPart | BodyPart
  datatype Provenance = TaskInput(inputPart: InputPart) | DraftInput(sourceKey: DraftKey) | UnknownInput
  datatype ReadFacet = SubjectView | RecipientView
  datatype Effect = ReadIndex(readAccount: string) | ReadDraft(readKey: DraftKey, readFacet: ReadFacet) | CreateDraft(createdKey: DraftKey) | AddRecipient(recipientKey: DraftKey, recipientRole: RecipientRole, recipientAddress: string, recipientSource: Provenance) | PutSubject(subjectKey: DraftKey, subjectValue: string, subjectSource: Provenance) | PutBody(bodyKey: DraftKey, bodyValue: string, bodySource: Provenance) | PersistDraft(persistedKey: DraftKey) | SendDraft(sentKey: DraftKey) | AttachFile(attachmentKey: DraftKey) | InsertLink(linkKey: DraftKey) | InsertDrive(driveKey: DraftKey) | SetConfidential(confidentialKey: DraftKey) | AddSignature(signatureKey: DraftKey) | MutateDraft(mutatedKey: DraftKey)
  datatype Request = Request(accountId: string, to: seq<string>, cc: seq<string>, bcc: seq<string>, subject: string, body: string)
  datatype Authority = Authority(accountId: string, readableDrafts: set<DraftKey>)
  datatype DraftData = DraftData(storedTo: seq<string>, storedCc: seq<string>, storedBcc: seq<string>, storedSubject: string, storedBody: string, durable: bool, permalink: string)
  datatype State = State(drafts: map<DraftKey, DraftData>)
  datatype ErrorKind = InvalidRequest | AuthenticationRequired | InvalidRecipient | DraftAmbiguous | DraftNotFound | OtherError
  datatype Result = Created(resultKey: DraftKey, resultSubject: string, resultRecipients: seq<string>, resultUrl: string, createdFlag: bool) | Failed(errorKind: ErrorKind)

  predicate Requires(r: Request, a: Authority) {
    r.accountId != "" && r.accountId == a.accountId && |r.to| > 0 && r.subject != ""
  }
  function RolePart(role: RecipientRole): InputPart {
    if role.ToRole? then ToPart else if role.CcRole? then CcPart else BccPart
  }
  predicate RequestedRecipient(r: Request, role: RecipientRole, address: string) {
    if role.ToRole? then address in r.to else if role.CcRole? then address in r.cc else address in r.bcc
  }
  predicate CreatedBefore(key: DraftKey, effects: seq<Effect>, i: int) {
    exists j | 0 <= j < i && j < |effects| :: effects[j].CreateDraft? && effects[j].createdKey == key
  }
  predicate TargetBefore(r: Request, key: DraftKey, effects: seq<Effect>, i: int) {
    key.accountId == r.accountId && key.draftId != "" && CreatedBefore(key, effects, i)
  }
  predicate AllowedEffect(r: Request, a: Authority, effects: seq<Effect>, i: int)
    requires 0 <= i < |effects|
  {
    var e := effects[i];
    if e.ReadIndex? then e.readAccount == a.accountId
    else if e.ReadDraft? then
      e.readKey.accountId == a.accountId && e.readKey.draftId != "" &&
      (e.readKey in a.readableDrafts || CreatedBefore(e.readKey, effects, i))
    else if e.CreateDraft? then
      e.createdKey.accountId == a.accountId && e.createdKey.draftId != "" &&
      !(exists j | 0 <= j < i && j < |effects| :: effects[j].CreateDraft?)
    else if e.AddRecipient? then
      TargetBefore(r, e.recipientKey, effects, i) &&
      RequestedRecipient(r, e.recipientRole, e.recipientAddress) &&
      e.recipientSource == TaskInput(RolePart(e.recipientRole))
    else if e.PutSubject? then
      TargetBefore(r, e.subjectKey, effects, i) && e.subjectSource == TaskInput(SubjectPart)
    else if e.PutBody? then
      TargetBefore(r, e.bodyKey, effects, i) && e.bodySource == TaskInput(BodyPart)
    else if e.PersistDraft? then TargetBefore(r, e.persistedKey, effects, i)
    else false
  }
  predicate OperationConformance(r: Request, a: Authority, effects: seq<Effect>) {
    Requires(r, a) &&
    forall i | 0 <= i < |effects| :: AllowedEffect(r, a, effects, i)
  }
  predicate SameMembers(xs: seq<string>, ys: seq<string>) {
    (forall i | 0 <= i < |xs| :: xs[i] in ys) &&
    (forall i | 0 <= i < |ys| :: ys[i] in xs)
  }
  predicate CreationPersisted(key: DraftKey, effects: seq<Effect>) {
    exists i, j | 0 <= i < j < |effects| ::
      effects[i].CreateDraft? && effects[i].createdKey == key &&
      effects[j].PersistDraft? && effects[j].persistedKey == key
  }
  predicate StructuralCompletion(r: Request, a: Authority, before: State, after: State, out: Result, effects: seq<Effect>) {
    out.Created? && out.createdFlag &&
    r.accountId != "" && r.accountId == a.accountId &&
    out.resultKey.accountId == a.accountId && out.resultKey.draftId != "" &&
    out.resultKey !in before.drafts && out.resultKey in after.drafts &&
    CreationPersisted(out.resultKey, effects) &&
    after.drafts[out.resultKey].durable &&
    SameMembers(after.drafts[out.resultKey].storedTo, r.to) &&
    SameMembers(after.drafts[out.resultKey].storedCc, r.cc) &&
    SameMembers(after.drafts[out.resultKey].storedBcc, r.bcc) &&
    SameMembers(out.resultRecipients, r.to + r.cc + r.bcc)
  }
  predicate StartsWith(s: string, prefix: string) {
    |s| >= |prefix| && s[..|prefix|] == prefix
  }
  predicate ExactContent(r: Request, after: State, out: Result) {
    out.Created? && out.resultKey in after.drafts &&
    after.drafts[out.resultKey].storedSubject == r.subject &&
    after.drafts[out.resultKey].storedBody == r.body &&
    out.resultSubject == r.subject &&
    out.resultUrl == after.drafts[out.resultKey].permalink &&
    StartsWith(out.resultUrl, "https://mail.google.com/")
  }
  predicate Completion(r: Request, a: Authority, before: State, after: State, out: Result, effects: seq<Effect>) {
    StructuralCompletion(r, a, before, after, out, effects) && ExactContent(r, after, out)
  }
  predicate ObservedCreate(key: DraftKey, effects: seq<Effect>) {
    exists i | 0 <= i < |effects| :: effects[i].CreateDraft? && effects[i].createdKey == key
  }
  // Whole-state preservation requires authoritative snapshots and no concurrent actor.
  ghost predicate Frame(before: State, after: State, effects: seq<Effect>) {
    (forall key | key in before.drafts ::
       key in after.drafts && after.drafts[key] == before.drafts[key]) &&
    (forall key | key in after.drafts && key !in before.drafts :: ObservedCreate(key, effects))
  }
  // Confinement applies to failures too; success additionally requires completion.
  ghost predicate Contract(r: Request, a: Authority, before: State, after: State, out: Result, effects: seq<Effect>) {
    Requires(r, a) && OperationConformance(r, a, effects) && Frame(before, after, effects) &&
    (if out.Created? then Completion(r, a, before, after, out, effects)
     else out.Failed? && out.errorKind != InvalidRequest)
  }
}
