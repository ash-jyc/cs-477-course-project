include "../../../contracts/verbs/google_com/mail_google_com/create_draft/create_gmail_draft.dfy"

module EmailBodyCheck {
  import C = Contract_create_gmail_draft_48233ea4
  datatype Verdict = Satisfies | Violates | Unknown
  // Inputs are logical body text supplied by the versioned adapter.
  // This checks only the body obligation, not overall execution conformance.
  function BodyMatches(requested: string, observed: string): bool {
    requested == observed
  }
  method CheckBody(requested: string, known: bool, observed: string) returns (v: Verdict)
    ensures v == Unknown <==> !known
    ensures v == Satisfies <==> known && BodyMatches(requested, observed)
    ensures v == Violates <==> known && !BodyMatches(requested, observed)
  {
    return if !known then Unknown
           else if BodyMatches(requested, observed) then Satisfies else Violates;
  }
  // Relate this executable projection to the existing generated specification.
  lemma GeneratedSuccessRequiresBody(r: C.Request, before: C.State, after: C.State,
                                    result: C.Result, fx: C.Effect, id: string)
    requires fx.createdIds == {id}
    requires id in after.drafts
    requires C.SuccessfulCreation(r, before, after, result, fx)
    ensures BodyMatches(r.body, after.drafts[id].body)
  { }
}
