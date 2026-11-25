// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/create_draft/create_gmail_draft.py

module Contract_create_gmail_draft_48233ea4 {

  // Drafts model durable Gmail content. UI navigation and recipient-chip mechanics remain abstract.
  datatype Request = Request(to: seq<string>, cc: seq<string>, bcc: seq<string>, subject: string, body: string)
  datatype Result = Result(subject: string, recipients: seq<string>, draftUrl: string, created: bool)
  datatype Draft = Draft(owner: string, to: seq<string>, cc: seq<string>, bcc: seq<string>, subject: string, body: string)
  datatype State = State(account: string, signedIn: bool, acceptedRecipients: set<string>, drafts: map<string, Draft>)
  datatype Effect = Effect(createdIds: set<string>, savedAndClosedIds: set<string>, sentIds: set<string>, attachmentIds: set<string>, insertedLinks: set<string>, driveFileIds: set<string>, confidentialIds: set<string>, signatureIds: set<string>)
  datatype Error = InvalidRequest | AuthenticationRequired | InvalidRecipient | DraftAmbiguous | DraftNotFound | OperationalFailure
  datatype Outcome = Success(value: Result) | Failure(error: Error)

  ghost function AllRecipients(r: Request): seq<string> { r.to + r.cc + r.bcc }
  ghost function DraftRecipients(d: Draft): seq<string> { d.to + d.cc + d.bcc }
  ghost function AddressSet(xs: seq<string>): set<string> { set i | 0 <= i < |xs| :: xs[i] }
  ghost predicate ValidInput(r: Request) { |r.to| > 0 && r.subject != "" }
  ghost predicate Accepted(s: State, r: Request) {
    forall i | 0 <= i < |AllRecipients(r)| :: AllRecipients(r)[i] in s.acceptedRecipients
  }
  ghost function MatchingIds(s: State, r: Request): set<string> {
    set id | id in s.drafts && s.drafts[id].owner == s.account &&
             s.drafts[id].subject == r.subject &&
             AddressSet(DraftRecipients(s.drafts[id])) == AddressSet(AllRecipients(r)) :: id
  }
  ghost predicate Requires(r: Request, before: State) { before.account != "" }

  // Opening a draft for inspection does not change its modeled durable content.
  ghost predicate Frame(before: State, after: State, effects: Effect) {
    after.account == before.account &&
    (forall id | id in before.drafts :: id in after.drafts && after.drafts[id] == before.drafts[id]) &&
    (forall id: string :: (id in effects.createdIds <==> id in after.drafts && id !in before.drafts)) &&
    (forall id | id in effects.createdIds :: id in after.drafts && after.drafts[id].owner == before.account)
  }
  ghost predicate ForbiddenEffectsAbsent(effects: Effect) {
    effects.sentIds == {} && effects.attachmentIds == {} &&
    effects.insertedLinks == {} && effects.driveFileIds == {} &&
    effects.confidentialIds == {} && effects.signatureIds == {}
  }
  ghost predicate SuccessfulCreation(r: Request, before: State, after: State, value: Result, effects: Effect) {
    |effects.createdIds| == 1 && |MatchingIds(after, r)| == 1 &&
    value.created && value.subject == r.subject &&
    AddressSet(value.recipients) == AddressSet(AllRecipients(r)) &&
    (exists id | id in effects.createdIds ::
       id in MatchingIds(after, r) &&
       after.drafts[id] == Draft(before.account, r.to, r.cc, r.bcc, r.subject, r.body) &&
       id in effects.savedAndClosedIds &&
       value.draftUrl == "https://mail.google.com/mail/u/0/#drafts/" + id)
  }
  ghost predicate FailureCase(r: Request, after: State, error: Error, effects: Effect) {
    (error == DraftAmbiguous ==> |MatchingIds(after, r)| > 1 && |effects.createdIds| == 1) &&
    (error == DraftNotFound ==> |effects.createdIds| > 0) &&
    (error == DraftAmbiguous || error == DraftNotFound || error == OperationalFailure)
  }
  ghost predicate Contract(r: Request, before: State, after: State, outcome: Outcome, effects: Effect) {
    Requires(r, before) && Frame(before, after, effects) && ForbiddenEffectsAbsent(effects) &&
    (if !ValidInput(r) then
       outcome.Failure? && outcome.error == InvalidRequest
     else if !before.signedIn then
       outcome.Failure? && outcome.error == AuthenticationRequired
     else if !Accepted(before, r) then
       outcome.Failure? && outcome.error == InvalidRecipient
     else if outcome.Success? then
       SuccessfulCreation(r, before, after, outcome.value, effects)
     else
       FailureCase(r, after, outcome.error, effects))
  }
}
