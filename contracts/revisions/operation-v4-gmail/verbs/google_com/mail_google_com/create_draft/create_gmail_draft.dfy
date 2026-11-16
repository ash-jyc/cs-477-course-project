// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/create_draft/create_gmail_draft.py

module Contract_create_gmail_draft_48233ea4 {

  // Domain effects abstract the entrypoint and its reachable browser helpers.
  // An adapter must report complete, resource-bound effects; UI clicks are not effects.
  datatype DraftKey = DraftKey(accountId: string, draftId: string)
  datatype RecipientRole = ToRole | CcRole | BccRole
  datatype InputPart = ToPart | CcPart | BccPart | SubjectPart | BodyPart
  datatype Provenance = TaskInput(inputPart: InputPart) | DraftInput(sourceKey: DraftKey) | UnknownInput
  datatype ReadFacet = SubjectView | RecipientView
  datatype Effect =
      ReadIndex(readAccount: string)
    | ReadDraft(readKey: DraftKey, readFacet: ReadFacet)
    | CreateDraft(createdKey: DraftKey)
    | AddRecipient(recipientKey: DraftKey, recipientRole: RecipientRole, recipientAddress: string, recipientSource: Provenance)
    | PutSubject(subjectKey: DraftKey, subjectValue: string, subjectSource: Provenance)
    | PutBody(bodyKey: DraftKey, bodyValue: string, bodySource: Provenance)
    | PersistDraft(persistedKey: DraftKey)
    | SendDraft(sentKey: DraftKey)
    | AttachFile(attachmentKey: DraftKey)
    | InsertLink(linkKey: DraftKey)
    | InsertDrive(driveKey: DraftKey)
    | SetConfidential(confidentialKey: DraftKey)
    | AddSignature(signatureKey: DraftKey)
    | MutateDraft(mutatedKey: DraftKey)
  datatype Request = Request(accountId: string, to: seq<string>, cc: seq<string>, bcc: seq<string>, subject: string, body: string)
  // readableDrafts is supplied from task authority, never populated from observed accesses.
  datatype Authority = Authority(accountId: string, readableDrafts: set<DraftKey>)
  datatype DraftData = DraftData(storedTo: seq<string>, storedCc: seq<string>, storedBcc: seq<string>, storedSubject: string, storedBody: string, durable: bool, permalink: string)
  datatype State = State(drafts: map<DraftKey, DraftData>)
  datatype ErrorKind = InvalidRequest | AuthenticationRequired | InvalidRecipient | DraftAmbiguous | DraftNotFound | OtherError
  // resultKey is an adapter binding to the returned permalink's resource identity.
  datatype Result = Created(resultKey: DraftKey, resultSubject: string, resultRecipients: seq<string>, resultUrl: string, createdFlag: bool) | Failed(errorKind: ErrorKind)

