// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/calendar_google_com/get_meeting/google_meet_get_meeting.py
include "../../../../src/webverb_mcp/verb_support/google_meet.dfy"
module Contract_google_meet_get_meeting_8e570406 {
  import D0 = Contract_google_meet_3b7ff3c5
  // The adapter delegates to D0; its calendar state and effects are abstract, not browser operations.
  datatype GetMeetingRequest = GetMeetingRequest(event_id: string, account_index: int)

  ghost predicate Requires(req: GetMeetingRequest, before: D0.CalendarState) {
    D0.GetRequires(req.event_id, req.account_index, before)
  }

  // D0.get_meeting defines the Got, GetLogin, and GetError branches, including
  // selected-event identity and the no-write condition on every branch.
  ghost predicate Contract(req: GetMeetingRequest, before: D0.CalendarState,
                           after: D0.CalendarState, result: D0.GetResult,
                           effects: D0.Effect) {
    Requires(req, before) &&
    D0.get_meeting(req.event_id, req.account_index, before, after, result, effects)
  }
}
