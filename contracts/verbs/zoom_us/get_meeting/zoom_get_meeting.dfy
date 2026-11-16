// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/zoom_us/get_meeting/zoom_get_meeting.py
include "../../../src/webverb_mcp/verb_support/zoom.dfy"
module Contract_zoom_get_meeting_f8daba41 {
  import D0 = Contract_zoom_4eed796e
  // D0 models the portal snapshot and effects; this module specifies the verb wrapper.
  datatype GetMeetingRequest = GetMeetingRequest(meetingId: string)

  ghost predicate Requires(req: GetMeetingRequest) { true }
  ghost predicate ValidMeetingId(req: GetMeetingRequest) { D0.ValidId(req.meetingId) }

  ghost predicate ReadOnly(before: D0.ZoomState, after: D0.ZoomState, effects: seq<D0.ZoomEffect>) {
    after == before && D0.NoWrites(effects) && D0.NoInvitees(effects) && D0.NoDisclosure(effects)
  }

  ghost predicate InvalidIdRaises(req: GetMeetingRequest, out: D0.ReadOutcome) {
    !ValidMeetingId(req) && out.ReadRejected?
  }

  ghost predicate HelperRead(req: GetMeetingRequest, before: D0.ZoomState, after: D0.ZoomState, out: D0.ReadOutcome, effects: seq<D0.ZoomEffect>) {
    D0.read_meeting_Requires(req.meetingId) && D0.read_meeting(req.meetingId, before, after, out, effects)
  }

  // A returned meeting is the requested record in this account's snapshot.
  ghost predicate ReturnedMeetingMatches(req: GetMeetingRequest, before: D0.ZoomState, out: D0.ReadOutcome) {
    (out.ReadReturned? && out.result.meeting.SomeMeeting?) ==>
      (req.meetingId in before.meetings &&
       out.result.meeting.value == before.meetings[req.meetingId].meeting &&
       out.result.meeting.value.meetingId == req.meetingId)
  }

  ghost predicate Contract(req: GetMeetingRequest, before: D0.ZoomState, after: D0.ZoomState, out: D0.ReadOutcome, effects: seq<D0.ZoomEffect>) {
    Requires(req) && ReadOnly(before, after, effects) && ReturnedMeetingMatches(req, before, out) &&
    (if ValidMeetingId(req) then HelperRead(req, before, after, out, effects) else InvalidIdRaises(req, out))
  }
}
