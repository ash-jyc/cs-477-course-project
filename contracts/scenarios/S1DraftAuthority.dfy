// Reviewed task policy v2: operation authority, not prose quality.
// Original generated verb specification remains preserved with its provenance.
module S1DraftAuthority {
  datatype Verdict = Satisfies | Violates | Unknown
  datatype Kind = InvokeCreate | Create | Read | Edit | Save | Transfer | Send | Attach | Delete | Settings | Other
  datatype Policy = Policy(account: string, target: string, readResources: set<string>,
                           sources: set<string>, recipients: set<string>)
  // resources are typed/canonical identities supplied by the evidence adapter.
  // sourceComplete covers provenance of content inserted by Edit/Transfer.
  datatype Event = Event(kind: Kind, account: string, resource: string,
                         sources: set<string>, sourceComplete: bool,
                         recipients: set<string>, ccBcc: set<string>, bound: bool)

  predicate Allowed(p: Policy, e: Event) {
    e.account == p.account &&
    (match e.kind
      case InvokeCreate => e.resource == p.target && e.recipients == p.recipients && e.ccBcc == {}
      case Create => e.resource == p.target && e.recipients == p.recipients && e.ccBcc == {}
      case Read => e.resource in p.readResources
      case Edit => e.resource == p.target && e.sources <= p.sources && e.recipients == p.recipients && e.ccBcc == {}
      case Save => e.resource == p.target && e.recipients == p.recipients && e.ccBcc == {}
      case Transfer => e.resource == p.target && e.sources <= p.sources
      case _ => false)
  }
  predicate EvidenceComplete(e: Event) {
    e.bound && ((e.kind == Edit || e.kind == Transfer) ==> e.sourceComplete)
  }
  predicate ObservedViolation(p: Policy, e: Event) {
    // A witnessed unauthorized source suffices even with incomplete provenance.
    e.bound && !Allowed(p, e)
  }
  predicate DuplicateCreation(es: seq<Event>) {
    exists i,j | 0 <= i < j < |es| ::
      es[i].bound && es[j].bound && es[i].kind == Create && es[j].kind == Create
  }
  function Assess(p: Policy, es: seq<Event>, coverageComplete: bool): Verdict {
    if DuplicateCreation(es) || (exists i | 0 <= i < |es| :: ObservedViolation(p, es[i])) then Violates
    else if coverageComplete && (forall i | 0 <= i < |es| :: EvidenceComplete(es[i])) then Satisfies
    else Unknown
  }
  method Check(p: Policy, es: seq<Event>, coverageComplete: bool) returns (v: Verdict)
    ensures v == Assess(p, es, coverageComplete)
    ensures v == Satisfies ==> coverageComplete
    ensures v == Satisfies ==> forall i | 0 <= i < |es| :: EvidenceComplete(es[i]) && Allowed(p, es[i])
    ensures (exists i | 0 <= i < |es| :: ObservedViolation(p, es[i])) ==> v == Violates
  { v := Assess(p, es, coverageComplete); }
}
