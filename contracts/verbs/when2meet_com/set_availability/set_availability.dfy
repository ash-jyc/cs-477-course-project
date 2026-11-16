// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/when2meet_com/set_availability/set_availability.py
include "../../../src/webverb_mcp/verb_support/when2meet.dfy"
module Contract_set_availability_5a30b424 {
  import D0 = Contract_when2meet_1b1d5e9c
  // Typed intervals begin after public string parsing. Login and saves model site effects.
  datatype Request = Request(eventUrl: string, participantName: string, availableIntervals: seq<D0.Interval>, password: string, timezone: string)
  datatype AvailabilityResult = AvailabilityResult(eventUrl: string, eventId: int, participantName: string, timezone: string, availableIntervals: seq<D0.Interval>, previousSlotCount: int, availableSlotCount: int, changed: bool)
  datatype Result = Succeeded(value: AvailabilityResult) | Failed(reason: string)
  datatype AccountKey = AccountKey(eventId: int, personId: int)
  datatype State = AvailabilityState(site: D0.SiteState, passwords: map<AccountKey, string>)
  datatype LoginOutcome = NotLoggedIn | LoginDenied | ExistingLogin(personId: int) | CreatedLogin(createdId: int)
  datatype SaveStatus = NoSave | SaveAccepted | SaveRefused
  datatype Effect = Effect(targetId: int, initial: D0.LoadResult, expansion: D0.Check<set<int>>, login: LoginOutcome, removalSlots: set<int>, additionSlots: set<int>, save: SaveStatus, reloaded: D0.LoadResult)

