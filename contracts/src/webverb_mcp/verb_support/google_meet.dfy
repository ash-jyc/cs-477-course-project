// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: src/webverb_mcp/verb_support/google_meet.py

module Contract_google_meet_3b7ff3c5 {

  // Durable events and observed day rows are abstract domain data; browser UI behavior stays at the adapter boundary.
  datatype EventKey = EventKey(account: int, eventId: string)
  datatype DayKey = DayKey(account: int, onDate: string)
  datatype Schedule = Schedule(startMinute: int, endMinute: int, startYear: int, zone: string, duration: int)
  datatype Meeting = Meeting(key: EventKey, eventUrl: string, title: string, startMinute: int, endMinute: int, zone: string, endZone: string, meetUrl: string, recurring: bool, calendarName: string, hasGuestsOrRooms: bool)
  datatype DayRow = DayRow(key: EventKey, calendarText: string)
  datatype DayRows = DayRows(declaredCount: int, rows: seq<DayRow>)
  datatype CalendarState = CalendarState(events: map<EventKey, Meeting>, days: map<DayKey, DayRows>, loggedIn: set<int>, online: bool, unsynced: bool, editorOpen: bool)
  datatype Effect = Effect(submissions: nat, writes: set<EventKey>, unknownOutcome: bool)
  datatype Summary = Summary(key: EventKey, title: string, meetUrl: string, calendarText: string)
  datatype GetResult = Got(meeting: Meeting) | GetLogin | GetError
  datatype ListResult = Listed(onDate: string, meetings: seq<Summary>, calendarEvents: int, scannedEvents: int, truncated: bool) | ListLogin
  datatype ScheduleRequest = ScheduleRequest(account: int, title: string, timing: Schedule)
  datatype ScheduleResult = Scheduled(meeting: Meeting) | ScheduleLogin | ScheduleRejected | ScheduleUncertain
  datatype UpdateRequest = UpdateRequest(account: int, eventId: string, expectedTitle: string, replacementTitle: string, replaceTiming: bool, timing: Schedule)
  datatype UpdateResult = Updated(meeting: Meeting) | UpdateLogin | UpdateRejected | UpdateUncertain
  datatype CancelRequest = CancelRequest(account: int, eventId: string, expectedTitle: string)
  datatype CancelResult = Cancelled(eventId: string) | CancelLogin | CancelRejected | CancelUncertain
  ghost predicate validate_account(a: int) { 0 <= a <= 9 }
  ghost predicate validate_event_id(id: string) {
    10 <= |id| <= 1024 && forall i | 0 <= i < |id| ::
      ('A' <= id[i] <= 'Z') || ('a' <= id[i] <= 'z') || ('0' <= id[i] <= '9') || id[i] == '_' || id[i] == '-'
  }
  ghost predicate validate_title(t: string) {
    1 <= |t| <= 200 && (exists i | 0 <= i < |t| :: t[i] != ' ') &&
    (forall i | 0 <= i < |t| :: t[i] >= ' ')
  }
  ghost predicate validate_schedule(s: Schedule) {
    1971 <= s.startYear <= 2098 && 1 <= s.duration <= 1440 &&
    s.startMinute >= 0 && s.endMinute == s.startMinute + s.duration && s.zone != ""
  }
  ghost predicate canonical_meet_url(url: string) {
    |url| == 36 && url[..24] == "https://meet.google.com/" && url[27] == '-' && url[32] == '-' &&
    (forall i | 24 <= i < 36 && i != 27 && i != 32 :: 'a' <= url[i] <= 'z')
  }
  ghost predicate parse_day_rows(d: DayRows) {
    d.declaredCount == |d.rows| &&
    (forall i | 0 <= i < |d.rows| :: validate_event_id(d.rows[i].key.eventId)) &&
    (forall i, j | 0 <= i < j < |d.rows| :: d.rows[i].key != d.rows[j].key)
  }
  ghost predicate Ready(b: CalendarState) { b.online && !b.unsynced && !b.editorOpen }
  ghost predicate NoWrite(b: CalendarState, a: CalendarState, e: Effect) {
    b.events == a.events && e.writes == {} && e.submissions == 0 && !e.unknownOutcome
  }
  ghost predicate FrameWrites(b: CalendarState, a: CalendarState, e: Effect) {
    forall k | k in (b.events.Keys + a.events.Keys) && !(k in e.writes) ::
      (k in b.events <==> k in a.events) && (k in b.events ==> b.events[k] == a.events[k])
  }
  ghost predicate Writable(m: Meeting, expectedTitle: string) {
    m.title == expectedTitle && !m.recurring && !m.hasGuestsOrRooms
  }
  ghost predicate GetRequires(id: string, account: int, b: CalendarState) {
    validate_event_id(id) && validate_account(account) && Ready(b)
  }
  ghost predicate get_meeting(id: string, account: int, b: CalendarState, a: CalendarState, r: GetResult, e: Effect) {
    GetRequires(id, account, b) && NoWrite(b, a, e) &&
    (match r
     case GetLogin => account !in b.loggedIn
     case GetError => account in b.loggedIn && EventKey(account, id) !in b.events
     case Got(m) => account in b.loggedIn && EventKey(account, id) in b.events &&
                    m == b.events[EventKey(account, id)] && m.key == EventKey(account, id) && canonical_meet_url(m.meetUrl))
  }
  ghost function Min(a: int, b: int): int { if a < b then a else b }
  ghost predicate ListRequires(day: string, account: int, limit: int, b: CalendarState) {
    |day| == 10 && day[4] == '-' && day[7] == '-' &&
    (forall i | 0 <= i < 10 && i != 4 && i != 7 :: '0' <= day[i] <= '9') &&
    validate_account(account) && 1 <= limit <= 50 && Ready(b)
  }
  ghost predicate RowMeet(b: CalendarState, row: DayRow) {
    row.key in b.events && canonical_meet_url(b.events[row.key].meetUrl)
  }
  ghost predicate SummaryAt(b: CalendarState, row: DayRow, s: Summary) {
    RowMeet(b, row) && s.key == row.key && s.title == b.events[row.key].title &&
    s.meetUrl == b.events[row.key].meetUrl && s.calendarText == row.calendarText
  }

