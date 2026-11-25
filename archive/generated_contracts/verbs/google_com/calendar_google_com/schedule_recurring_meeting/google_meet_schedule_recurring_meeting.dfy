// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/calendar_google_com/schedule_recurring_meeting/google_meet_schedule_recurring_meeting.py
include "../../../../src/webverb_mcp/verb_support/google_meet_invites.dfy"
module Contract_google_meet_schedule_recurring_meeting_ea11be7d {
  import D0 = Contract_google_meet_invites_c74ba8ba
  // Boundary observations interpret local time and the selected calendar. D0 owns creation, persistence, guest roles, and submission effects.
  datatype SeriesKey = SeriesKey(account: int, eventId: string)
  datatype Series = WeeklySeries(weekday: int, intervalWeeks: int, noEnd: bool)
  datatype Slot = Slot(coreRequest: D0.RecurringRequest)
  datatype Request = Request(title: string, startAt: string, zone: string, durationMinutes: int, requiredGuests: seq<string>, optionalGuests: seq<string>, description: string, accountIndex: int)
  datatype Result = Scheduled(coreResult: D0.RecurringResult, returnedGuests: map<string, D0.GuestRole>) | Login | Rejected | Uncertain
  datatype State = State(invites: D0.InviteState, times: map<string, map<string, Slot>>, selectedCalendar: map<int, string>, series: map<SeriesKey, Series>)
  datatype Effect = Effect(inviteEffect: D0.InviteEffect, sentTo: set<string>)

  ghost function Entries(xs: seq<string>): set<string> { set i | 0 <= i < |xs| :: xs[i] }
  ghost function Addresses(r: Request): set<string> { Entries(r.requiredGuests) + Entries(r.optionalGuests) }
  ghost function Roles(r: Request): map<string, bool> {
    map email | email in Addresses(r) :: email := email in Entries(r.optionalGuests)
  }
  ghost predicate LocalSyntax(s: string) {
    |s| == 16 && s[4] == '-' && s[7] == '-' && s[10] == 'T' && s[13] == ':' &&
    (forall i | 0 <= i < 16 && i != 4 && i != 7 && i != 10 && i != 13 :: '0' <= s[i] <= '9') &&
    ((s[5] == '0' && '1' <= s[6]) || (s[5] == '1' && s[6] <= '2')) &&
    ((s[8] == '0' && '1' <= s[9]) || s[8] == '1' || s[8] == '2' || (s[8] == '3' && s[9] <= '1')) &&
    (s[11] == '0' || s[11] == '1' || (s[11] == '2' && s[12] <= '3')) && s[14] <= '5'
  }
  ghost function CoreReq(r: Request, b: State): D0.RecurringRequest
    requires r.startAt in b.times && r.zone in b.times[r.startAt]
  { b.times[r.startAt][r.zone].coreRequest }
  ghost function CoreResult(out: Result): D0.RecurringResult {
    match out
    case Scheduled(cr, guests) => cr
    case Login => D0.RecurringLogin
    case Rejected => D0.RecurringRejected
    case Uncertain => D0.RecurringUncertain
  }
  ghost predicate Requires(r: Request, b: State) {
    LocalSyntax(r.startAt) && r.durationMinutes > 0 &&
    |r.requiredGuests| + |r.optionalGuests| <= 50 &&
    Entries(r.requiredGuests) * Entries(r.optionalGuests) == {} &&
    r.startAt in b.times && r.zone in b.times[r.startAt] &&
    r.accountIndex in b.selectedCalendar &&
    CoreReq(r, b).account == r.accountIndex && CoreReq(r, b).title == r.title &&
    CoreReq(r, b).description == r.description &&
    CoreReq(r, b).wanted == D0.GuestRequest(Roles(r)) &&
    CoreReq(r, b).timing.zone == r.zone &&
    CoreReq(r, b).timing.endMinute == CoreReq(r, b).timing.startMinute + r.durationMinutes &&
    D0.RecurringRequires(CoreReq(r, b), b.invites)
  }
  ghost predicate Written(k: SeriesKey, e: Effect) {
    exists w | w in e.inviteEffect.base.writes :: k.account == w.account && k.eventId == w.eventId
  }
  ghost predicate SeriesFrame(b: State, a: State, e: Effect) {
    b.times == a.times && b.selectedCalendar == a.selectedCalendar &&
    (forall k | k in b.series.Keys + a.series.Keys && !Written(k, e) ::
       (k in b.series <==> k in a.series) &&
       (k in b.series ==> b.series[k] == a.series[k]))
  }
  ghost predicate SeriesShape(r: Request, b: State, a: State, account: int, eventId: string) {
    r.startAt in b.times && r.zone in b.times[r.startAt] &&
    SeriesKey(account, eventId) in a.series &&
    a.series[SeriesKey(account, eventId)] == WeeklySeries(CoreReq(r, b).weekday, 1, true)
  }
  ghost predicate SuccessData(r: Request, b: State, a: State, cr: D0.RecurringResult, guests: map<string, D0.GuestRole>, e: Effect)
    requires r.accountIndex in b.selectedCalendar
  {
    cr.RecurringScheduled? &&
    (var m := cr.meeting;
     m.key in a.invites.guests && guests == a.invites.guests[m.key] &&
     D0.GuestSetMatches(guests, D0.GuestRequest(Roles(r))) &&
     m.calendarName == b.selectedCalendar[r.accountIndex] &&
     SeriesShape(r, b, a, m.key.account, m.key.eventId) &&
     e.sentTo == Addresses(r))
  }
  ghost predicate Contract(r: Request, b: State, a: State, out: Result, e: Effect) {
    Requires(r, b) && SeriesFrame(b, a, e) && e.sentTo <= Addresses(r) &&
    D0.schedule_recurring_meeting(CoreReq(r, b), b.invites, a.invites, CoreResult(out), e.inviteEffect) &&
    (match out
     case Scheduled(cr, guests) => SuccessData(r, b, a, cr, guests, e)
     case Login => b.series == a.series && e.sentTo == {}
     case Rejected => b.series == a.series && e.sentTo == {}
     case Uncertain => true)
  }
}