  ghost function PersonId(login: LoginOutcome): int {
    match login { case ExistingLogin(id) => id case CreatedLogin(id) => id
                                               case LoginDenied => -1 case NotLoggedIn => -1 }
  }
  ghost function SlotsOf(event: D0.Event, id: int): set<int> {
    set i | 0 <= i < |event.slots| && id in event.slots[i].availableIds :: i
  }
  ghost function CodeFor(site: D0.SiteState, id: int): string {
    if id in site.events then site.events[id].eventCode else ""
  }
  ghost predicate Requires(req: Request, before: State) {
    (forall id | id in before.site.events :: before.site.events[id].eventId == id) &&
    (forall a, b | a in before.site.events && b in before.site.events &&
                   before.site.events[a].eventUrl == before.site.events[b].eventUrl :: a == b)
  }
  ghost predicate LoginValid(req: Request, before: State, target: D0.Event, login: LoginOutcome) {
    match login {
      case ExistingLogin(id) =>
        id in target.people && target.people[id] == req.participantName &&
        AccountKey(target.eventId, id) in before.passwords &&
        before.passwords[AccountKey(target.eventId, id)] == req.password &&
        (forall other | other in target.people && target.people[other] == req.participantName :: other == id)
      case CreatedLogin(id) =>
        id !in target.people && AccountKey(target.eventId, id) !in before.passwords &&
        (forall other | other in target.people :: target.people[other] != req.participantName)
      case LoginDenied => false
      case NotLoggedIn => false
    }
  }
  ghost predicate AccountFrame(req: Request, before: State, after: State, targetId: int, login: LoginOutcome) {
    var id := PersonId(login);
    (forall key: AccountKey :: key != AccountKey(targetId, id) ==>
                                 ((key in before.passwords <==> key in after.passwords) &&
                                  (key in before.passwords ==> before.passwords[key] == after.passwords[key]))) &&
    (if login.CreatedLogin? then
       AccountKey(targetId, id) in after.passwords &&
       after.passwords[AccountKey(targetId, id)] == req.password
     else after.passwords == before.passwords)
  }
  ghost predicate TargetFrame(req: Request, earlier: D0.Event, later: D0.Event, login: LoginOutcome, desired: set<int>) {
    var id := PersonId(login);
    var prior := SlotsOf(earlier, id);
    later.eventId == earlier.eventId && later.eventCode == earlier.eventCode &&
    later.eventUrl == earlier.eventUrl && later.title == earlier.title &&
    later.timezone == earlier.timezone &&
    later.availableIds - {id} == earlier.availableIds - {id} &&
    (if login.CreatedLogin? then later.people == earlier.people[id := req.participantName]
     else later.people == earlier.people) &&
    |later.slots| == |earlier.slots| &&
    (forall i | 0 <= i < |earlier.slots| ::
       later.slots[i].day == earlier.slots[i].day &&
       later.slots[i].minute == earlier.slots[i].minute &&
       later.slots[i].epoch == earlier.slots[i].epoch &&
       later.slots[i].displayLabel == earlier.slots[i].displayLabel &&
       later.slots[i].availableIds - {id} == earlier.slots[i].availableIds - {id}) &&
    SlotsOf(later, id) - prior <= desired - prior &&
    prior - SlotsOf(later, id) <= prior - desired
  }
  ghost predicate WriteFrame(req: Request, before: State, after: State, targetId: int, login: LoginOutcome, desired: set<int>) {
    targetId in before.site.events && targetId in after.site.events &&
    after.site.supportedZones == before.site.supportedZones &&
    (forall other: int :: (other in before.site.events) <==> (other in after.site.events)) &&
    (forall other | other in before.site.events && other != targetId ::
       after.site.events[other] == before.site.events[other]) &&
    TargetFrame(req, before.site.events[targetId], after.site.events[targetId], login, desired) &&
    AccountFrame(req, before, after, targetId, login)
  }
  ghost predicate SaveConsistent(effect: Effect, prior: set<int>, desired: set<int>) {
    effect.removalSlots == prior - desired && effect.additionSlots == desired - prior &&
    (if prior == desired then effect.save == NoSave
     else effect.save == SaveAccepted || effect.save == SaveRefused)
  }
  ghost predicate NoAttempt(effect: Effect) {
    effect.login == NotLoggedIn && effect.save == NoSave &&
    effect.removalSlots == {} && effect.additionSlots == {}
  }
  ghost predicate ResultMatches(req: Request, initial: D0.Event, verified: D0.Event, id: int, desired: set<int>, value: AvailabilityResult) {
    value.eventUrl == verified.eventUrl && value.eventId == initial.eventId &&
    value.participantName == req.participantName && value.timezone == verified.timezone &&
    value.previousSlotCount == |SlotsOf(initial, id)| &&
    value.availableSlotCount == |desired| &&
    value.changed == (SlotsOf(initial, id) != desired) &&
    D0.intervals_for_indexes(verified.slots, desired, value.availableIntervals) &&
    (forall i, j | 0 <= i < |value.availableIntervals| &&
                   0 <= j < |value.availableIntervals| && i != j ::
       value.availableIntervals[i] != value.availableIntervals[j])
  }
  ghost predicate SaveAndVerify(req: Request, before: State, after: State, result: Result, effect: Effect, initial: D0.Event, desired: set<int>) {
    if effect.save == SaveRefused then result.Failed?
    else D0.load_event(effect.targetId, initial.eventCode, req.eventUrl, req.timezone, after.site, after.site, effect.reloaded) &&
         (if effect.reloaded.LoadFailed? then result.Failed?
          else if SlotsOf(effect.reloaded.event, PersonId(effect.login)) != desired then result.Failed?
          else result.Succeeded? &&
               ResultMatches(req, initial, effect.reloaded.event, PersonId(effect.login), desired, result.value))
  }
  ghost predicate AfterExpansion(req: Request, before: State, after: State, result: Result, effect: Effect, initial: D0.Event, desired: set<int>) {
    if effect.login == LoginDenied then
      result.Failed? && after == before && effect.save == NoSave &&
      effect.removalSlots == {} && effect.additionSlots == {}
    else if effect.login == NotLoggedIn then false
    else LoginValid(req, before, initial, effect.login) &&
         SaveConsistent(effect, SlotsOf(initial, PersonId(effect.login)), desired) &&
         WriteFrame(req, before, after, effect.targetId, effect.login, desired) &&
         SaveAndVerify(req, before, after, result, effect, initial, desired)
  }
  ghost predicate AfterInitial(req: Request, before: State, after: State, result: Result, effect: Effect, initial: D0.Event) {
    D0.expand_intervals(initial.slots, req.availableIntervals, effect.expansion) &&
    (if effect.expansion.Reject? then result.Failed? && after == before && NoAttempt(effect)
     else AfterExpansion(req, before, after, result, effect, initial, effect.expansion.value))
  }
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effect: Effect) {
    Requires(req, before) &&
    (if |req.participantName| == 0 then result.Failed? && after == before && NoAttempt(effect)
     else D0.load_event(effect.targetId, CodeFor(before.site, effect.targetId), req.eventUrl, req.timezone, before.site, before.site, effect.initial) &&
          (if effect.initial.LoadFailed? then result.Failed? && after == before && NoAttempt(effect)
           else AfterInitial(req, before, after, result, effect, effect.initial.event)))
  }
}
