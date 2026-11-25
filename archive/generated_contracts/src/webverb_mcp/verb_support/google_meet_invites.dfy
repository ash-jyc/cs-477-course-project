// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: src/webverb_mcp/verb_support/google_meet_invites.py
include "google_meet.dfy"
module Contract_google_meet_invites_c74ba8ba {
  import D0 = Contract_google_meet_3b7ff3c5
  // Calendar observations are abstracted as persisted events, guest roles, and save effects.
  // GuestRequest contains normalized identities; raw list validation remains at the input boundary.
  datatype GuestRole = GuestRole(optional: bool, organizer: bool)
  datatype GuestRequest = GuestRequest(roles: map<string, bool>)
  datatype InviteState = InviteState(core: D0.CalendarState, guests: map<D0.EventKey, map<string, GuestRole>>, descriptions: map<D0.EventKey, string>)
  datatype InviteEffect = InviteEffect(base: D0.Effect, emailRequested: bool, seriesScopeConfirmed: bool)
  datatype RecurringRequest = RecurringRequest(account: int, title: string, timing: D0.Schedule, weekday: int, description: string, wanted: GuestRequest)
  datatype RecurringResult = RecurringScheduled(meeting: D0.Meeting) | RecurringLogin | RecurringRejected | RecurringUncertain
  datatype GuestScope = EventScope | AllEventsScope
  datatype AddRequest = AddRequest(account: int, eventId: string, expectedTitle: string, scope: GuestScope, wanted: GuestRequest)
  datatype AddResult = GuestsAdded(meeting: D0.Meeting) | GuestsUnchanged(meeting: D0.Meeting) | AddLogin | AddRejected | AddUncertain