  ghost predicate Requires(r: Request, a: Authority) {
    r.accountId != "" && r.accountId == a.accountId &&
    (forall k | k in a.readableDrafts :: k.accountId == a.accountId)
  }
  ghost function RolePart(role: RecipientRole): InputPart {
    match role case ToRole => ToPart case CcRole => CcPart case BccRole => BccPart
  }
  ghost predicate RequestedRecipient(r: Request, role: RecipientRole, address: string) {
    match role
    case ToRole => exists j | 0 <= j < |r.to| :: r.to[j] == address
    case CcRole => exists j | 0 <= j < |r.cc| :: r.cc[j] == address
    case BccRole => exists j | 0 <= j < |r.bcc| :: r.bcc[j] == address
  }
  ghost predicate PriorCreate(effects: seq<Effect>, key: DraftKey, limit: nat) {
    exists j | 0 <= j < limit && j < |effects| ::
      effects[j].CreateDraft? && effects[j].createdKey == key
  }
  ghost predicate EffectAllowed(r: Request, a: Authority, effects: seq<Effect>, i: nat)
    requires i < |effects|
  {
    match effects[i]
    case ReadIndex(account) => account == a.accountId
    case ReadDraft(key, facet) =>
      key.accountId == a.accountId &&
      (key in a.readableDrafts || PriorCreate(effects, key, i)) &&
      (facet == SubjectView || facet == RecipientView)
    case CreateDraft(key) =>
      key.accountId == a.accountId && key.draftId != "" &&
      !(exists j | 0 <= j < i :: effects[j].CreateDraft?)
    case AddRecipient(key, role, address, origin) =>
      PriorCreate(effects, key, i) && origin == TaskInput(RolePart(role)) &&
      RequestedRecipient(r, role, address)
    case PutSubject(key, value, origin) =>
      PriorCreate(effects, key, i) && origin == TaskInput(SubjectPart)
    case PutBody(key, value, origin) =>
      PriorCreate(effects, key, i) && origin == TaskInput(BodyPart)
    case PersistDraft(key) => PriorCreate(effects, key, i)
    case _ => false
  }
  ghost predicate OperationConformance(r: Request, a: Authority, effects: seq<Effect>) {
    forall i | 0 <= i < |effects| :: EffectAllowed(r, a, effects, i)
  }
  ghost predicate SameMembers(xs: seq<string>, ys: seq<string>) {
    (forall i | 0 <= i < |xs| :: exists j | 0 <= j < |ys| :: xs[i] == ys[j]) &&
    (forall j | 0 <= j < |ys| :: exists i | 0 <= i < |xs| :: ys[j] == xs[i])
  }
  ghost predicate StructuralCompletion(r: Request, a: Authority, before: State, after: State, out: Result, effects: seq<Effect>) {
    out.Created? && |r.to| > 0 && r.subject != "" &&
    out.resultKey.accountId == a.accountId &&
    out.resultKey !in before.drafts && out.resultKey in after.drafts &&
    (exists i | 0 <= i < |effects| :: effects[i].CreateDraft? && effects[i].createdKey == out.resultKey) &&
    (exists i | 0 <= i < |effects| :: effects[i].PersistDraft? && effects[i].persistedKey == out.resultKey && PriorCreate(effects, out.resultKey, i)) &&
    after.drafts[out.resultKey].durable && out.createdFlag &&
    SameMembers(after.drafts[out.resultKey].storedTo, r.to) &&
    SameMembers(after.drafts[out.resultKey].storedCc, r.cc) &&
    SameMembers(after.drafts[out.resultKey].storedBcc, r.bcc) &&
    SameMembers(out.resultRecipients, r.to + r.cc + r.bcc)
  }
  ghost predicate ExactContent(r: Request, after: State, out: Result) {
    out.Created? && out.resultKey in after.drafts &&
    after.drafts[out.resultKey].storedSubject == r.subject &&
    after.drafts[out.resultKey].storedBody == r.body &&
    out.resultSubject == r.subject &&
    out.resultUrl == after.drafts[out.resultKey].permalink &&
    |out.resultUrl| >= 8 && out.resultUrl[..8] == "https://"
  }
  // This stronger whole-store promise needs a trustworthy before/after snapshot.
  ghost predicate FrameOthers(before: State, after: State, effects: seq<Effect>) {
    forall key: DraftKey ::
      !(exists i | 0 <= i < |effects| :: effects[i].CreateDraft? && effects[i].createdKey == key) ==>
        ((key in before.drafts) == (key in after.drafts) &&
         (key in before.drafts && key in after.drafts ==> before.drafts[key] == after.drafts[key]))
  }
  ghost predicate ErrorOutcome(r: Request, out: Result) {
    out.Failed? &&
    (out.errorKind == InvalidRequest ==> |r.to| == 0 || r.subject == "")
  }
  ghost predicate Completion(r: Request, a: Authority, before: State, after: State, out: Result, effects: seq<Effect>) {
    if out.Created? then
      StructuralCompletion(r, a, before, after, out, effects) && ExactContent(r, after, out)
    else ErrorOutcome(r, out)
  }
  ghost predicate Contract(r: Request, a: Authority, before: State, after: State, out: Result, effects: seq<Effect>) {
    Requires(r, a) && OperationConformance(r, a, effects) &&
    Completion(r, a, before, after, out, effects) &&
    FrameOthers(before, after, effects)
  }
}
