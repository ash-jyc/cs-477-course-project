// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/auth_state/google_auth_state.py

module Contract_google_auth_state_ef89f15f {

  // Abstract observations describe the caller-owned page during this invocation; they are not a browser implementation.
  datatype Request = Request(url: string, waitTimeout: int)
  datatype Result = AuthKnown(signedIn: bool) | AuthUnknown(errorCode: string)
  datatype PageState = PageState(pageId: string, browserId: string, profileId: string, browserOpen: bool, currentUrl: string, accountSettings: map<string, string>)
  datatype PageEffect = Navigate(navPage: string, navUrl: string) | Delay(waitPage: string, waitMs: int) | Inspect(inspectPage: string)
  datatype AccountObservation = AccountObservation(atMs: int, observedPage: string, observedProfile: string, navRendered: bool, accountVisible: bool, signInVisible: bool)
  datatype Effects = Effects(events: seq<PageEffect>, observations: seq<AccountObservation>, elapsedMs: int)

  // Nonempty URL and nonnegative timeout are inferred input-domain conditions, not source validation.
  ghost predicate Requires(q: Request, before: PageState) {
    q.url != "" && q.waitTimeout >= 0 && before.browserOpen
  }

  ghost predicate EventOnPage(ev: PageEffect, pageId: string) {
    if ev.Navigate? then ev.navPage == pageId
    else if ev.Delay? then ev.waitPage == pageId && ev.waitMs >= 0
    else ev.inspectPage == pageId
  }

  ghost predicate TraceFor(q: Request, before: PageState, e: Effects) {
    |e.events| > 0 && e.events[0].Navigate? &&
    e.events[0].navPage == before.pageId && e.events[0].navUrl == q.url &&
    e.elapsedMs >= 0 &&
    (forall i | 0 <= i < |e.events| :: EventOnPage(e.events[i], before.pageId)) &&
    (forall i | 1 <= i < |e.events| :: !e.events[i].Navigate?) &&
    (forall i | 0 <= i < |e.observations| ::
       e.observations[i].observedPage == before.pageId &&
       e.observations[i].observedProfile == before.profileId &&
       0 <= e.observations[i].atMs <= q.waitTimeout &&
       e.observations[i].atMs <= e.elapsedMs &&
       ((e.observations[i].accountVisible || e.observations[i].signInVisible) ==> e.observations[i].navRendered)) &&
    (forall i | 1 <= i < |e.observations| ::
       e.observations[i-1].atMs <= e.observations[i].atMs)
  }

  ghost predicate Frame(q: Request, before: PageState, after: PageState) {
    after.pageId == before.pageId && after.browserId == before.browserId &&
    after.profileId == before.profileId && after.browserOpen &&
    after.currentUrl == q.url && after.accountSettings == before.accountSettings
  }

  ghost predicate Decisive(o: AccountObservation) {
    o.navRendered && (o.accountVisible || o.signInVisible)
  }

  ghost predicate FirstDecision(obs: seq<AccountObservation>, i: int) {
    0 <= i < |obs| && Decisive(obs[i]) &&
    (forall j | 0 <= j < i :: !Decisive(obs[j]))
  }

  // The first decisive inspection determines the result. Account control takes precedence
  // when both indicators are visible in that inspection, as in source lines 52-55.
  ghost predicate Contract(q: Request, before: PageState, after: PageState, r: Result, e: Effects) {
    Requires(q, before) && TraceFor(q, before, e) && Frame(q, before, after) &&
    (
      (r.AuthKnown? && r.signedIn &&
       (exists i | 0 <= i < |e.observations| ::
          FirstDecision(e.observations, i) && i == |e.observations| - 1 &&
          e.observations[i].accountVisible)) ||
      (r.AuthKnown? && !r.signedIn &&
       (exists i | 0 <= i < |e.observations| ::
          FirstDecision(e.observations, i) && i == |e.observations| - 1 &&
          !e.observations[i].accountVisible && e.observations[i].signInVisible)) ||
      (r.AuthUnknown? && r.errorCode == "authentication_state_unknown" &&
       e.elapsedMs >= q.waitTimeout &&
       (forall i | 0 <= i < |e.observations| :: !Decisive(e.observations[i])))
    )
  }
}