  ghost predicate ValidAddress(e: string) {
    3 <= |e| <= 254 &&
    (exists i | 0 < i < |e| - 1 :: e[i] == '@') &&
    (exists i | 0 < i < |e| - 1 :: e[i] == '.') &&
    (forall i | 0 <= i < |e| :: e[i] != ' ' && e[i] != '\n' && e[i] != '\t' && !('A' <= e[i] <= 'Z'))
  }
  ghost predicate ValidGuests(q: GuestRequest) {
    |q.roles| <= 50 && forall email | email in q.roles :: ValidAddress(email)
  }
  ghost predicate ValidDescription(d: string) {
    |d| <= 2000 && forall i | 0 <= i < |d| :: d[i] >= ' ' || d[i] == '\n' || d[i] == '\t'
  }
  ghost function WeeklyName(day: int): string {
    if day == 0 then "Weekly on Monday" else if day == 1 then "Weekly on Tuesday" else
    if day == 2 then "Weekly on Wednesday" else if day == 3 then "Weekly on Thursday" else
    if day == 4 then "Weekly on Friday" else if day == 5 then "Weekly on Saturday" else "Weekly on Sunday"
  }
  ghost predicate Frame(b: InviteState, a: InviteState, e: InviteEffect) {
    D0.FrameWrites(b.core, a.core, e.base) &&
    (forall k | k in b.guests.Keys + a.guests.Keys && k !in e.base.writes ::
       (k in b.guests <==> k in a.guests) && (k in b.guests ==> b.guests[k] == a.guests[k])) &&
    (forall k | k in b.descriptions.Keys + a.descriptions.Keys && k !in e.base.writes ::
       (k in b.descriptions <==> k in a.descriptions) && (k in b.descriptions ==> b.descriptions[k] == a.descriptions[k]))
  }
  ghost predicate NoWrite(b: InviteState, a: InviteState, e: InviteEffect) {
    D0.NoWrite(b.core, a.core, e.base) && b.guests == a.guests && b.descriptions == a.descriptions &&
    !e.emailRequested && !e.seriesScopeConfirmed
  }
  ghost predicate GuestSetMatches(actual: map<string, GuestRole>, wanted: GuestRequest) {
    (forall email | email in wanted.roles :: email in actual && !actual[email].organizer && actual[email].optional == wanted.roles[email]) &&
    (forall email | email in actual && !actual[email].organizer :: email in wanted.roles)
  }
  ghost predicate PlanCompatible(before: map<string, GuestRole>, wanted: GuestRequest) {
    forall email | email in wanted.roles && email in before ::
      !before[email].organizer && before[email].optional == wanted.roles[email]
  }
  ghost predicate GuestUpdate(before: map<string, GuestRole>, after: map<string, GuestRole>, wanted: GuestRequest) {
    PlanCompatible(before, wanted) &&
    (forall email | email in before :: email in after && after[email] == before[email]) &&
    (forall email | email in wanted.roles :: email in after && !after[email].organizer && after[email].optional == wanted.roles[email]) &&
    (forall email | email in after :: email in before || email in wanted.roles)
  }
  ghost predicate NewGuests(before: InviteState, after: InviteState, k: D0.EventKey, wanted: GuestRequest) {
    k in after.guests && GuestSetMatches(after.guests[k], wanted) &&
    (k !in before.guests || (forall email | email in before.guests[k] ::
                               before.guests[k][email].organizer && email in after.guests[k] && after.guests[k][email] == before.guests[k][email]))
  }
  ghost predicate RecurringRequires(r: RecurringRequest, b: InviteState) {
    D0.validate_account(r.account) && D0.validate_title(r.title) && D0.validate_schedule(r.timing) &&
    0 <= r.weekday < 7 && ValidDescription(r.description) && ValidGuests(r.wanted) && D0.Ready(b.core)
  }
  ghost predicate RecurringValue(r: RecurringRequest, m: D0.Meeting) {
    m.key.account == r.account && D0.validate_event_id(m.key.eventId) && m.title == r.title &&
    m.startMinute == r.timing.startMinute && m.endMinute == r.timing.endMinute &&
    m.zone == r.timing.zone && m.recurring && D0.canonical_meet_url(m.meetUrl) &&
    m.hasGuestsOrRooms == (|r.wanted.roles| > 0)
  }
  ghost predicate schedule_recurring_meeting(r: RecurringRequest, b: InviteState, a: InviteState, out: RecurringResult, e: InviteEffect) {
    RecurringRequires(r, b) && Frame(b, a, e) && e.base.submissions <= 1 &&
    (forall k | k in e.base.writes :: k.account == r.account) && |e.base.writes| <= 1 &&
    (match out
     case RecurringLogin => r.account !in b.core.loggedIn && NoWrite(b, a, e)
     case RecurringRejected => r.account in b.core.loggedIn && NoWrite(b, a, e)
     case RecurringUncertain => r.account in b.core.loggedIn && e.base.submissions == 1 && e.base.unknownOutcome
     case RecurringScheduled(m) =>
       r.account in b.core.loggedIn && RecurringValue(r, m) && m.key !in b.core.events &&
       m.key in a.core.events && a.core.events[m.key] == m &&
       m.key in a.descriptions && a.descriptions[m.key] == r.description &&
       NewGuests(b, a, m.key, r.wanted) && e.base.writes == {m.key} &&
       e.base.submissions == 1 && !e.base.unknownOutcome &&
       e.emailRequested == (|r.wanted.roles| > 0) && !e.seriesScopeConfirmed)
  }
  ghost predicate AddRequires(r: AddRequest, b: InviteState) {
    D0.validate_account(r.account) && D0.validate_event_id(r.eventId) &&
    D0.validate_title(r.expectedTitle) && ValidGuests(r.wanted) && |r.wanted.roles| > 0 && D0.Ready(b.core)
  }
  ghost predicate TargetMatches(r: AddRequest, b: InviteState) {
    var k := D0.EventKey(r.account, r.eventId);
    k in b.core.events && k in b.guests && b.core.events[k].title == r.expectedTitle &&
    b.core.events[k].recurring == (r.scope == AllEventsScope) && PlanCompatible(b.guests[k], r.wanted)
  }
  ghost predicate MeetingPreserved(before: D0.Meeting, after: D0.Meeting) {
    after.key == before.key && after.eventUrl == before.eventUrl && after.title == before.title &&
    after.startMinute == before.startMinute && after.endMinute == before.endMinute &&
    after.zone == before.zone && after.endZone == before.endZone &&
    after.meetUrl == before.meetUrl && after.recurring == before.recurring &&
    after.calendarName == before.calendarName && after.hasGuestsOrRooms
  }
  ghost predicate add_meeting_guests(r: AddRequest, b: InviteState, a: InviteState, out: AddResult, e: InviteEffect) {
    var k := D0.EventKey(r.account, r.eventId);
    AddRequires(r, b) && Frame(b, a, e) && e.base.submissions <= 1 && e.base.writes <= {k} &&
    (match out
     case AddLogin => r.account !in b.core.loggedIn && NoWrite(b, a, e)
     case AddRejected => r.account in b.core.loggedIn && NoWrite(b, a, e)
     case AddUncertain => r.account in b.core.loggedIn && TargetMatches(r, b) && e.base.submissions == 1 && e.base.unknownOutcome
     case GuestsUnchanged(m) =>
       r.account in b.core.loggedIn && TargetMatches(r, b) && k in b.core.events && k in b.guests &&
       m == b.core.events[k] && m.key == k && GuestUpdate(b.guests[k], b.guests[k], r.wanted) && NoWrite(b, a, e)
     case GuestsAdded(m) =>
       r.account in b.core.loggedIn && TargetMatches(r, b) && k in b.core.events && k in b.guests &&
       m.key == k && k in a.core.events && a.core.events[k] == m &&
       MeetingPreserved(b.core.events[k], m) && k in a.guests &&
       GuestUpdate(b.guests[k], a.guests[k], r.wanted) && a.guests[k] != b.guests[k] &&
       (k in b.descriptions ==> k in a.descriptions && a.descriptions[k] == b.descriptions[k]) &&
       e.base.writes == {k} && e.base.submissions == 1 && !e.base.unknownOutcome &&
       e.emailRequested && e.seriesScopeConfirmed == b.core.events[k].recurring)
  }
}
