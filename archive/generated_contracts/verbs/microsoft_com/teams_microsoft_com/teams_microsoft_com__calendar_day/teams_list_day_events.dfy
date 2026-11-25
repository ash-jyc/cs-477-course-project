// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/teams_microsoft_com/teams_microsoft_com__calendar_day/teams_list_day_events.py

module Contract_teams_list_day_events_95be5c33 {

  // Cards and time tokens are parsed observations of the Teams Day view, not browser implementations.
  datatype Request = TeamsListDayEventsRequest
  datatype CardKind = Timed | AllDay | WorkingHours | OtherCard
  datatype TimeToken = TimeToken(verbatim: string, hour12: int, minute: int, pm: bool)
  datatype JoinControl = JoinControl(visible: bool, ariaWords: seq<string>, textWords: seq<string>)
  datatype Card = Card(aria: string, kind: CardKind, title: string, start: TimeToken, finish: TimeToken, organizer: string, organizerKey: string, rawStatus: string, statusKey: string, controls: seq<JoinControl>)
  datatype TeamsCalendarEvent = TeamsCalendarEvent(title: string, startTime: string, endTime: string, organizer: string, hasJoinButton: bool, responseStatus: string, rawStatusText: string, isAllDay: bool)
  datatype Observation = Ready(accountId: string, viewedDate: string, userName: string, userNameKey: string, cards: seq<Card>) | FrameUnavailable | DayUnavailable | ExtractionError(message: string)
  datatype Result = Listed(date: string, userDisplayName: string, events: seq<TeamsCalendarEvent>, totalEvents: int) | Failed(reason: string)
  datatype UIAction = NavigateTeams | ChooseWebApp | SelectCalendarTab | SelectDayView | ReadDom | ClickJoin | RespondInvitation | CreateEvent | EditEvent | OpenEventPeek | ChangeCalendarFilter | CloseBrowser
  datatype State = Snapshot(sessionId: string, signedIn: bool, accountId: string, calendarData: map<string, seq<string>>, productData: map<string, string>, selectedFilter: string, selectedView: string, selectedTab: string, pageUrl: string)
  datatype Effect = Effect(actions: seq<UIAction>, origins: seq<int>)

  ghost predicate Requires(req: Request, before: State) {
    before.signedIn && before.accountId != "" && before.accountId in before.calendarData
  }

  ghost predicate IsEvent(c: Card) { c.kind == Timed || c.kind == AllDay }

  ghost predicate FirstEvent(cards: seq<Card>, i: int) {
    0 <= i < |cards| && IsEvent(cards[i]) &&
    (forall j | 0 <= j < i :: cards[j].aria != cards[i].aria)
  }

  // Word sequences represent case-folded lexical words; adjacent entries in a phrase are whitespace-separated.
  ghost predicate JoinWords(words: seq<string>) {
    (|words| > 0 && words[0] == "join") ||
    (exists i | 0 <= i && i + 1 < |words| ::
       words[i] == "join" &&
       (words[i + 1] == "meeting" || words[i + 1] == "teams" ||
        words[i + 1] == "now" || words[i + 1] == "event" || words[i + 1] == "with"))
  }

  ghost predicate HasJoin(c: Card) {
    exists i | 0 <= i < |c.controls| ::
      c.controls[i].visible &&
      (JoinWords(c.controls[i].ariaWords) || JoinWords(c.controls[i].textWords))
  }

  ghost function ResponseStatus(c: Card): string {
    if c.statusKey == "tentative" then "tentative"
    else if c.statusKey == "declined" then "declined"
    else if c.statusKey == "busy" || c.statusKey == "out of office" ||
            c.statusKey == "working elsewhere" then "accepted"
    else "none"
  }

  ghost function EventFrom(c: Card, userNameKey: string): TeamsCalendarEvent {
    TeamsCalendarEvent(c.title,
                       if c.kind == AllDay then "" else c.start.verbatim,
                       if c.kind == AllDay then "" else c.finish.verbatim,
                       if c.organizer == "" || (userNameKey != "" && c.organizerKey == userNameKey)
                       then "You" else c.organizer,
                       HasJoin(c), ResponseStatus(c), c.rawStatus, c.kind == AllDay)
  }

  ghost function MinuteOfDay(t: TimeToken): int {
    ((t.hour12 % 12) + (if t.pm then 12 else 0)) * 60 + t.minute
  }

  ghost predicate ComesBefore(left: Card, li: int, right: Card, ri: int) {
    (left.kind == AllDay && right.kind == Timed) ||
    (left.kind == AllDay && right.kind == AllDay && li < ri) ||
    (left.kind == Timed && right.kind == Timed &&
     (MinuteOfDay(left.start) < MinuteOfDay(right.start) ||
      (MinuteOfDay(left.start) == MinuteOfDay(right.start) && li < ri)))
  }

  ghost predicate Allowed(a: UIAction) {
    a == NavigateTeams || a == ChooseWebApp || a == SelectCalendarTab ||
    a == SelectDayView || a == ReadDom
  }

  // Persistent Teams/Outlook data and the account are framed; navigation and view selection may change UI state.
  ghost predicate Contract(req: Request, before: State, after: State, obs: Observation, result: Result, effect: Effect) {
    Requires(req, before) &&
    after.sessionId == before.sessionId && after.accountId == before.accountId &&
    after.calendarData == before.calendarData && after.productData == before.productData &&
    after.selectedFilter == before.selectedFilter &&
    (forall i | 0 <= i < |effect.actions| :: Allowed(effect.actions[i])) &&
    (forall i, j | 0 <= i < j < |effect.actions| ::
       !(effect.actions[i] == SelectDayView && effect.actions[j] == SelectDayView)) &&
    (obs.Ready? ==>
       result.Listed? && obs.accountId == before.accountId &&
       after.selectedView == "Day" && after.selectedTab == "Calendar" &&
       result.date == obs.viewedDate && result.userDisplayName == obs.userName &&
       result.totalEvents == |result.events| && |effect.origins| == |result.events| &&
       (forall k | 0 <= k < |effect.origins| ::
          FirstEvent(obs.cards, effect.origins[k]) &&
          result.events[k] == EventFrom(obs.cards[effect.origins[k]], obs.userNameKey)) &&
       (forall i | 0 <= i < |obs.cards| && FirstEvent(obs.cards, i) ::
          exists k | 0 <= k < |effect.origins| :: effect.origins[k] == i) &&
       (forall k, m | 0 <= k < m < |effect.origins| ::
          ComesBefore(obs.cards[effect.origins[k]], effect.origins[k],
                      obs.cards[effect.origins[m]], effect.origins[m]))) &&
    (!obs.Ready? ==> result.Failed? && |effect.origins| == 0)
  }
}
