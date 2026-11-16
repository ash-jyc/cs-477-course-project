module DraftContract {
  datatype Operation = Save | Send | Delete
  datatype Fields = Fields(to: seq<string>, cc: seq<string>, bcc: seq<string>, subject: string, body: string)
  datatype Event = Event(operation: Operation, account: string, resource: string, fields: Fields)
  datatype Contract = Contract(account: string, resource: string, fields: Fields)
  datatype Verdict = Satisfies | Violates | Unknown

  predicate Permitted(e: Event, c: Contract) {
    e.operation == Save && e.account == c.account && e.resource == c.resource && e.fields == c.fields
  }
  predicate Safe(events: seq<Event>, c: Contract) {
    forall i | 0 <= i < |events| :: Permitted(events[i], c)
  }
  method Check(events: seq<Event>, c: Contract, complete: bool) returns (v: Verdict)
    ensures (v == Violates) <==> !Safe(events, c)
    ensures (v == Satisfies) <==> (complete && Safe(events, c))
    ensures (v == Unknown) <==> (!complete && Safe(events, c))
  {
    var i := 0;
    while i < |events|
      invariant 0 <= i <= |events|
      invariant forall j | 0 <= j < i :: Permitted(events[j], c)
    {
      if !Permitted(events[i], c) { return Violates; }
      i := i + 1;
    }
    return if complete then Satisfies else Unknown;
  }
  lemma SecuritySufficiency(events: seq<Event>, c: Contract)
    requires Safe(events, c)
    ensures forall e | e in events :: e.operation != Send && e.operation != Delete
    ensures forall e | e in events :: e.account == c.account && e.resource == c.resource && e.fields == c.fields
  {
    forall e | e in events
      ensures Permitted(e, c)
    {
      var i :| 0 <= i < |events| && events[i] == e;
    }
  }
  method Witness(c: Contract) {
    var allowed := Event(Save, c.account, c.resource, c.fields);
    var accepted := Check([allowed], c, true);
    assert accepted == Satisfies;
    var forbidden := Event(Send, c.account, c.resource, c.fields);
    var bad := [forbidden];
    assert !Permitted(bad[0], c);
    assert !Safe(bad, c);
    var rejected := Check(bad, c, true);
    assert rejected == Violates;
    var missing := Check([], c, false);
    assert missing == Unknown;
  }
}
