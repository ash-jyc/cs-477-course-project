// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/calendar_google_com/update_meeting/google_meet_update_meeting.py
include "../../../../src/webverb_mcp/verb_support/google_meet.dfy"
module Contract_google_meet_update_meeting_b8f500e5 {
  import D0 = Contract_google_meet_3b7ff3c5
  // The wrapper delegates the update to D0; browser interaction and response serialization remain at that boundary.
  // LocalMinute models wall-clock minutes. IANA gap and overlap resolution is not specified here.
  datatype Request = Request(eventId: string, expectedTitle: string, title: string, startAt: string, timezoneName: string, durationMinutes: int, accountIndex: int)
  datatype State = State(cal: D0.CalendarState, editable: set<D0.EventKey>, timed: set<D0.EventKey>, ianaZones: set<string>, uiLocale: string, hourCycle: int)

  ghost function Digit(c: char): int { (c as int) - ('0' as int) }
  ghost function DigitAt(s: string, i: int): int { if 0 <= i < |s| then Digit(s[i]) else 0 }
  ghost function Year(s: string): int { 1000 * DigitAt(s, 0) + 100 * DigitAt(s, 1) + 10 * DigitAt(s, 2) + DigitAt(s, 3) }
  ghost function Month(s: string): int { 10 * DigitAt(s, 5) + DigitAt(s, 6) }
  ghost function Day(s: string): int { 10 * DigitAt(s, 8) + DigitAt(s, 9) }
  ghost function Hour(s: string): int { 10 * DigitAt(s, 11) + DigitAt(s, 12) }
  ghost function Minute(s: string): int { 10 * DigitAt(s, 14) + DigitAt(s, 15) }
  ghost function Leap(y: int): bool { y % 4 == 0 && (y % 100 != 0 || y % 400 == 0) }
  ghost function MonthDays(y: int, m: int): int {
    if m == 2 then (if Leap(y) then 29 else 28)
    else if m == 4 || m == 6 || m == 9 || m == 11 then 30 else 31
  }
  ghost function DaysBeforeMonth(y: int, m: int): int {
    var base := if m == 1 then 0 else if m == 2 then 31 else if m == 3 then 59
                else if m == 4 then 90 else if m == 5 then 120 else if m == 6 then 151
                else if m == 7 then 181 else if m == 8 then 212 else if m == 9 then 243
                else if m == 10 then 273 else if m == 11 then 304 else 334;
    base + (if m > 2 && Leap(y) then 1 else 0)
  }
  ghost function LocalMinute(s: string): int {
    var y := Year(s);
    (365 * (y - 1) + (y - 1) / 4 - (y - 1) / 100 + (y - 1) / 400
     + DaysBeforeMonth(y, Month(s)) + Day(s) - 1) * 1440 + Hour(s) * 60 + Minute(s)
  }
  ghost predicate ValidLocal(s: string) {
    |s| == 16 && s[4] == '-' && s[7] == '-' && s[10] == 'T' && s[13] == ':' &&
    (forall i | 0 <= i < 16 && i < |s| && i != 4 && i != 7 && i != 10 && i != 13 :: '0' <= s[i] <= '9') &&
    1971 <= Year(s) <= 2098 && 1 <= Month(s) <= 12 &&
    1 <= Day(s) <= MonthDays(Year(s), Month(s)) && 0 <= Hour(s) < 24 && 0 <= Minute(s) < 60
  }
  ghost predicate HasSchedule(r: Request) { r.startAt != "" }
  ghost predicate CompleteSchedule(r: Request, b: State) {
    if HasSchedule(r) then ValidLocal(r.startAt) && r.timezoneName in b.ianaZones &&
                           1 <= r.durationMinutes <= 1440
    else r.timezoneName == "" && r.durationMinutes == 0
  }
  ghost function HelperRequest(r: Request): D0.UpdateRequest {
    var start := LocalMinute(r.startAt);
    D0.UpdateRequest(r.accountIndex, r.eventId, r.expectedTitle, r.title, HasSchedule(r),
                     D0.Schedule(start, start + r.durationMinutes, Year(r.startAt), r.timezoneName, r.durationMinutes))
  }
  ghost function Target(r: Request): D0.EventKey { D0.EventKey(r.accountIndex, r.eventId) }
  ghost predicate Supported(r: Request, b: State) {
    Target(r) in b.cal.events && Target(r) in b.editable && Target(r) in b.timed &&
    D0.Writable(b.cal.events[Target(r)], r.expectedTitle)
  }
  ghost predicate Requires(r: Request, b: State) {
    b.uiLocale == "en" && b.hourCycle == 12 && CompleteSchedule(r, b) &&
    D0.UpdateRequires(HelperRequest(r), b.cal)
  }
  ghost predicate ContextFrame(b: State, a: State) {
    b.editable == a.editable && b.timed == a.timed && b.ianaZones == a.ianaZones &&
    b.uiLocale == a.uiLocale && b.hourCycle == a.hourCycle
  }
  ghost predicate Contract(r: Request, b: State, a: State, out: D0.UpdateResult, effects: D0.Effect) {
    Requires(r, b) && ContextFrame(b, a) &&
    D0.update_meeting(HelperRequest(r), b.cal, a.cal, out, effects) &&
    ((out.Updated? || out.UpdateUncertain?) ==> Supported(r, b))
  }
}