  ghost predicate MappedMeetings(b: CalendarState, rows: seq<DayRow>, meetings: seq<Summary>, scanned: int) {
    forall i | 0 <= i < |meetings| ::
      exists j | 0 <= j < scanned && j < |rows| :: SummaryAt(b, rows[j], meetings[i])
  }
  ghost predicate CompleteMeetings(b: CalendarState, rows: seq<DayRow>, meetings: seq<Summary>, scanned: int) {
    forall j | 0 <= j < scanned && j < |rows| && RowMeet(b, rows[j]) ::
      exists i | 0 <= i < |meetings| :: SummaryAt(b, rows[j], meetings[i])
  }
  ghost predicate OrderedMeetings(rows: seq<DayRow>, meetings: seq<Summary>, scanned: int) {
    forall i, j | 0 <= i < j < |meetings| ::
      exists p, q | 0 <= p < q < scanned && q < |rows| ::
        meetings[i].key == rows[p].key && meetings[j].key == rows[q].key
  }

  ghost predicate ListedContents(day: string, account: int, limit: int, b: CalendarState, r: ListResult) {
    DayKey(account, day) in b.days &&
    (match r
     case ListLogin => false
     case Listed(onDate, meetings, calendarEvents, scannedEvents, truncated) =>
       var d := b.days[DayKey(account, day)];
       parse_day_rows(d) && onDate == day && calendarEvents == |d.rows| &&
       scannedEvents == Min(limit, |d.rows|) && truncated == (|d.rows| > limit) &&
       (forall j | 0 <= j < |d.rows| :: d.rows[j].key.account == account) &&
       MappedMeetings(b, d.rows, meetings, scannedEvents) &&
       CompleteMeetings(b, d.rows, meetings, scannedEvents) &&
       OrderedMeetings(d.rows, meetings, scannedEvents))
  }
  ghost predicate list_meetings(day: string, account: int, limit: int, b: CalendarState, a: CalendarState, r: ListResult, e: Effect) {
    ListRequires(day, account, limit, b) && NoWrite(b, a, e) &&
    (match r
     case ListLogin => account !in b.loggedIn
     case Listed(_, _, _, _, _) => account in b.loggedIn && ListedContents(day, account, limit, b, r))
  }
  ghost predicate ScheduleRequires(r: ScheduleRequest, b: CalendarState) {
    validate_account(r.account) && validate_title(r.title) && validate_schedule(r.timing) && Ready(b)
  }
  ghost predicate ScheduledValue(r: ScheduleRequest, m: Meeting) {
    m.key.account == r.account && validate_event_id(m.key.eventId) && m.title == r.title &&
    m.startMinute == r.timing.startMinute && m.endMinute == r.timing.endMinute && m.zone == r.timing.zone &&
    canonical_meet_url(m.meetUrl) && m.calendarName != "" && Writable(m, r.title)
  }
  ghost predicate schedule_meeting(r: ScheduleRequest, b: CalendarState, a: CalendarState, out: ScheduleResult, e: Effect) {
    ScheduleRequires(r, b) && FrameWrites(b, a, e) && e.submissions <= 1 &&
    (forall k | k in e.writes :: k.account == r.account) &&
    (match out
     case ScheduleLogin => r.account !in b.loggedIn && NoWrite(b, a, e)
     case ScheduleRejected => r.account in b.loggedIn && NoWrite(b, a, e)
     case ScheduleUncertain => r.account in b.loggedIn && e.submissions == 1 && e.unknownOutcome && |e.writes| <= 1
     case Scheduled(m) => r.account in b.loggedIn && ScheduledValue(r, m) &&
                          m.key !in b.events && m.key in a.events && a.events[m.key] == m &&
                          e.writes == {m.key} && e.submissions == 1 && !e.unknownOutcome)
  }
  ghost predicate UpdateRequires(r: UpdateRequest, b: CalendarState) {
    validate_account(r.account) && validate_event_id(r.eventId) && validate_title(r.expectedTitle) &&
    (r.replacementTitle != "" || r.replaceTiming) &&
    (r.replacementTitle == "" || validate_title(r.replacementTitle)) &&
    (!r.replaceTiming || validate_schedule(r.timing)) && Ready(b)
  }
  ghost function TargetTitle(r: UpdateRequest): string {
    if r.replacementTitle == "" then r.expectedTitle else r.replacementTitle
  }
  ghost predicate UpdatedValue(r: UpdateRequest, before: Meeting, after: Meeting) {
    after.key == before.key && after.eventUrl == before.eventUrl &&
    after.title == TargetTitle(r) && after.meetUrl == before.meetUrl &&
    after.recurring == before.recurring && after.calendarName == before.calendarName &&
    after.hasGuestsOrRooms == before.hasGuestsOrRooms &&
    (if r.replaceTiming then
       after.startMinute == r.timing.startMinute && after.endMinute == r.timing.endMinute && after.zone == r.timing.zone
     else after.startMinute == before.startMinute && after.endMinute == before.endMinute &&
          after.zone == before.zone && after.endZone == before.endZone)
  }
  ghost predicate update_meeting(r: UpdateRequest, b: CalendarState, a: CalendarState, out: UpdateResult, e: Effect) {
    UpdateRequires(r, b) && FrameWrites(b, a, e) && e.writes <= {EventKey(r.account, r.eventId)} && e.submissions <= 1 &&
    (match out
     case UpdateLogin => r.account !in b.loggedIn && NoWrite(b, a, e)
     case UpdateRejected => r.account in b.loggedIn && NoWrite(b, a, e)
     case UpdateUncertain => r.account in b.loggedIn && EventKey(r.account, r.eventId) in b.events &&
                             Writable(b.events[EventKey(r.account, r.eventId)], r.expectedTitle) && e.submissions == 1 && e.unknownOutcome
     case Updated(m) => r.account in b.loggedIn && EventKey(r.account, r.eventId) in b.events &&
                        Writable(b.events[EventKey(r.account, r.eventId)], r.expectedTitle) &&
                        m.key == EventKey(r.account, r.eventId) && UpdatedValue(r, b.events[m.key], m) &&
                        m.key in a.events && a.events[m.key] == m && e.writes == {m.key} &&
                        e.submissions == 1 && !e.unknownOutcome)
  }
  ghost predicate CancelRequires(r: CancelRequest, b: CalendarState) {
    validate_account(r.account) && validate_event_id(r.eventId) && validate_title(r.expectedTitle) && Ready(b)
  }
  ghost predicate cancel_meeting(r: CancelRequest, b: CalendarState, a: CalendarState, out: CancelResult, e: Effect) {
    CancelRequires(r, b) && FrameWrites(b, a, e) && e.writes <= {EventKey(r.account, r.eventId)} && e.submissions <= 1 &&
    (match out
     case CancelLogin => r.account !in b.loggedIn && NoWrite(b, a, e)
     case CancelRejected => r.account in b.loggedIn && NoWrite(b, a, e)
     case CancelUncertain => r.account in b.loggedIn && EventKey(r.account, r.eventId) in b.events &&
                             Writable(b.events[EventKey(r.account, r.eventId)], r.expectedTitle) && e.submissions == 1 && e.unknownOutcome
     case Cancelled(id) => id == r.eventId && r.account in b.loggedIn &&
                           EventKey(r.account, id) in b.events && Writable(b.events[EventKey(r.account, id)], r.expectedTitle) &&
                           EventKey(r.account, id) !in a.events && e.writes == {EventKey(r.account, id)} &&
                           e.submissions == 1 && !e.unknownOutcome)
  }
}
