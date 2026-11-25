// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/Ourlook_com/outlook_office_com__calendar_day/outlook_list_day_events.py

module Contract_outlook_list_day_events_48f32272 {

  // Cards model the rendered Day-view snapshot. Browser control and DOM parsing are abstracted by State and Card.
  datatype Request = Request()
  datatype Event = Event(title: string, startTime: string, endTime: string, location: string, organizer: string, online: bool, allDay: bool)
  datatype Result = Result(date: string, userDisplayName: string, events: seq<Event>, totalEvents: int)
  datatype CardKind = Timed(startText: string, endText: string, startMinute: int) | AllDay | Filler | OtherCard
  datatype Card = Card(ariaLabel: string, cardTitle: string, cardKind: CardKind, cardLocation: string, locationKey: string, cardOrganizer: string, organizerKey: string, hasOnlineIcon: bool)
  datatype State = State(accountId: string, signedIn: bool, today: string, storedEvents: map<string, seq<Event>>, selectedCalendars: seq<string>, filters: seq<string>, detailOpen: bool, browserOpen: bool, pageUrl: string, viewedDate: string, userName: string, userKey: string, mainCards: seq<Card>, dayLoaded: bool)
  datatype Effect = NavigateDay(targetUrl: string) | ReadDom | Login | OpenEvent | ChangeEvent | RespondEvent | ChangeCalendar | ChangeFilter | CloseBrowser
  datatype Outcome = Succeeded(value: Result) | Failed(reason: string)

  ghost predicate SubstringAt(haystack: string, needle: string, i: int) {
    0 <= i && i + |needle| <= |haystack| && haystack[i..i + |needle|] == needle
  }
  ghost predicate Contains(haystack: string, needle: string) {
    exists i {:trigger SubstringAt(haystack, needle, i)} :: SubstringAt(haystack, needle, i)
  }
  ghost predicate LocationOnline(lowerLocation: string) {
    Contains(lowerLocation, "teams meeting") || Contains(lowerLocation, "microsoft teams") ||
    Contains(lowerLocation, "skype meeting") || Contains(lowerLocation, "teams.microsoft.com") ||
    Contains(lowerLocation, "skype:")
  }
  ghost predicate IsEvent(c: Card) {
    c.cardTitle != "" && (c.cardKind.Timed? || c.cardKind.AllDay?)
  }
  ghost function EventOf(c: Card, user: string, userKey: string): Event {
    Event(c.cardTitle,
          if c.cardKind.Timed? then c.cardKind.startText else "",
          if c.cardKind.Timed? then c.cardKind.endText else "",
          c.cardLocation,
          if c.cardOrganizer == "" || (user != "" && c.organizerKey == userKey) then "You" else c.cardOrganizer,
          c.hasOnlineIcon || LocationOnline(c.locationKey), c.cardKind.AllDay?)
  }
  ghost predicate Eligible(s: State, i: int) {
    0 <= i < |s.mainCards| && IsEvent(s.mainCards[i]) &&
    (forall j | 0 <= j < i :: !IsEvent(s.mainCards[j]) || s.mainCards[j].ariaLabel != s.mainCards[i].ariaLabel)
  }
  ghost function SortMinute(c: Card, i: int): int {
    if c.cardKind.Timed? && 0 <= c.cardKind.startMinute < 1440 then c.cardKind.startMinute else 1440 + i
  }
  ghost predicate Precedes(a: Card, ai: int, b: Card, bi: int) {
    if a.cardKind.AllDay? then (!b.cardKind.AllDay? || ai < bi)
    else if b.cardKind.AllDay? then false
    else SortMinute(a, ai) < SortMinute(b, bi) ||
         (SortMinute(a, ai) == SortMinute(b, bi) && ai < bi)
  }
  ghost predicate ListedExactly(s: State, r: Result) {
    exists ids: seq<int> ::
      |ids| == |r.events| &&
      (forall j | 0 <= j < |ids| ::
         0 <= ids[j] < |s.mainCards| && Eligible(s, ids[j]) &&
         r.events[j] == EventOf(s.mainCards[ids[j]], s.userName, s.userKey)) &&
      (forall i | 0 <= i < |s.mainCards| && Eligible(s, i) ::
         exists j | 0 <= j < |ids| :: ids[j] == i) &&
      (forall j, k | 0 <= j < k < |ids| ::
         0 <= ids[j] < |s.mainCards| && 0 <= ids[k] < |s.mainCards| &&
         ids[j] != ids[k] && Precedes(s.mainCards[ids[j]], ids[j], s.mainCards[ids[k]], ids[k]))
  }
  ghost predicate Requires(req: Request, before: State) {
    before.browserOpen && before.signedIn && before.accountId != "" && before.today != ""
  }
  ghost predicate Frame(before: State, after: State) {
    before.accountId == after.accountId && before.signedIn == after.signedIn &&
    before.today == after.today && before.storedEvents == after.storedEvents &&
    before.selectedCalendars == after.selectedCalendars && before.filters == after.filters &&
    before.detailOpen == after.detailOpen && before.browserOpen == after.browserOpen
  }
  ghost predicate AllowedEffect(e: Effect) {
    e.ReadDom? || (e.NavigateDay? && e.targetUrl == "https://outlook.office.com/calendar/view/day")
  }
  ghost predicate Success(before: State, after: State, r: Result, effects: seq<Effect>) {
    after.dayLoaded && after.viewedDate == before.today &&
    (after.pageUrl == "https://outlook.office.com/calendar/view/day" ||
     after.pageUrl == "https://outlook.cloud.microsoft/calendar/view/day") &&
    (exists i | 0 <= i < |effects| :: effects[i].NavigateDay?) &&
    (exists i | 0 <= i < |effects| :: effects[i].ReadDom?) &&
    r.date == after.viewedDate && r.userDisplayName == after.userName &&
    r.totalEvents == |r.events| && ListedExactly(after, r)
  }
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, effects: seq<Effect>) {
    Requires(req, before) && Frame(before, after) &&
    (forall i | 0 <= i < |effects| :: AllowedEffect(effects[i])) &&
    (if outcome.Succeeded? then Success(before, after, outcome.value, effects)
     else outcome.reason != "")
  }
}
