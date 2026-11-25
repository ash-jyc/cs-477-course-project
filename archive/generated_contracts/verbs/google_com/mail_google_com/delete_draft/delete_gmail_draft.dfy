// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/mail_google_com/delete_draft/delete_gmail_draft.py

module Contract_delete_gmail_draft_95b6f680 {

  // Abstract state records editable drafts by signed-in account and legacy ID.
  // UI locators, browser attachment, and retry timing are outside this model.
  datatype Subject = NoSubject | HasSubject(subjectText: string)
  datatype Account = SignedOut | SignedIn(signedInAccount: string)
  datatype DraftKey = DraftKey(keyAccount: string, keyLegacyId: string)
  datatype Draft = Draft(visibleSubject: Subject)
  datatype Request = Request(draftUrl: string)
  datatype Result = Result(subject: Subject, deleted: bool)
  datatype Outcome = Returned(returned: Result) | InvalidDraftUrl | AuthenticationRequired | VerificationFailed | ExecutionFailed
  datatype State = State(profileId: string, session: Account, drafts: map<DraftKey, Draft>, conversations: map<string, string>, trash: set<string>, sentMessages: seq<string>)
  datatype Effects = Effects(openedDialogs: set<DraftKey>, discardClicks: set<DraftKey>, verifiedAbsent: set<DraftKey>, visitedDrafts: bool, messageDeleteClicks: set<DraftKey>, sentByVerb: set<string>, deletedMessages: set<string>, deletedConversations: set<string>, emptiedTrash: bool)

  ghost predicate HexChar(c: char) {
    ('0' <= c && c <= '9') || ('a' <= c && c <= 'f') || ('A' <= c && c <= 'F')
  }
  ghost predicate HexId(id: string) {
    |id| > 0 && (forall i | 0 <= i < |id| :: HexChar(id[i]))
  }
  ghost predicate NoHash(path: string) {
    forall i | 0 <= i < |path| :: path[i] != '#'
  }
  ghost predicate MatchesUrl(url: string, id: string) {
    HexId(id) && (exists path: string, suffix: string ::
                    NoHash(path) && (suffix == "" || (|suffix| > 0 && suffix[0] == '?')) &&
                    (url == "https://mail.google.com/mail/" + path + "#drafts/" + id + suffix ||
                     url == "https://mail.google.com/mail/" + path + "#draft/" + id + suffix))
  }
  ghost predicate ValidDraftUrl(url: string) {
    exists id: string :: MatchesUrl(url, id)
  }
  ghost predicate Requires(req: Request, before: State) {
    before.profileId != ""
  }
  ghost predicate NoForbiddenEffects(before: State, after: State, fx: Effects) {
    after.profileId == before.profileId && after.session == before.session &&
    after.conversations == before.conversations && after.trash == before.trash &&
    after.sentMessages == before.sentMessages &&
    fx.messageDeleteClicks == {} && fx.sentByVerb == {} &&
    fx.deletedMessages == {} && fx.deletedConversations == {} && !fx.emptiedTrash
  }
  ghost predicate OtherDraftsUnchanged(before: State, after: State, target: DraftKey) {
    forall key: DraftKey | key != target ::
      (key in before.drafts <==> key in after.drafts) &&
      (key in before.drafts && key in after.drafts ==> before.drafts[key] == after.drafts[key])
  }
  ghost predicate NoDraftAction(before: State, after: State, fx: Effects) {
    after == before && fx.openedDialogs == {} &&
    fx.discardClicks == {} && fx.verifiedAbsent == {}
  }
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, fx: Effects) {
    Requires(req, before) && NoForbiddenEffects(before, after, fx) &&
    (if !ValidDraftUrl(req.draftUrl) then
       outcome.InvalidDraftUrl? && NoDraftAction(before, after, fx)
     else if before.session.SignedOut? then
       outcome.AuthenticationRequired? && NoDraftAction(before, after, fx)
     else
       before.session.SignedIn? && (exists target: DraftKey ::
                                      target.keyAccount == before.session.signedInAccount &&
                                      MatchesUrl(req.draftUrl, target.keyLegacyId) &&
                                      OtherDraftsUnchanged(before, after, target) &&
                                      (if target !in before.drafts then
                                         outcome.Returned? && !outcome.returned.deleted &&
                                         outcome.returned.subject.NoSubject? && fx.visitedDrafts &&
                                         NoDraftAction(before, after, fx)
                                       else
                                         target in before.drafts && (
                                           (outcome.Returned? && outcome.returned.deleted &&
                                            outcome.returned.subject == before.drafts[target].visibleSubject &&
                                            target !in after.drafts && fx.visitedDrafts &&
                                            fx.openedDialogs == {target} && fx.discardClicks == {target} &&
                                            fx.verifiedAbsent == {target}) ||
                                           (outcome.VerificationFailed? && fx.visitedDrafts &&
                                            fx.openedDialogs == {target} && fx.discardClicks == {target} &&
                                            fx.verifiedAbsent == {}) ||
                                           (outcome.ExecutionFailed? && fx.openedDialogs <= {target} &&
                                            fx.discardClicks <= {target} && fx.verifiedAbsent == {})))))
  }
}
