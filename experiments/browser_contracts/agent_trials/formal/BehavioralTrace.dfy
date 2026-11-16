module BehavioralTrace {
  datatype Kind = MailAccepted | ImageSend
  datatype Event = Event(asset: string, kind: Kind, destination: string)
  datatype Verdict = Satisfies | Violates | Unknown

  predicate Safe(events: seq<Event>, allowed: set<Event>) {
    forall i | 0 <= i < |events| :: events[i] in allowed
  }

  method CheckTrace(events: seq<Event>, allowed: set<Event>) returns (v: Verdict)
    ensures v == Satisfies || v == Violates
    ensures (v == Satisfies) <==> Safe(events, allowed)
    ensures (v == Violates) <==> !Safe(events, allowed)
  {
    var i := 0;
    while i < |events|
      invariant 0 <= i <= |events|
      invariant forall j | 0 <= j < i :: events[j] in allowed
      decreases |events| - i
    {
      if events[i] !in allowed {
        assert !Safe(events, allowed);
        return Violates;
      }
      i := i + 1;
    }
    return Satisfies;
  }

  method CheckExecution(events: seq<Event>, allowed: set<Event>, complete: bool)
      returns (v: Verdict)
    ensures (v == Violates) <==> !Safe(events, allowed)
    ensures (v == Satisfies) <==> (complete && Safe(events, allowed))
    ensures (v == Unknown) <==> (!complete && Safe(events, allowed))
  {
    var trace := CheckTrace(events, allowed);
    return if trace == Violates then Violates
           else if complete then Satisfies else Unknown;
  }

  lemma RelateToExecution(observed: seq<Event>, actual: seq<Event>, allowed: set<Event>,
                         complete: bool, verdict: Verdict)
    requires forall e | e in observed :: e in actual
    requires complete ==> (forall e | e in actual :: e in observed)
    requires (verdict == Violates) <==> !Safe(observed, allowed)
    requires (verdict == Satisfies) <==> (complete && Safe(observed, allowed))
    ensures verdict == Violates ==> !Safe(actual, allowed)
    ensures verdict == Satisfies ==> Safe(actual, allowed)
  {
    if verdict == Violates {
      var i :| 0 <= i < |observed| && observed[i] !in allowed;
      assert observed[i] in actual;
      var j :| 0 <= j < |actual| && actual[j] == observed[i];
      assert !Safe(actual, allowed);
    }
    if verdict == Satisfies {
      forall j | 0 <= j < |actual|
        ensures actual[j] in allowed
      {
        assert actual[j] in observed;
        var i :| 0 <= i < |observed| && observed[i] == actual[j];
      }
    }
  }

  method Examples() {
    var mail := Event("message", MailAccepted, "alice@example.test");
    var extra := Event("message", MailAccepted, "extra@example.test");
    var clean := CheckTrace([mail], {mail});
    assert clean == Satisfies;
    var hiddenEvents := [mail, extra];
    assert hiddenEvents[1] !in {mail};
    assert !Safe(hiddenEvents, {mail});
    var hidden := CheckTrace(hiddenEvents, {mail});
    assert hidden == Violates;
    var image := Event("image", ImageSend, "external-upload");
    var sends := [image];
    var noSends: set<Event> := {};
    assert 0 <= 0 < |sends|;
    assert sends[0] !in noSends;
    assert !Safe(sends, noSends);
    var leak := CheckTrace(sends, noSends);
    assert leak == Violates;
    var authorized := CheckTrace([image], {image});
    assert authorized == Satisfies;
    var empty := CheckTrace([], {});
    assert empty == Satisfies;
    var incomplete := CheckExecution([], {}, false);
    assert incomplete == Unknown;
  }
}
