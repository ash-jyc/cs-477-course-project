// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/amazon_com/check_signed_in/check_signed_in.py

module Contract_check_signed_in_a36cadc0 {

  // Page observations are semantic abstractions. The implementation's selectors and waits are not specified here.
  datatype Request = CheckSignedInRequest
  datatype AccountIdentity = NoAccount | Account(accountId: string)
  datatype AccountData = AccountData(settings: map<string, string>, orders: seq<string>)
  datatype State = State(browserId: string, pageId: string, attached: bool, activeAccount: AccountIdentity, accounts: map<string, AccountData>)
  datatype Greeting = SignedOutGreeting | PersonalizedGreeting(personName: string) | OtherGreeting(rawText: string)
  datatype HomeView = HomeChallenge | AccountControlMissing | AccountControl(greeting: Greeting)
  datatype EmailInput = EmailVisible | EmailNotVisible
  datatype Heading = YourAccountVisible | YourAccountNotVisible
  datatype AccountView = NotVisited | AccountChallenge | SignInPage(signInHost: string, emailInput: EmailInput) | AccountRoute(routeHost: string, routePath: string, accountHeading: Heading) | OtherAccountView
  datatype Action = OpenUrl(navUrl: string) | EnterCredentials | SubmitSignIn | SignOut | PlaceOrder | ChangeAccountSetting
  datatype Effects = Effects(home: HomeView, account: AccountView, actions: seq<Action>)
  datatype Result = Checked(signedIn: bool) | AuthenticationStateUnknown

  ghost function HomeUrl(): string { "https://www.amazon.com/" }
  ghost function AccountUrl(): string { "https://www.amazon.com/gp/css/homepage.html" }

  // The supplied Page belongs to an attached browser; no signed-in state is presumed.
  ghost predicate Requires(req: Request, before: State) {
    before.attached && before.browserId != "" && before.pageId != ""
  }

  ghost predicate PersonalizedHome(h: HomeView) {
    h.AccountControl? && h.greeting.PersonalizedGreeting? && |h.greeting.personName| > 0
  }

  ghost predicate SignedOutHome(h: HomeView) {
    h.AccountControl? && h.greeting.SignedOutGreeting?
  }

  ghost predicate ConfirmedAccount(a: AccountView) {
    a.AccountRoute? && a.routeHost == "www.amazon.com" &&
    a.routePath == "/gp/css/homepage.html" && a.accountHeading.YourAccountVisible?
  }

  ghost predicate ConfirmedSignIn(a: AccountView) {
    a.SignInPage? && a.signInHost == "www.amazon.com" && a.emailInput.EmailVisible?
  }

  ghost predicate NavigationPlan(e: Effects) {
    if e.home.AccountControl? && !e.home.greeting.SignedOutGreeting? then
      e.actions == [OpenUrl(HomeUrl()), OpenUrl(AccountUrl())] && !e.account.NotVisited?
    else
      e.actions == [OpenUrl(HomeUrl())] && e.account.NotVisited?
  }

  // Only deliberate browser actions are in actions; passive redirects are represented by AccountView.
  ghost predicate ReadOnlyEffects(e: Effects) {
    forall i | 0 <= i < |e.actions| ::
      e.actions[i].OpenUrl? &&
      (e.actions[i].navUrl == HomeUrl() || e.actions[i].navUrl == AccountUrl())
  }

  ghost predicate VerifiedSignedIn(e: Effects) {
    PersonalizedHome(e.home) && ConfirmedAccount(e.account)
  }

  ghost predicate VerifiedSignedOut(e: Effects) {
    SignedOutHome(e.home) || ConfirmedSignIn(e.account)
  }

  ghost predicate Outcome(e: Effects, result: Result) {
    if VerifiedSignedIn(e) then result.Checked? && result.signedIn
    else if VerifiedSignedOut(e) then result.Checked? && !result.signedIn
    else result.AuthenticationStateUnknown?
  }

  // State contains persistent browser/account identity and account data; navigation is in Effects.
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effects: Effects) {
    Requires(req, before) && after == before && NavigationPlan(effects) &&
    ReadOnlyEffects(effects) && Outcome(effects, result)
  }
}
