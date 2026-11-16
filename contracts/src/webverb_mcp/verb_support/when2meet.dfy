// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: src/webverb_mcp/verb_support/when2meet.py

module Contract_when2meet_1b1d5e9c {

// Typed values begin after browser extraction and text parsing; those boundaries are not simulated here.
datatype Weekday = Sunday | Monday | Tuesday | Wednesday | Thursday | Friday | Saturday
datatype Mode = SpecificDates | DaysOfWeek
datatype Date = Date(year: int, month: int, day: int)
datatype Day = CalendarDay(dateValue: Date) | WeeklyDay(weekdayValue: Weekday)
datatype Slot = Slot(day: Day, minute: int, epoch: int, displayLabel: string, availableIds: set<int>)
datatype Interval = Interval(day: Day, startMinute: int, endMinute: int)
datatype Schedule = Schedule(mode: Mode, dates: set<Date>, weekdays: set<Weekday>, earliestMinute: int, latestMinute: int)
datatype Event = Event(eventId: int, eventCode: string, eventUrl: string, title: string, timezone: string, people: map<int, string>, availableIds: set<int>, slots: seq<Slot>)
datatype SiteState = Snapshot(events: map<int, Event>, supportedZones: set<string>)
datatype CreateRequest = CreateRequest(name: string, mode: Mode, possibilities: seq<Day>, earliestHour: int, latestHour: int, timezone: string)
datatype CreateResult = Created(event: Event) | CreationFailed(reason: string)
datatype LoadResult = Loaded(event: Event) | LoadFailed(reason: string)
datatype CreateEffect = NoCreation | AddedEvent(eventId: int)
datatype Check<T> = Ok(value: T) | Reject(reason: string)

ghost function weekday_number(day: Weekday): int {
  match day { case Sunday => 0 case Monday => 1 case Tuesday => 2
              case Wednesday => 3 case Thursday => 4 case Friday => 5 case Saturday => 6 }
}
ghost function weekday_values(values: seq<Weekday>): seq<int> {
  seq(|values|, i requires 0 <= i < |values| => weekday_number(values[i]))
}
ghost function weekday_order(day: Weekday): int { (weekday_number(day) + 6) % 7 }
ghost predicate OrderedWeekdays(values: seq<Weekday>) {
  forall i | 0 <= i < |values| - 1 :: weekday_order(values[i]) < weekday_order(values[i + 1])
}
ghost predicate validate_weekdays(values: seq<Weekday>, output: seq<Weekday>) {
  OrderedWeekdays(output) &&
  (forall day: Weekday :: (day in output) <==> (day in values))
}
ghost function MonthLength(year: int, month: int): int {
  if month == 2 then (if year % 4 == 0 && (year % 100 != 0 || year % 400 == 0) then 29 else 28)
  else if month == 4 || month == 6 || month == 9 || month == 11 then 30 else 31
}
ghost predicate ValidDate(value: Date) {
  value.year >= 1 && 1 <= value.month <= 12 && 1 <= value.day <= MonthLength(value.year, value.month)
}
ghost predicate DateBefore(a: Date, b: Date) {
  a.year < b.year ||
  (a.year == b.year && (a.month < b.month || (a.month == b.month && a.day < b.day)))
}
ghost predicate OrderedDates(values: seq<Date>) {
  forall i | 0 <= i < |values| - 1 :: DateBefore(values[i], values[i + 1])
}
ghost predicate validate_dates(values: seq<Date>, outcome: Check<seq<Date>>) {
  match outcome {
    case Ok(output) =>
      (forall value | value in values :: ValidDate(value)) && OrderedDates(output) &&
      (forall value: Date :: (value in output) <==> (value in values))
    case Reject(_) => exists value | value in values :: !ValidDate(value)
  }
}
ghost function DayMode(day: Day): Mode {
  match day { case CalendarDay(_) => SpecificDates case WeeklyDay(_) => DaysOfWeek }
}
ghost predicate CreateInputsValid(req: CreateRequest, state: SiteState) {
  req.name != "" && |req.possibilities| > 0 &&
  0 <= req.earliestHour <= 23 && 1 <= req.latestHour <= 24 &&
  req.earliestHour < req.latestHour && req.timezone in state.supportedZones
}
ghost predicate CreateFrame(before: SiteState, after: SiteState, effect: CreateEffect) {
  after.supportedZones == before.supportedZones &&
  match effect {
    case NoCreation => after.events == before.events
    case AddedEvent(id) =>
      id !in before.events && id in after.events &&
      (forall prior | prior in before.events ::
        prior in after.events && after.events[prior] == before.events[prior]) &&
      (forall current | current in after.events :: current == id || current in before.events)
  }
}
ghost predicate create_event(req: CreateRequest, before: SiteState, after: SiteState, result: CreateResult, effect: CreateEffect) {
  CreateFrame(before, after, effect) &&
  match result {
    case Created(event) =>
      CreateInputsValid(req, before) && effect == AddedEvent(event.eventId) &&
      event.eventId in after.events && after.events[event.eventId] == event &&
      event.title == req.name && event.timezone == req.timezone
    case CreationFailed(_) =>
      !CreateInputsValid(req, before) ==> effect == NoCreation
  }
}
ghost predicate load_event(eventId: int, eventCode: string, eventUrl: string, timezone: string, before: SiteState, after: SiteState, result: LoadResult) {
  after == before &&
  match result {
    case Loaded(event) =>
      eventId in before.events && event == before.events[eventId] &&
      event.eventId == eventId && event.eventCode == eventCode && event.eventUrl == eventUrl &&
      |event.slots| > 0 && (timezone == "" || event.timezone == timezone)
    case LoadFailed(_) => true
  }
}
ghost predicate participant_id(event: Event, name: string, outcome: Check<int>) {
  match outcome {
    case Ok(id) =>
      name != "" && id in event.people && event.people[id] == name &&
      (forall other | other in event.people && event.people[other] == name :: other == id)
    case Reject(_) =>
      name == "" ||
      !(exists id | id in event.people :: event.people[id] == name) ||
      (exists a, b | a in event.people && b in event.people && a != b ::
        event.people[a] == name && event.people[b] == name)
  }
}
ghost predicate Summarizable(slots: seq<Slot>) {
  |slots| > 0 && (forall i | 0 <= i < |slots| :: DayMode(slots[i].day) == DayMode(slots[0].day))
}
ghost predicate summarize_schedule(slots: seq<Slot>, outcome: Check<Schedule>) {
  match outcome {
    case Ok(summary) =>
      Summarizable(slots) && summary.mode == DayMode(slots[0].day) &&
      (forall d: Date :: (d in summary.dates) <==>
        (exists i | 0 <= i < |slots| :: slots[i].day == CalendarDay(d))) &&
      (forall d: Weekday :: (d in summary.weekdays) <==>
        (exists i | 0 <= i < |slots| :: slots[i].day == WeeklyDay(d))) &&
      (forall i | 0 <= i < |slots| ::
        summary.earliestMinute <= slots[i].minute && slots[i].minute + 15 <= summary.latestMinute) &&
      (exists i | 0 <= i < |slots| :: summary.earliestMinute == slots[i].minute) &&
      (exists i | 0 <= i < |slots| :: summary.latestMinute == slots[i].minute + 15)
    case Reject(_) => !Summarizable(slots)
  }
}
ghost predicate SlotBoundary(slots: seq<Slot>, day: Day, minute: int) {
  exists i | 0 <= i < |slots| ::
    slots[i].day == day && (minute == slots[i].minute || minute == slots[i].minute + 15)
}
ghost predicate ValidInterval(slots: seq<Slot>, interval: Interval) {
  SlotBoundary(slots, interval.day, interval.startMinute) &&
  SlotBoundary(slots, interval.day, interval.endMinute) &&
  interval.startMinute < interval.endMinute
}
ghost predicate expand_intervals(slots: seq<Slot>, intervals: seq<Interval>, outcome: Check<set<int>>) {
  match outcome {
    case Ok(indexes) =>
      |slots| > 0 && (forall interval | interval in intervals :: ValidInterval(slots, interval)) &&
      (forall i: int :: (i in indexes) <==>
        (0 <= i < |slots| &&
         (exists interval | interval in intervals ::
           interval.day == slots[i].day &&
           interval.startMinute <= slots[i].minute < interval.endMinute)))
    case Reject(_) =>
      |slots| == 0 || (exists interval | interval in intervals :: !ValidInterval(slots, interval))
  }
}
ghost predicate Adjacent(slots: seq<Slot>, i: int) {
  0 <= i && i + 1 < |slots| &&
  slots[i].day == slots[i + 1].day && slots[i].minute + 15 == slots[i + 1].minute
}
ghost predicate Run(slots: seq<Slot>, indexes: set<int>, first: int, last: int) {
  0 <= first <= last < |slots| &&
  (forall k | first <= k <= last :: k in indexes && (k == last || Adjacent(slots, k))) &&
  (first == 0 || first - 1 !in indexes || !Adjacent(slots, first - 1)) &&
  (last + 1 == |slots| || last + 1 !in indexes || !Adjacent(slots, last))
}
ghost predicate intervals_for_indexes(slots: seq<Slot>, indexes: set<int>, output: seq<Interval>) {
  (forall interval | interval in output ::
    (exists first, last | Run(slots, indexes, first, last) ::
      interval == Interval(slots[first].day, slots[first].minute, slots[last].minute + 15))) &&
  (forall first, last | Run(slots, indexes, first, last) ::
    Interval(slots[first].day, slots[first].minute, slots[last].minute + 15) in output) &&
  (forall i | 0 <= i < |output| - 1 ::
    output[i].startMinute <= output[i + 1].startMinute || output[i].day != output[i + 1].day)
}
}
