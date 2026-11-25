// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/when2meet_com/create_event_specific_dates/create_event_specific_dates.py
include "../../../src/webverb_mcp/verb_support/when2meet.dfy"
module Contract_create_event_specific_dates_db66bc86 {
  import D0 = Contract_when2meet_1b1d5e9c
  // ISO parsing is modeled at this verb boundary; D0 owns date validation and event creation.
  datatype Request = Request(requestName: string, requestDates: seq<string>, requestEarliestHour: int, requestLatestHour: int, requestTimezone: string)
  datatype CreatedData = CreatedData(resultName: string, resultUrl: string, resultId: int, resultCode: string, resultDates: seq<string>, resultEarliestHour: int, resultLatestHour: int, resultTimezone: string)
  datatype Result = EventCreated(createdData: CreatedData) | DatesRejected(dateReason: string) | CreationError(createReason: string)

  ghost function DigitValue(c: char): int {
    if c == '0' then 0 else if c == '1' then 1 else if c == '2' then 2
    else if c == '3' then 3 else if c == '4' then 4 else if c == '5' then 5
    else if c == '6' then 6 else if c == '7' then 7 else if c == '8' then 8
    else if c == '9' then 9 else -1
  }
  ghost predicate ISOFields(text: string, date: D0.Date) {
    |text| == 10 && text[4] == '-' && text[7] == '-' &&
    (forall i | 0 <= i < 10 && i != 4 && i != 7 :: 0 <= DigitValue(text[i]) <= 9) &&
    date.year == 1000 * DigitValue(text[0]) + 100 * DigitValue(text[1]) + 10 * DigitValue(text[2]) + DigitValue(text[3]) &&
    date.month == 10 * DigitValue(text[5]) + DigitValue(text[6]) &&
    date.day == 10 * DigitValue(text[8]) + DigitValue(text[9])
  }
  ghost predicate ParseDates(raw: seq<string>, parsed: seq<D0.Date>) {
    |raw| == |parsed| && (forall i | 0 <= i < |raw| :: ISOFields(raw[i], parsed[i]))
  }
  ghost predicate PrintedDates(dates: seq<D0.Date>, printed: seq<string>) {
    |dates| == |printed| && (forall i | 0 <= i < |dates| :: ISOFields(printed[i], dates[i]))
  }
  ghost function CalendarDays(dates: seq<D0.Date>): seq<D0.Day> {
    seq(|dates|, i requires 0 <= i < |dates| => D0.CalendarDay(dates[i]))
  }
  ghost function CreateArgs(req: Request, dates: seq<D0.Date>): D0.CreateRequest {
    D0.CreateRequest(req.requestName, D0.SpecificDates, CalendarDays(dates),
                     req.requestEarliestHour, req.requestLatestHour, req.requestTimezone)
  }
  ghost predicate When2MeetUrl(url: string) {
    |url| >= |"https://www.when2meet.com/"| &&
    url[..|"https://www.when2meet.com/"|] == "https://www.when2meet.com/"
  }
  ghost predicate Requires(req: Request, before: D0.SiteState) {
    req.requestName != "" && |req.requestDates| > 0 &&
    0 <= req.requestEarliestHour <= 23 && 1 <= req.requestLatestHour <= 24 &&
    req.requestEarliestHour < req.requestLatestHour &&
    req.requestTimezone in before.supportedZones
  }
  ghost predicate SurveyShape(req: Request, dates: seq<D0.Date>, event: D0.Event) {
    (forall i | 0 <= i < |event.slots| ::
       event.slots[i].day in CalendarDays(dates) &&
       60 * req.requestEarliestHour <= event.slots[i].minute < 60 * req.requestLatestHour) &&
    (forall date | date in dates ::
       exists i | 0 <= i < |event.slots| :: event.slots[i].day == D0.CalendarDay(date))
  }
  ghost predicate ReturnedEvent(req: Request, data: CreatedData, dates: seq<D0.Date>, event: D0.Event) {
    PrintedDates(dates, data.resultDates) &&
    data.resultName == req.requestName && data.resultName == event.title &&
    data.resultUrl == event.eventUrl && When2MeetUrl(data.resultUrl) &&
    data.resultId == event.eventId && data.resultCode == event.eventCode && data.resultCode != "" &&
    data.resultEarliestHour == req.requestEarliestHour &&
    data.resultLatestHour == req.requestLatestHour &&
    data.resultTimezone == req.requestTimezone && data.resultTimezone == event.timezone
  }
  ghost predicate Contract(req: Request, before: D0.SiteState, after: D0.SiteState,
                           result: Result, effect: D0.CreateEffect) {
    Requires(req, before) &&
    match result {
      case EventCreated(data) =>
        exists parsed: seq<D0.Date>, dates: seq<D0.Date>, event: D0.Event ::
          ParseDates(req.requestDates, parsed) &&
          D0.validate_dates(parsed, D0.Ok(dates)) &&
          D0.create_event(CreateArgs(req, dates), before, after, D0.Created(event), effect) &&
          SurveyShape(req, dates, event) && ReturnedEvent(req, data, dates, event)
      case DatesRejected(reason) =>
        after == before && effect == D0.NoCreation &&
        (!(exists parsed: seq<D0.Date> :: ParseDates(req.requestDates, parsed)) ||
         (exists parsed: seq<D0.Date> :: ParseDates(req.requestDates, parsed) &&
                                         D0.validate_dates(parsed, D0.Reject(reason))))
      case CreationError(reason) =>
        exists parsed: seq<D0.Date>, dates: seq<D0.Date> ::
          ParseDates(req.requestDates, parsed) &&
          D0.validate_dates(parsed, D0.Ok(dates)) &&
          D0.create_event(CreateArgs(req, dates), before, after,
                          D0.CreationFailed(reason), effect)
    }
  }
}
