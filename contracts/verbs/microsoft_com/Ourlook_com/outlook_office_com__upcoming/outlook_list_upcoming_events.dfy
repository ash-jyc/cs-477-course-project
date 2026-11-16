// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/Ourlook_com/outlook_office_com__upcoming/outlook_list_upcoming_events.py

module Contract_outlook_list_upcoming_events_e0354ec8 {

  // Card and Day are parsed, loaded browser observations. Raw aria parsing and timing are outside this model.
  // Inference: days[0] is client-local today; later entries are successive calendar days.
  datatype Request = Request(daysAhead: int, maxResults: int)
  datatype Event = Event(title: string, start: string, end: string, location: string, organizer: string, isOnlineMeeting: bool, responseStatus: string)
  datatype Result = Result(daysAhead: int, maxResults: int, userDisplayName: string, startDate: string, endDate: string, events: seq<Event>, totalEvents: int)
  datatype Card = IgnoredCard(ignoredAria: string) | EventCard(aria: string, cardTitle: string, dateText: string, startTime: string, endTime: string, cardLocation: string, locationKey: string, rawOrganizer: string, organizerKey: string, iconText: set<string>, showAsKey: string, allDay: bool, minuteRank: int)
  datatype Day = Day(toolbarDate: string, cards: seq<Card>, sortedIndices: seq<int>, sortedEvents: seq<Event>)
  datatype State = State(accountId: string, displayName: string, displayNameKey: string, days: seq<Day>, selectedCalendars: set<string>, viewedOffset: int, viewKind: string, detailsOpen: bool, dayFallbackNeeded: bool)
  datatype Action = NavigateDayUrl | ClickDayView | ClickToday | ClickNextDay | ClickEventCard | OpenDetails | SwitchCalendar | WriteOutlook | CloseBrowser
  datatype Outcome = Success(value: Result) | InvalidInput(message: string) | Failed(message: string)
  ghost function Aria(c: Card): string { if c.EventCard? then c.aria else c.ignoredAria }
  ghost predicate ContainsText(s: string, needle: string)
    decreases |s|
  { |needle| <= |s| && (s[0..|needle|] == needle || (|s| > 0 && ContainsText(s[1..], needle))) }
  ghost predicate Eligible(d: Day, i: int) {
    0 <= i < |d.cards| && d.cards[i].EventCard? &&
    (forall j: int | 0 <= j < i :: !d.cards[j].EventCard? || Aria(d.cards[j]) != Aria(d.cards[i]))
  }
  ghost function OrganizerName(c: Card, userKey: string): string
    requires c.EventCard?
  { if c.rawOrganizer == "" || (userKey != "" && c.organizerKey == userKey) then "You" else c.rawOrganizer }
  ghost function Response(c: Card, userKey: string): string
    requires c.EventCard?
  {
    if OrganizerName(c, userKey) == "You" then "none"
    else if c.showAsKey == "tentative" then "tentative"
    else if c.showAsKey == "busy" || c.showAsKey == "out of office" || c.showAsKey == "working elsewhere" || c.showAsKey == "away" then "accepted"
    else "none"
  }
  ghost predicate Online(c: Card)
    requires c.EventCard?
  {
    ContainsText(c.locationKey, "teams meeting") || ContainsText(c.locationKey, "microsoft teams") ||
    ContainsText(c.locationKey, "skype meeting") || ContainsText(c.locationKey, "teams.microsoft.com") ||
    ContainsText(c.locationKey, "skype:") ||
    (exists t: string | t in c.iconText :: ContainsText(t, "teams") || ContainsText(t, "skype") || ContainsText(t, "onlinemeeting") || ContainsText(t, "online meeting"))
  }
  ghost function EventFromCard(c: Card, userKey: string): Event
    requires c.EventCard?
  { Event(c.cardTitle, if c.allDay then c.dateText else c.dateText + ", " + c.startTime,
          if c.allDay then "" else c.endTime, c.cardLocation, OrganizerName(c, userKey), Online(c), Response(c, userKey)) }
  ghost predicate BeforeInDay(d: Day, i: int, j: int)
    requires 0 <= i < |d.cards| && 0 <= j < |d.cards| && d.cards[i].EventCard? && d.cards[j].EventCard?
  {
    if d.cards[i].allDay then (if d.cards[j].allDay then i < j else true)
    else if d.cards[j].allDay then false
    else d.cards[i].minuteRank < d.cards[j].minuteRank || (d.cards[i].minuteRank == d.cards[j].minuteRank && i < j)
  }
  ghost predicate WellFormedDay(d: Day, userKey: string) {
    d.toolbarDate != "" && |d.sortedIndices| == |d.sortedEvents| &&
    (forall k: int | 0 <= k < |d.sortedIndices| ::
       Eligible(d, d.sortedIndices[k]) && d.sortedEvents[k] == EventFromCard(d.cards[d.sortedIndices[k]], userKey)) &&
    (forall i: int | 0 <= i < |d.cards| ::
       Eligible(d, i) <==> (exists k: int | 0 <= k < |d.sortedIndices| :: d.sortedIndices[k] == i)) &&
    (forall a: int, b: int | 0 <= a < b < |d.sortedIndices| :: BeforeInDay(d, d.sortedIndices[a], d.sortedIndices[b]))
  }
  ghost predicate Requires(req: Request, before: State) {
    forall i: int | 0 <= i < |before.days| :: WellFormedDay(before.days[i], before.displayNameKey)
  }
  ghost function AllEvents(ds: seq<Day>): seq<Event> {
    if |ds| == 0 then [] else ds[0].sortedEvents + AllEvents(ds[1..])
  }
  ghost function Capped(ds: seq<Day>, cap: int): seq<Event>
    requires cap >= 0
  { if |AllEvents(ds)| <= cap then AllEvents(ds) else AllEvents(ds)[0..cap] }
  ghost predicate Frame(before: State, after: State) {
    after.accountId == before.accountId && after.displayName == before.displayName &&
    after.displayNameKey == before.displayNameKey && after.days == before.days &&
    after.selectedCalendars == before.selectedCalendars && after.detailsOpen == before.detailsOpen &&
    after.dayFallbackNeeded == before.dayFallbackNeeded
  }
  ghost predicate AllowedEffects(effects: seq<Action>) {
    forall i: int | 0 <= i < |effects| :: effects[i] == NavigateDayUrl || effects[i] == ClickDayView || effects[i] == ClickToday || effects[i] == ClickNextDay
  }
  ghost predicate NavigationPlan(before: State, last: int, effects: seq<Action>) {
    0 <= last && effects == [NavigateDayUrl] +
                            (if before.dayFallbackNeeded then [ClickDayView] else []) +
                            (if before.viewedOffset != 0 then [ClickToday] else []) + seq(last, i => ClickNextDay)
  }
  ghost predicate Successful(req: Request, before: State, after: State, r: Result, effects: seq<Action>) {
    req.maxResults > 0 && Frame(before, after) && after.viewKind == "day" &&
    (exists last: int ::
       0 <= last <= req.daysAhead && last < |before.days| &&
       (last == 0 || |AllEvents(before.days[0..last])| < req.maxResults) &&
       (last == req.daysAhead || |AllEvents(before.days[0..last + 1])| >= req.maxResults) &&
       after.viewedOffset == last && NavigationPlan(before, last, effects) &&
       r.daysAhead == req.daysAhead && r.maxResults == req.maxResults &&
       r.userDisplayName == before.displayName && r.startDate == before.days[0].toolbarDate &&
       r.endDate == before.days[last].toolbarDate &&
       r.events == Capped(before.days[0..last + 1], req.maxResults) && r.totalEvents == |r.events|)
  }
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, effects: seq<Action>) {
    Requires(req, before) &&
    (if req.daysAhead < 0 || req.maxResults <= 0 then
       outcome.InvalidInput? && after == before && effects == []
     else Frame(before, after) && AllowedEffects(effects) &&
          (if outcome.Success? then Successful(req, before, after, outcome.value, effects)
           else outcome.Failed?))
  }
}
