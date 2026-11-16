// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/calendar_google_com/schedule_meeting/google_meet_schedule_meeting.py
include "../../../../src/webverb_mcp/verb_support/google_meet.dfy"
module Contract_google_meet_schedule_meeting_ec9ad006 {
  import D0 = Contract_google_meet_3b7ff3c5
  // D0 defines the shared scheduler's behavior. Time resolution, selected-calendar observations, and native conferencing are abstract domain facts; the wrapper does not establish their runtime fidelity.
  datatype Request = Request(title: string, startAt: string, timezoneName: string, durationMinutes: int, accountIndex: int)
  datatype Result = Created(meeting: D0.Meeting) | Login | Rejected | Uncertain
  datatype LocalKey = LocalKey(startAt: string, zone: string, duration: int)
  datatype TimeResolution = Unique(timing: D0.Schedule) | Gap | Fold | CrossesTransition | InvalidLocal
  datatype State = State(calendarState: D0.CalendarState, timeResolutions: map<LocalKey, TimeResolution>, ianaZones: set<string>, selectedCalendars: map<int, string>, english12HourUI: bool, nativeMeetKeys: set<D0.EventKey>)

  ghost function DefaultRequest(title: string, startAt: string, zone: string): Request {
    Request(title, startAt, zone, 30, 0)
  }
  ghost predicate LocalShape(s: string) {
    |s| == 16 && s[4] == '-' && s[7] == '-' && s[10] == 'T' && s[13] == ':' &&
    (forall i | 0 <= i < |s| && i != 4 && i != 7 && i != 10 && i != 13 :: '0' <= s[i] <= '9')
  }
  ghost function Key(r: Request): LocalKey { LocalKey(r.startAt, r.timezoneName, r.durationMinutes) }
  ghost predicate Transition(r: Request, b: State) {
    Key(r) in b.timeResolutions &&
    (b.timeResolutions[Key(r)].Gap? || b.timeResolutions[Key(r)].Fold? ||
     b.timeResolutions[Key(r)].CrossesTransition?)
  }
  ghost predicate Resolved(r: Request, b: State, s: D0.Schedule) {
    LocalShape(r.startAt) && r.timezoneName in b.ianaZones &&
    r.accountIndex in b.selectedCalendars && b.selectedCalendars[r.accountIndex] != "" &&
    Key(r) in b.timeResolutions && b.timeResolutions[Key(r)] == Unique(s) &&
    s.zone == r.timezoneName && s.duration == r.durationMinutes
  }
  ghost function HelperRequest(r: Request, s: D0.Schedule): D0.ScheduleRequest {
    D0.ScheduleRequest(r.accountIndex, r.title, s)
  }
  ghost predicate Requires(r: Request, b: State) {
    D0.validate_account(r.accountIndex) && D0.validate_title(r.title) && b.english12HourUI
  }
  ghost predicate Eligible(r: Request, b: State) {
    exists s: D0.Schedule :: Resolved(r, b, s) &&
                             D0.ScheduleRequires(HelperRequest(r, s), b.calendarState)
  }
  // Stable context is an inference for this invocation, not a guarantee shown by the wrapper.
  ghost predicate SameContext(b: State, a: State) {
    b.timeResolutions == a.timeResolutions && b.ianaZones == a.ianaZones &&
    b.selectedCalendars == a.selectedCalendars && b.english12HourUI == a.english12HourUI
  }
  ghost predicate NativeFrame(b: State, a: State, e: D0.Effect) {
    forall k | k in (b.nativeMeetKeys + a.nativeMeetKeys) && k !in e.writes ::
      (k in b.nativeMeetKeys <==> k in a.nativeMeetKeys)
  }
  ghost predicate BindResult(r: Request, b: State, a: State, d: D0.ScheduleResult, out: Result) {
    (d.Scheduled? && out.Created? && out.meeting == d.meeting &&
     r.accountIndex in b.selectedCalendars &&
     d.meeting.calendarName == b.selectedCalendars[r.accountIndex] &&
     d.meeting.key in a.nativeMeetKeys && d.meeting.endZone == r.timezoneName &&
     d.meeting.eventUrl != "") ||
    (d.ScheduleLogin? && out.Login?) ||
    (d.ScheduleRejected? && out.Rejected?) ||
    (d.ScheduleUncertain? && out.Uncertain?)
  }
  ghost predicate Contract(r: Request, b: State, a: State, out: Result, e: D0.Effect) {
    Requires(r, b) && SameContext(b, a) && NativeFrame(b, a, e) &&
    (if Eligible(r, b) then
       exists s: D0.Schedule, d: D0.ScheduleResult ::
         Resolved(r, b, s) &&
         D0.schedule_meeting(HelperRequest(r, s), b.calendarState, a.calendarState, d, e) &&
         BindResult(r, b, a, d, out)
     else out.Rejected? && D0.NoWrite(b.calendarState, a.calendarState, e)) &&
    (Transition(r, b) ==> out.Rejected?)
  }
}
