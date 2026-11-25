// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/calendar_google_com/list_meetings/google_meet_list_meetings.py
include "../../../../src/webverb_mcp/verb_support/google_meet.dfy"
module Contract_google_meet_list_meetings_8f03270a {
  import D0 = Contract_google_meet_3b7ff3c5
  // CalendarState models stored events and observed day rows. Browser navigation and timezone conversion remain outside this abstraction.
  datatype Request = Request(requestedDay: string, accountIndex: int, maxEvents: int)
  datatype MeetingItem = MeetingItem(eventId: string, eventUrl: string, meetingTitle: string, meetUrl: string, calendarText: string)
  datatype Result = ListSuccess(returnedDay: string, items: seq<MeetingItem>, calendarEvents: int, scannedEvents: int, truncated: bool) | LoginRequired
  datatype State = State(calendar: D0.CalendarState, uiLanguage: string)

  ghost predicate Requires(req: Request, before: State) {
    D0.ListRequires(req.requestedDay, req.accountIndex, req.maxEvents, before.calendar) &&
    before.uiLanguage == "English"
  }

  ghost function SupportResult(req: Request, result: Result): D0.ListResult {
    match result
    case LoginRequired => D0.ListLogin
    case ListSuccess(day, items, count, scanned, cut) =>
      D0.Listed(day,
                seq(|items|, i requires 0 <= i < |items| =>
                  D0.Summary(D0.EventKey(req.accountIndex, items[i].eventId),
                             items[i].meetingTitle, items[i].meetUrl, items[i].calendarText)),
                count, scanned, cut)
  }

  // The helper summary omits eventUrl; bind it to the same stored account event here.
  ghost predicate ReturnedUrls(req: Request, before: State, result: Result) {
    match result
    case LoginRequired => true
    case ListSuccess(_, items, _, _, _) =>
      forall i | 0 <= i < |items| ::
        D0.EventKey(req.accountIndex, items[i].eventId) in before.calendar.events &&
        items[i].eventUrl == before.calendar.events[D0.EventKey(req.accountIndex, items[i].eventId)].eventUrl
  }

  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effects: D0.Effect) {
    Requires(req, before) &&
    D0.list_meetings(req.requestedDay, req.accountIndex, req.maxEvents,
                     before.calendar, after.calendar, SupportResult(req, result), effects) &&
    ReturnedUrls(req, before, result)
  }
}
