// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/overleaf_com/check_signed_in/overleaf_check_signed_in.py

module Contract_overleaf_check_signed_in_dc345358 {

  // Browser observations are abstract; Playwright timing and DOM lookup mechanics are outside this model.
  datatype Request = CheckSignedInRequest
  datatype Url = Url(scheme: string, host: string, path: string)
  datatype Landmark = LogInHeading | EmailField | PasswordField
  datatype PagePhase = Loading | Settled
  datatype State = State(profileId: string, pageId: string, url: Url, phase: PagePhase, visibleLandmarks: set<Landmark>, accountSettings: map<string, string>, projectSettings: map<string, string>, projectContents: map<string, string>)
  datatype Effect = Navigate(target: Url) | WaitForSettlement | InspectRoute | InspectLoginUi
  datatype Result = Completed(signedIn: bool) | AuthenticationStateUnknownError

  ghost predicate Requires(req: Request, before: State) {
    before.profileId != "" && before.pageId != ""
  }

  ghost predicate ProjectRoute(url: Url) {
    url.host == "www.overleaf.com" &&
    (url.path == "/project" ||
     (|url.path| >= 9 && url.path[..9] == "/project/"))
  }

  ghost predicate LoginRoute(url: Url) {
    url.host == "www.overleaf.com" && url.path == "/login"
  }

  ghost predicate LoginPage(after: State) {
    LoginRoute(after.url) &&
    (LogInHeading in after.visibleLandmarks ||
     (EmailField in after.visibleLandmarks && PasswordField in after.visibleLandmarks))
  }

  ghost predicate PreservedData(before: State, after: State) {
    after.profileId == before.profileId &&
    after.pageId == before.pageId &&
    after.accountSettings == before.accountSettings &&
    after.projectSettings == before.projectSettings &&
    after.projectContents == before.projectContents
  }

  ghost predicate ReadOnlyAction(action: Effect) {
    action.WaitForSettlement? || action.InspectRoute? || action.InspectLoginUi?
  }

  ghost predicate ReadOnlyEffects(effects: seq<Effect>) {
    |effects| >= 1 &&
    effects[0] == Navigate(Url("https", "www.overleaf.com", "/project")) &&
    (forall i | 1 <= i < |effects| :: ReadOnlyAction(effects[i])) &&
    (exists i | 1 <= i < |effects| :: effects[i] == InspectRoute)
  }

  ghost predicate SettledOutcome(after: State) {
    after.phase == Settled
  }

  ghost predicate Classification(after: State, result: Result) {
    if ProjectRoute(after.url) then result == Completed(true)
    else if LoginPage(after) then result == Completed(false)
    else result == AuthenticationStateUnknownError
  }

  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effects: seq<Effect>) {
    Requires(req, before) &&
    PreservedData(before, after) &&
    ReadOnlyEffects(effects) &&
    SettledOutcome(after) &&
    Classification(after, result)
  }
}
