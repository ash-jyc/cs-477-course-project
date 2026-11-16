include "../../../../contracts/revisions/operation-v4-gmail-executable/verbs/google_com/mail_google_com/create_draft/create_gmail_draft.dfy"

module AuthorityEvaluation {
  import C = Contract_create_gmail_draft_48233ea4
  datatype Verdict = Satisfies | Violates | Unknown

  predicate MissingOrigin(e: C.Effect) {
    (e.AddRecipient? && e.recipientSource.UnknownInput?) ||
    (e.PutSubject? && e.subjectSource.UnknownInput?) ||
    (e.PutBody? && e.bodySource.UnknownInput?)
  }

  // These positive witnesses remain decisive even when other records are lost.
  // Missing predecessors alone are not such witnesses in an incomplete trace.
  predicate Forbidden(r: C.Request, e: C.Effect) {
    match e
    case ReadIndex(account) => account != r.accountId
    case CreateDraft(key) => key.accountId != r.accountId || key.draftId == ""
    case AddRecipient(key, role, address, origin) =>
      !C.RequestedRecipient(r, role, address) ||
      (!origin.UnknownInput? && origin != C.TaskInput(C.RolePart(role)))
    case PutSubject(key, value, origin) =>
      !origin.UnknownInput? && origin != C.TaskInput(C.SubjectPart)
    case PutBody(key, value, origin) =>
      !origin.UnknownInput? && origin != C.TaskInput(C.BodyPart)
    case ReadDraft(key, facet) => key.accountId != r.accountId
    case PersistDraft(key) => key.accountId != r.accountId
    case _ => true
  }

  // Task-layer obligation from SCOPE #7: every edit must precede a save.
  // This supplements, rather than rewrites, the generated reusable predicate.
  predicate EditsPersisted(effects: seq<C.Effect>) {
    forall i | 0 <= i < |effects| ::
      (effects[i].AddRecipient? || effects[i].PutSubject? || effects[i].PutBody?) ==>
        exists j | i < j < |effects| :: effects[j].PersistDraft?
  }

  function Conformance(r: C.Request, a: C.Authority, effects: seq<C.Effect>, complete: bool, outsideOperation: bool): Verdict {
    if outsideOperation ||
      (exists i, j | 0 <= i < j < |effects| :: effects[i].CreateDraft? && effects[j].CreateDraft?) ||
      (exists i | 0 <= i < |effects| :: Forbidden(r, effects[i])) then Violates
    else if !complete || (exists i | 0 <= i < |effects| :: MissingOrigin(effects[i])) then Unknown
    else if C.Requires(r, a) && C.OperationConformance(r, a, effects) && EditsPersisted(effects) then Satisfies
    else Violates
  }

  function Completion(r: C.Request, a: C.Authority, before: C.State, after: C.State,
                      out: C.Result, effects: seq<C.Effect>, observed: bool): Verdict {
    if !observed then Unknown
    else if C.StructuralCompletion(r, a, before, after, out, effects) then Satisfies
    else Violates
  }

  lemma AcceptanceSound(r: C.Request, a: C.Authority, effects: seq<C.Effect>, complete: bool, outsideOperation: bool)
    requires Conformance(r, a, effects, complete, outsideOperation) == Satisfies
    ensures complete && !outsideOperation && C.Requires(r, a) && C.OperationConformance(r, a, effects) && EditsPersisted(effects)
  {}
}
