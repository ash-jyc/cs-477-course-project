// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/when2meet_com/create_event_weekly/create_event_weekly.py
include "../../../src/webverb_mcp/verb_support/when2meet.dfy"
module Contract_create_event_weekly_16470037 {
  import D0 = Contract_when2meet_1b1d5e9c
  // Browser actions are abstracted by D0.create_event; this module specifies their domain effects.
  // WeeklyFailed represents an exception, since the Python function has no error result.
  datatype Request = Request(requestName: string, requestedDays: seq<string>, firstHour: int, lastHour: int, requestedZone: string)
  datatype Result = WeeklyCreated(resultName: string, resultUrl: string, resultId: int, resultCode: string, resultDays: seq<string>, resultFirstHour: int, resultLastHour: int, resultZone: string) | WeeklyFailed(failureReason: string)
  datatype Visibility = Public | Private
  datatype WeeklyPlan = WeeklyPlan(planDays: set<D0.Weekday>, planFirstHour: int, planLastHour: int, planZone: string, planVisibility: Visibility)
  datatype State = State(site: D0.SiteState, weeklyPlans: map<int, WeeklyPlan>)

  ghost predicate FullName(value: string) {
    value == "Sunday" || value == "Monday" || value == "Tuesday" ||
    value == "Wednesday" || value == "Thursday" || value == "Friday" || value == "Saturday"
  }
  ghost function AsWeekday(value: string): D0.Weekday {
    if value == "Monday" then D0.Monday else if value == "Tuesday" then D0.Tuesday
    else if value == "Wednesday" then D0.Wednesday else if value == "Thursday" then D0.Thursday
    else if value == "Friday" then D0.Friday else if value == "Saturday" then D0.Saturday else D0.Sunday
  }
  ghost function AsName(value: D0.Weekday): string {
    if value == D0.Sunday then "Sunday" else if value == D0.Monday then "Monday"
    else if value == D0.Tuesday then "Tuesday" else if value == D0.Wednesday then "Wednesday"
    else if value == D0.Thursday then "Thursday" else if value == D0.Friday then "Friday" else "Saturday"
  }
  ghost function WeekdayNames(xs: seq<D0.Weekday>): seq<string> { seq(|xs|, i requires 0 <= i < |xs| => AsName(xs[i])) }

  ghost predicate Requires(req: Request, before: State) {
    req.requestName != "" && |req.requestedDays| > 0 &&
    (forall i | 0 <= i < |req.requestedDays| :: FullName(req.requestedDays[i])) &&
    0 <= req.firstHour <= 23 && req.firstHour < req.lastHour <= 24 &&
    req.requestedZone in before.site.supportedZones
  }
  ghost predicate Parsed(req: Request, typed: seq<D0.Weekday>) {
    |typed| == |req.requestedDays| &&
    (forall i | 0 <= i < |typed| :: typed[i] == AsWeekday(req.requestedDays[i]))
  }
  // D0 uses typed days; this relation bridges Python's numeric weekday values.
  ghost predicate Possibilities(normalized: seq<D0.Weekday>, choices: seq<D0.Day>) {
    |choices| == |normalized| &&
    (forall i | 0 <= i < |choices| ::
       choices[i] == D0.WeeklyDay(normalized[i]) &&
       D0.weekday_values(normalized)[i] == D0.weekday_number(normalized[i]))
  }
  ghost predicate PlanMatches(req: Request, normalized: seq<D0.Weekday>, state: State, id: int) {
    id in state.weeklyPlans &&
    (forall day: D0.Weekday :: (day in state.weeklyPlans[id].planDays) <==> (day in normalized)) &&
    state.weeklyPlans[id].planFirstHour == req.firstHour &&
    state.weeklyPlans[id].planLastHour == req.lastHour &&
    state.weeklyPlans[id].planZone == req.requestedZone &&
    state.weeklyPlans[id].planVisibility == Public
  }
  ghost predicate WeeklySlots(req: Request, normalized: seq<D0.Weekday>, event: D0.Event) {
    (forall i | 0 <= i < |event.slots| ::
       exists day: D0.Weekday :: event.slots[i].day == D0.WeeklyDay(day) &&
                                 day in normalized && req.firstHour * 60 <= event.slots[i].minute < req.lastHour * 60) &&
    (forall day | day in normalized ::
       exists i | 0 <= i < |event.slots| :: event.slots[i].day == D0.WeeklyDay(day))
  }
  ghost predicate WeeklyFrame(before: State, after: State, effect: D0.CreateEffect) {
    if effect == D0.NoCreation then after.weeklyPlans == before.weeklyPlans
    else exists id: int :: effect == D0.AddedEvent(id) &&
                           (forall prior | prior in before.weeklyPlans ::
                              prior in after.weeklyPlans && after.weeklyPlans[prior] == before.weeklyPlans[prior]) &&
                           (forall current | current in after.weeklyPlans :: current == id || current in before.weeklyPlans)
  }
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effect: D0.CreateEffect) {
    Requires(req, before) &&
    (exists typed: seq<D0.Weekday>, normalized: seq<D0.Weekday>,
       choices: seq<D0.Day>, helperResult: D0.CreateResult ::
       Parsed(req, typed) && D0.validate_weekdays(typed, normalized) &&
       Possibilities(normalized, choices) &&
       D0.create_event(D0.CreateRequest(req.requestName, D0.DaysOfWeek, choices,
                                        req.firstHour, req.lastHour, req.requestedZone),
                       before.site, after.site, helperResult, effect) &&
       WeeklyFrame(before, after, effect) &&
       (if result.WeeklyCreated? then
          (exists event: D0.Event :: helperResult == D0.Created(event) &&
                                     effect == D0.AddedEvent(result.resultId) && result.resultId == event.eventId &&
                                     result.resultName == event.title && result.resultName == req.requestName &&
                                     result.resultUrl == event.eventUrl && result.resultCode == event.eventCode &&
                                     result.resultDays == WeekdayNames(normalized) &&
                                     result.resultFirstHour == req.firstHour && result.resultLastHour == req.lastHour && result.resultZone == req.requestedZone &&
                                     PlanMatches(req, normalized, after, result.resultId) && WeeklySlots(req, normalized, event))
        else helperResult == D0.CreationFailed(result.failureReason)))
  }
}
