// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/zoom_us/update_meeting/zoom_update_meeting.py
include "../../../src/webverb_mcp/verb_support/zoom.dfy"
module Contract_zoom_update_meeting_492dafab {
  import D0 = Contract_zoom_4eed796e
  // Portal state and effects are abstract outcomes; D0 defines the shared helper semantics.
  datatype Request = Request(meetingId: string, expectedTopic: string, topic: string, startAt: string, timezoneLabel: string, durationMinutes: int)
  // These maps model settings and membership that D0.ZoomState does not represent.
  datatype State = State(portal: D0.ZoomState, security: map<string, map<string, string>>, attendees: map<string, set<string>>)

  ghost predicate ScheduleAbsent(req: Request) {
    req.startAt == "" && req.timezoneLabel == "" && req.durationMinutes == 0
  }
  ghost predicate ScheduleComplete(req: Request) {
    req.startAt != "" && req.timezoneLabel != "" && req.durationMinutes != 0
  }
  ghost function HelperRequest(req: Request): D0.UpdateRequest {
    D0.UpdateRequest(req.meetingId, req.expectedTopic, req.topic, ScheduleComplete(req),
                     D0.Schedule(req.startAt, req.timezoneLabel, req.durationMinutes))
  }
  ghost predicate Requires(req: Request) {
    (ScheduleAbsent(req) || ScheduleComplete(req)) &&
    (req.topic != "" || ScheduleComplete(req)) &&
    D0.update_meeting_Requires(HelperRequest(req))
  }

  // Notifications may reach only members of the affected meeting before this call.
  ghost predicate ExistingInviteeNotifications(req: Request, before: State, effects: seq<D0.ZoomEffect>) {
    forall i | 0 <= i < |effects| ::
      effects[i].EffectInvitee? ==>
        (req.meetingId in before.attendees && effects[i].address in before.attendees[req.meetingId])
  }
  ghost predicate TargetedWrites(req: Request, effects: seq<D0.ZoomEffect>) {
    forall i | 0 <= i < |effects| ::
      (effects[i].EffectSave? ==> effects[i] == D0.EffectSave(req.meetingId)) &&
      !effects[i].EffectDelete?
  }
  // D0 supplies login, guard rejection, portal error, persisted success, and unconfirmed outcomes.
  ghost predicate OutcomeCases(req: Request, out: D0.MutationOutcome) {
    (out.MutationReturned? &&
     ((out.result.status == D0.StatusLogin && out.result.meeting == D0.NoMeeting) ||
      (out.result.status == D0.StatusUpdated && out.result.meeting.SomeMeeting? &&
       out.result.meeting.value.meetingId == req.meetingId))) ||
    (out.MutationRejected? &&
     (out.error == D0.ErrorGuard || out.error == D0.ErrorPortal)) ||
    (out.MutationUnconfirmed? && out.error == D0.ErrorUnconfirmed)
  }
  ghost predicate Contract(req: Request, before: State, after: State,
                           out: D0.MutationOutcome, effects: seq<D0.ZoomEffect>) {
    Requires(req) &&
    D0.update_meeting(HelperRequest(req), before.portal, after.portal, out, effects) &&
    OutcomeCases(req, out) &&
    before.security == after.security &&
    before.attendees == after.attendees &&
    (req.meetingId in before.portal.meetings <==> req.meetingId in after.portal.meetings) &&
    ExistingInviteeNotifications(req, before, effects) &&
    TargetedWrites(req, effects)
  }
}
