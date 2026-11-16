// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/hotcrp_com/get_paper/hotcrp_get_paper.py

module Contract_hotcrp_get_paper_be3fd74d {

  // Abstract records describe the requested submission and page outcome, not browser markup.
  // Sessions represent the effective signed-in account for each HotCRP host.
  datatype OptionalText = NoText | SomeText(contents: string)
  datatype PaperKey = Key(keyHost: string, keyNumber: int)
  datatype AccessKey = Access(accountId: string, accessPaper: PaperKey)
  datatype PaperData = StoredPaper(storedTitle: string, storedAbstract: OptionalText, storedField: OptionalText, storedTopics: seq<string>)
  datatype Request = GetPaper(requestSite: string, requestPaperId: int)
  datatype PaperResult = PaperResult(resultSite: string, resultPaperId: int, resultTitle: string, resultAbstract: OptionalText, resultField: OptionalText, resultTopics: seq<string>)
  datatype Result = GotPaper(paperResult: PaperResult) | AuthenticationRequired | PaperNotFound | UnexpectedPage
  datatype State = Snapshot(sessions: map<string, string>, submissions: map<PaperKey, PaperData>, permissions: set<AccessKey>)
  datatype PageView = SignInWall | MissingOrForbidden | SubmissionView(viewedPaper: PaperData) | MalformedPage
  // The only modeled action is reading the requested page; no author lookup or write exists.
  datatype Effect = ReadPaperPage(protocol: string, destination: PaperKey, profile: OptionalText, pageObservation: PageView)

  ghost predicate BareHost(host: string) {
    |host| > 0 &&
    (forall i | 0 <= i < |host| ::
       host[i] != '/' && host[i] != ':' && host[i] != '?' && host[i] != '#' && host[i] != ' ')
  }

  ghost predicate Requires(req: Request) {
    BareHost(req.requestSite)
  }

  ghost predicate ObservationConsistent(req: Request, before: State, eff: Effect) {
    var key := Key(req.requestSite, req.requestPaperId);
    eff.profile == (if req.requestSite in before.sessions
                    then SomeText(before.sessions[req.requestSite]) else NoText) &&
    (eff.pageObservation.SignInWall? ==> req.requestSite !in before.sessions) &&
    (eff.pageObservation.MissingOrForbidden? ==>
       req.requestSite in before.sessions &&
       (key !in before.submissions ||
        Access(before.sessions[req.requestSite], key) !in before.permissions)) &&
    (eff.pageObservation.SubmissionView? ==>
       req.requestSite in before.sessions &&
       key in before.submissions &&
       Access(before.sessions[req.requestSite], key) in before.permissions &&
       eff.pageObservation.viewedPaper == before.submissions[key])
  }

  ghost predicate Contract(req: Request, before: State, after: State, result: Result, eff: Effect) {
    Requires(req) &&
    after == before &&
    eff.protocol == "https" &&
    eff.destination == Key(req.requestSite, req.requestPaperId) &&
    ObservationConsistent(req, before, eff) &&
    (eff.pageObservation.SignInWall? ==> result.AuthenticationRequired?) &&
    (eff.pageObservation.MissingOrForbidden? ==> result.PaperNotFound?) &&
    (eff.pageObservation.MalformedPage? ==> result.UnexpectedPage?) &&
    (eff.pageObservation.SubmissionView? ==>
       result.GotPaper? &&
       result.paperResult == PaperResult(
         req.requestSite, req.requestPaperId,
         eff.pageObservation.viewedPaper.storedTitle,
         eff.pageObservation.viewedPaper.storedAbstract,
         eff.pageObservation.viewedPaper.storedField,
         eff.pageObservation.viewedPaper.storedTopics))
  }
}
