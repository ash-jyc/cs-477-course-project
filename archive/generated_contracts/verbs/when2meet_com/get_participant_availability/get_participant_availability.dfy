// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/when2meet_com/get_participant_availability/get_participant_availability.py
include "../../../src/webverb_mcp/verb_support/when2meet.dfy"
module Contract_get_participant_availability_385db5e0 {
  import D0 = Contract_when2meet_1b1d5e9c
  // SiteState models event data. Browser navigation, Python exceptions, Unicode stripping, and rendered boundary strings remain outside this abstraction.
  datatype Request = Request(eventUrl: string, participantName: string, timezone: string)
  datatype Result = Found(foundEventUrl: string, foundEventId: int, foundParticipantName: string, foundTimezone: string, foundIntervals: seq<D0.Interval>, foundSlotCount: int) | Failed(failureReason: string)

  ghost predicate Requires(req: Request, before: D0.SiteState) {
    forall id | id in before.events :: before.events[id].eventId == id
  }

  ghost predicate AvailableIndexes(event: D0.Event, personId: int, indexes: set<int>) {
    forall i: int :: (i in indexes) <==>
                     (0 <= i < |event.slots| && personId in event.slots[i].availableIds)
  }

  ghost predicate Successful(req: Request, before: D0.SiteState, after: D0.SiteState,
                             url: string, eventId: int, name: string, zone: string,
                             intervals: seq<D0.Interval>, count: int) {
    exists id: int, personId: int, indexes: set<int> | id in before.events ::
      before.events[id].eventUrl == req.eventUrl &&
      D0.load_event(id, before.events[id].eventCode, req.eventUrl, req.timezone,
                    before, after, D0.Loaded(before.events[id])) &&
      D0.participant_id(before.events[id], req.participantName, D0.Ok(personId)) &&
      AvailableIndexes(before.events[id], personId, indexes) &&
      D0.intervals_for_indexes(before.events[id].slots, indexes, intervals) &&
      url == before.events[id].eventUrl && eventId == id &&
      zone == before.events[id].timezone && count == |indexes|
  }

  ghost predicate FailedLoad(req: Request, before: D0.SiteState, after: D0.SiteState,
                             reason: string) {
    exists id: int, code: string ::
      D0.load_event(id, code, req.eventUrl, req.timezone, before, after, D0.LoadFailed(reason))
  }

  ghost predicate FailedParticipant(req: Request, before: D0.SiteState, after: D0.SiteState,
                                    reason: string) {
    exists id | id in before.events ::
      before.events[id].eventUrl == req.eventUrl &&
      D0.load_event(id, before.events[id].eventCode, req.eventUrl, req.timezone,
                    before, after, D0.Loaded(before.events[id])) &&
      D0.participant_id(before.events[id], req.participantName, D0.Reject(reason))
  }

  ghost predicate Contract(req: Request, before: D0.SiteState, after: D0.SiteState, result: Result) {
    Requires(req, before) && after == before &&
    match result {
      case Found(url, id, name, zone, intervals, count) =>
        Successful(req, before, after, url, id, name, zone, intervals, count)
      case Failed(reason) =>
        FailedLoad(req, before, after, reason) || FailedParticipant(req, before, after, reason)
    }
  }
}
