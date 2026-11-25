// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/zoom_us/cancel_meeting/zoom_cancel_meeting.py
include "../../../src/webverb_mcp/verb_support/zoom.dfy"
module Contract_zoom_cancel_meeting_6fb60a15 {
  import D0 = Contract_zoom_4eed796e
  // The shared helper owns portal behavior; this module binds the verb's typed arguments.
  datatype CancelMeetingRequest = CancelMeetingRequest(meetingId: string, expectedTopic: string)

  ghost function HelperRequest(req: CancelMeetingRequest): D0.CancelRequest {
    D0.CancelRequest(req.meetingId, req.expectedTopic)
  }

  ghost predicate Requires(req: CancelMeetingRequest) {
    D0.cancel_meeting_Requires(HelperRequest(req))
  }

  ghost predicate OutcomeBranches(out: D0.MutationOutcome) {
    out == D0.MutationReturned(D0.MutationResult(D0.StatusLogin, D0.NoMeeting, true)) ||
    out == D0.MutationRejected(D0.ErrorGuard) ||
    out == D0.MutationRejected(D0.ErrorPortal) ||
    out == D0.MutationUnconfirmed(D0.ErrorUnconfirmed) ||
    (exists m: D0.ZoomMeeting ::
       out == D0.MutationReturned(D0.MutationResult(D0.StatusCancelled, D0.SomeMeeting(m), false)))
  }

  // A confirmed result identifies the meeting removed from the supplied account.
  ghost predicate ConfirmedTarget(req: CancelMeetingRequest, before: D0.ZoomState, after: D0.ZoomState, out: D0.MutationOutcome) {
    forall m: D0.ZoomMeeting ::
      out == D0.MutationReturned(D0.MutationResult(D0.StatusCancelled, D0.SomeMeeting(m), false)) ==>
        req.meetingId in before.meetings &&
        before.meetings[req.meetingId].meeting == m &&
        m.meetingId == req.meetingId &&
        req.meetingId !in after.meetings
  }

  // The abstract effects describe account outcomes, including possible invitee notices.
  ghost predicate EffectScope(req: CancelMeetingRequest, effects: seq<D0.ZoomEffect>) {
    forall i | 0 <= i < |effects| ::
      !effects[i].EffectSave? &&
      (effects[i].EffectDelete? ==> effects[i] == D0.EffectDelete(req.meetingId))
  }

  ghost predicate Contract(req: CancelMeetingRequest, before: D0.ZoomState, after: D0.ZoomState, out: D0.MutationOutcome, effects: seq<D0.ZoomEffect>) {
    Requires(req) &&
    D0.cancel_meeting(HelperRequest(req), before, after, out, effects) &&
    OutcomeBranches(out) &&
    ConfirmedTarget(req, before, after, out) &&
    D0.SameExcept(before, after, req.meetingId) &&
    EffectScope(req, effects)
  }
}
