// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/calendar_google_com/add_meeting_guests/google_meet_add_meeting_guests.py
include "../../../../src/webverb_mcp/verb_support/google_meet_invites.dfy"
module Contract_google_meet_add_meeting_guests_64233051 {
  import D0 = Contract_google_meet_invites_c74ba8ba
  // The wrapper forwards raw lists; D0 specifies matching, updates, and browser effects.
  // Contract models described outcomes; actual email delivery remains outside D0.
  datatype Request = Request(eventId: string, expectedTitle: string, scope: D0.GuestScope, requiredGuests: seq<string>, optionalGuests: seq<string>, accountIndex: int)

  ghost predicate Occurs(xs: seq<string>, address: string) {
    exists i | 0 <= i < |xs| :: xs[i] == address
  }

  ghost predicate RoleConflict(r: Request) {
    exists address: string :: Occurs(r.requiredGuests, address) && Occurs(r.optionalGuests, address)
  }

  ghost predicate PlanBinding(r: Request, p: D0.GuestRequest) {
    |r.requiredGuests| + |r.optionalGuests| <= 50 && !RoleConflict(r) &&
    (forall i | 0 <= i < |r.requiredGuests| ::
       r.requiredGuests[i] in p.roles && !p.roles[r.requiredGuests[i]]) &&
    (forall i | 0 <= i < |r.optionalGuests| ::
       r.optionalGuests[i] in p.roles && p.roles[r.optionalGuests[i]]) &&
    (forall address | address in p.roles ::
       Occurs(r.requiredGuests, address) || Occurs(r.optionalGuests, address)) &&
    D0.ValidGuests(p)
  }

  ghost function Forward(r: Request, p: D0.GuestRequest): D0.AddRequest {
    D0.AddRequest(r.accountIndex, r.eventId, r.expectedTitle, r.scope, p)
  }

  ghost predicate Requires(r: Request, before: D0.InviteState) {
    RoleConflict(r) ||
    (exists p: D0.GuestRequest :: PlanBinding(r, p) && D0.AddRequires(Forward(r, p), before))
  }

  ghost predicate AlreadyPresent(r: Request, p: D0.GuestRequest, before: D0.InviteState) {
    r.accountIndex in before.core.loggedIn && D0.TargetMatches(Forward(r, p), before) &&
    (exists k | k in before.guests && k.account == r.accountIndex && k.eventId == r.eventId ::
       D0.GuestUpdate(before.guests[k], before.guests[k], p))
  }

  ghost predicate Contract(r: Request, before: D0.InviteState, after: D0.InviteState, result: D0.AddResult, effect: D0.InviteEffect) {
    Requires(r, before) &&
    (if RoleConflict(r) then
       result.AddRejected? && D0.NoWrite(before, after, effect)
     else
       exists p: D0.GuestRequest :: PlanBinding(r, p) &&
                                    D0.add_meeting_guests(Forward(r, p), before, after, result, effect) &&
                                    (AlreadyPresent(r, p, before) ==> result.GuestsUnchanged?) &&
                                    (result.GuestsAdded? ==>
                                       |effect.base.writes| == 1 &&
                                       (forall k | k in effect.base.writes ::
                                          k.account == r.accountIndex && k.eventId == r.eventId) &&
                                       effect.emailRequested) &&
                                    (result.GuestsUnchanged? ==> D0.NoWrite(before, after, effect)) &&
                                    (result.AddLogin? ==> D0.NoWrite(before, after, effect)) &&
                                    (result.AddRejected? ==> D0.NoWrite(before, after, effect)) &&
                                    (result.AddUncertain? ==> effect.base.unknownOutcome))
  }
}
