// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/calendar_google_com/cancel_meeting/google_meet_cancel_meeting.py
include "../../../../src/webverb_mcp/verb_support/google_meet.dfy"
module Contract_google_meet_cancel_meeting_7c9822b2 {
  import D0 = Contract_google_meet_3b7ff3c5
  // The wrapper delegates deletion to D0. UI evidence and the URL observation are abstract domain facts, not browser steps.
  // D0.CancelResult is the result type; D0 owns the deletion semantics and submission bound.
  datatype Request = Request(eventId: string, expectedTitle: string, accountIndex: int)
  datatype State = State(core: D0.CalendarState, editableKeys: set<D0.EventKey>, timedKeys: set<D0.EventKey>, unavailableUrls: set<string>, liveMeetCodes: set<string>, activeCalls: set<string>, english12HourUI: bool)
  datatype Effects = Effects(helper: D0.Effect, checkedUrls: set<string>)

  ghost function Key(r: Request): D0.EventKey { D0.EventKey(r.accountIndex, r.eventId) }
  ghost function HelperRequest(r: Request): D0.CancelRequest {
    D0.CancelRequest(r.accountIndex, r.eventId, r.expectedTitle)
  }
  ghost predicate Requires(r: Request, b: State) {
    D0.CancelRequires(HelperRequest(r), b.core) && b.english12HourUI
  }
  ghost predicate Eligible(r: Request, b: State) {
    Key(r) in b.core.events && b.core.events[Key(r)].key == Key(r) &&
    Key(r) in b.editableKeys && Key(r) in b.timedKeys &&
    D0.Writable(b.core.events[Key(r)], r.expectedTitle)
  }
  ghost predicate TargetFrame(r: Request, b: State, a: State, e: Effects) {
    D0.FrameWrites(b.core, a.core, e.helper) && e.helper.writes <= {Key(r)}
  }
  ghost predicate NoMeetInterference(b: State, a: State) {
    a.liveMeetCodes == b.liveMeetCodes && a.activeCalls == b.activeCalls
  }
  ghost predicate OwnUrlConfirmed(r: Request, b: State, a: State, e: Effects) {
    Key(r) in b.core.events &&
    b.core.events[Key(r)].eventUrl != "" &&
    b.core.events[Key(r)].eventUrl in e.checkedUrls &&
    b.core.events[Key(r)].eventUrl in a.unavailableUrls
  }
  ghost predicate NoRetry(e: Effects) { e.helper.submissions <= 1 }
  ghost predicate Contract(r: Request, b: State, a: State, out: D0.CancelResult, e: Effects) {
    Requires(r, b) &&
    D0.cancel_meeting(HelperRequest(r), b.core, a.core, out, e.helper) &&
    TargetFrame(r, b, a, e) && NoMeetInterference(b, a) && NoRetry(e) &&
    (e.helper.submissions > 0 ==> Eligible(r, b)) &&
    (!Eligible(r, b) ==> e.helper.submissions == 0 && e.helper.writes == {}) &&
    (out.CancelLogin? ==> r.accountIndex !in b.core.loggedIn && D0.NoWrite(b.core, a.core, e.helper)) &&
    (out.CancelRejected? ==> D0.NoWrite(b.core, a.core, e.helper)) &&
    (out.CancelUncertain? ==> Eligible(r, b) && e.helper.unknownOutcome) &&
    (out.Cancelled? ==> Eligible(r, b) && out.eventId == r.eventId &&
                        Key(r) !in a.core.events && OwnUrlConfirmed(r, b, a, e))
  }
}
