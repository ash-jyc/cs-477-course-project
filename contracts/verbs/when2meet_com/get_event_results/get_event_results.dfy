// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/when2meet_com/get_event_results/get_event_results.py
include "../../../src/webverb_mcp/verb_support/when2meet.dfy"
module Contract_get_event_results_dbbbaf5a {
  import D0 = Contract_when2meet_1b1d5e9c
  // D0 models the loaded event. Browser extraction and URL parsing remain abstract.
  datatype Request = Request(eventUrl: string, timezone: string)
  datatype RankedSlot = RankedSlot(slotKey: string, displayLabel: string, availableCount: int, availableParticipants: seq<string>, unavailableParticipants: seq<string>)
  datatype Result = Result(eventUrl: string, eventId: int, title: string, timezone: string, totalParticipants: int, rankedSlots: seq<RankedSlot>)
  datatype Outcome = Returned(value: Result) | Raised(reason: string)
  datatype ReadEffect = ReadEffect(eventId: int, eventCode: string, loadResult: D0.LoadResult, rankOrder: seq<int>)

  ghost predicate PublicEventUrl(url: string) {
    var prefix := "https://www.when2meet.com/?";
    |url| > |prefix| && url[..|prefix|] == prefix
  }
  ghost predicate Requires(req: Request, before: D0.SiteState) {
    PublicEventUrl(req.eventUrl)
  }
  ghost function AvailableCount(event: D0.Event, slot: D0.Slot): int {
    |event.people.Keys * slot.availableIds|
  }
  ghost predicate SelectedNames(event: D0.Event, slot: D0.Slot, wanted: bool, names: seq<string>) {
    exists ids: seq<int> ::
      |names| == |ids| &&
      (forall j | 0 <= j < |ids| && j < |names| ::
         ids[j] in event.people &&
         (ids[j] in slot.availableIds) == wanted &&
         names[j] == event.people[ids[j]]) &&
      (forall i, j | 0 <= i < j < |ids| :: ids[i] != ids[j]) &&
      (forall personId | personId in event.people &&
                         (personId in slot.availableIds) == wanted :: personId in ids)
  }
  ghost predicate RankPermutation(slots: seq<D0.Slot>, order: seq<int>) {
    |order| == |slots| &&
    (forall i | 0 <= i < |order| :: 0 <= order[i] < |slots|) &&
    (forall i, j | 0 <= i < j < |order| :: order[i] != order[j])
  }
  ghost predicate RankedRows(event: D0.Event, rows: seq<RankedSlot>, order: seq<int>) {
    |rows| == |event.slots| && RankPermutation(event.slots, order) &&
    (forall i | 0 <= i < |rows| && i < |order| &&
                0 <= order[i] < |event.slots| ::
       rows[i].displayLabel == event.slots[order[i]].displayLabel &&
       rows[i].availableCount == AvailableCount(event, event.slots[order[i]]) &&
       rows[i].availableCount == |rows[i].availableParticipants| &&
       SelectedNames(event, event.slots[order[i]], true, rows[i].availableParticipants) &&
       SelectedNames(event, event.slots[order[i]], false, rows[i].unavailableParticipants)) &&
    (forall i | 0 <= i && i + 1 < |order| &&
                0 <= order[i] < |event.slots| &&
                0 <= order[i + 1] < |event.slots| ::
       AvailableCount(event, event.slots[order[i]]) >
       AvailableCount(event, event.slots[order[i + 1]]) ||
       (AvailableCount(event, event.slots[order[i]]) ==
        AvailableCount(event, event.slots[order[i + 1]]) &&
        order[i] < order[i + 1]))
  }
  ghost predicate ReturnedFor(event: D0.Event, value: Result, order: seq<int>) {
    value.eventUrl == event.eventUrl && value.eventId == event.eventId &&
    value.title == event.title && value.timezone == event.timezone &&
    value.totalParticipants == |event.people| &&
    RankedRows(event, value.rankedSlots, order)
  }
  ghost predicate Contract(req: Request, before: D0.SiteState, after: D0.SiteState, outcome: Outcome, effect: ReadEffect) {
    Requires(req, before) &&
    D0.load_event(effect.eventId, effect.eventCode, req.eventUrl, req.timezone,
                  before, after, effect.loadResult) &&
    (if effect.loadResult.Loaded? then
       outcome.Returned? &&
       ReturnedFor(effect.loadResult.event, outcome.value, effect.rankOrder)
     else outcome.Raised?)
  }
}
