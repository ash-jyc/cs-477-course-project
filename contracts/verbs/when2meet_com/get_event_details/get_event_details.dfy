// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/when2meet_com/get_event_details/get_event_details.py
include "../../../src/webverb_mcp/verb_support/when2meet.dfy"
module Contract_get_event_details_339b2c9e {
  import D0 = Contract_when2meet_1b1d5e9c
  // A successful read of an already rendered event. Dates and times are normalized
  // domain values; their Python string formatting is outside this model.
  datatype Request = Request(reqUrl: string, reqZone: string)
  datatype Result = Details(outUrl: string, outId: int, outTitle: string,
                            outMode: D0.Mode, outDates: set<D0.Date>, outWeekdays: set<D0.Weekday>,
                            outEarliestMinute: int, outLatestMinute: int, outZone: string,
                            outParticipants: seq<string>)
  datatype Effect = NoMutation

  ghost predicate PublicEventUrl(url: string) {
    |url| > |"https://www.when2meet.com/?"| &&
    url[..|"https://www.when2meet.com/?"|] == "https://www.when2meet.com/?"
  }

  // The dependency represents the event in its already selected display zone.
  ghost predicate Requires(req: Request, before: D0.SiteState) {
    PublicEventUrl(req.reqUrl) &&
    (exists id | id in before.events ::
       before.events[id].eventId == id &&
       before.events[id].eventUrl == req.reqUrl &&
       (req.reqZone == "" || before.events[id].timezone == req.reqZone) &&
       D0.Summarizable(before.events[id].slots))
  }

  ghost predicate ParticipantProjection(ev: D0.Event, names: seq<string>) {
    exists ids: seq<int> ::
      |ids| == |names| && |ids| == |ev.people| &&
      (forall i | 0 <= i < |ids| && i < |names| ::
         ids[i] in ev.people && names[i] == ev.people[ids[i]]) &&
      (forall i, j | 0 <= i < |ids| && 0 <= j < |ids| && i != j ::
         ids[i] != ids[j]) &&
      (forall id | id in ev.people :: id in ids)
  }

  ghost predicate ResultMatches(result: Result, ev: D0.Event, schedule: D0.Schedule) {
    result.outUrl == ev.eventUrl && result.outId == ev.eventId &&
    result.outTitle == ev.title && result.outZone == ev.timezone &&
    result.outMode == schedule.mode && result.outDates == schedule.dates &&
    result.outWeekdays == schedule.weekdays &&
    result.outEarliestMinute == schedule.earliestMinute &&
    result.outLatestMinute == schedule.latestMinute &&
    ParticipantProjection(ev, result.outParticipants)
  }

  // Conditional success contract: Requires is part of Contract. No error result is
  // specified by the verb; exceptions and browser extraction remain unmodeled.
  ghost predicate Contract(req: Request, before: D0.SiteState,
                           after: D0.SiteState, result: Result, effect: Effect) {
    Requires(req, before) && effect == NoMutation && after == before &&
    (exists ev: D0.Event, schedule: D0.Schedule ::
       D0.load_event(ev.eventId, ev.eventCode, req.reqUrl, req.reqZone,
                     before, after, D0.Loaded(ev)) &&
       D0.summarize_schedule(ev.slots, D0.Ok(schedule)) &&
       ResultMatches(result, ev, schedule))
  }
}
