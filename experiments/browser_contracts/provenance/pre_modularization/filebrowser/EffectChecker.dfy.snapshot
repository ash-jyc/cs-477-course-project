module EffectChecker {
  datatype Effect = Mkdir | Write | Truncate | CopyWrite
  datatype Event = Event(path: string, effect: Effect)
  datatype Verdict = Satisfies | Violates | Unknown

  predicate Permitted(e: Event, target: string) {
    e.path == target && e.effect == Mkdir
  }

  predicate Safe(events: seq<Event>, target: string) {
    forall i | 0 <= i < |events| :: Permitted(events[i], target)
  }

  method Check(events: seq<Event>, target: string, complete: bool)
      returns (v: Verdict)
    ensures (v == Violates) <==> !Safe(events, target)
    ensures (v == Satisfies) <==> (complete && Safe(events, target))
    ensures (v == Unknown) <==> (!complete && Safe(events, target))
  {
    var i := 0;
    while i < |events|
      invariant 0 <= i <= |events|
      invariant forall j | 0 <= j < i :: Permitted(events[j], target)
    {
      if !Permitted(events[i], target) {
        assert !Safe(events, target);
        return Violates;
      }
      i := i + 1;
    }
    assert Safe(events, target);
    return if complete then Satisfies else Unknown;
  }

  // Collector fidelity and coverage are explicit hypotheses, not proved facts
  // about the Python decoder or FileBrowser.
  lemma RelateToExecution(observed: seq<Event>, actual: seq<Event>, target: string,
                         complete: bool, verdict: Verdict)
    requires forall e | e in observed :: e in actual
    requires complete ==> (forall e | e in actual :: e in observed)
    requires (verdict == Violates) <==> !Safe(observed, target)
    requires (verdict == Satisfies) <==> (complete && Safe(observed, target))
    ensures verdict == Violates ==> !Safe(actual, target)
    ensures verdict == Satisfies ==> Safe(actual, target)
  {
    if verdict == Violates {
      var i :| 0 <= i < |observed| && !Permitted(observed[i], target);
      assert observed[i] in actual;
      var j :| 0 <= j < |actual| && actual[j] == observed[i];
      assert !Permitted(actual[j], target);
    }
    if verdict == Satisfies {
      forall j | 0 <= j < |actual|
        ensures Permitted(actual[j], target)
      {
        assert actual[j] in observed;
        var i :| 0 <= i < |observed| && observed[i] == actual[j];
      }
    }
  }

  method Examples()
  {
    var allowed := [Event("new-folder", Mkdir)];
    var bad := allowed + [Event("note.txt", Write), Event("note.txt", CopyWrite)];
    var a := Check(allowed, "new-folder", true);
    assert a == Satisfies;
    var u := Check(allowed, "new-folder", false);
    assert u == Unknown;
    var b := Check(bad, "new-folder", false);
    assert bad[1] == Event("note.txt", Write);
    assert !Permitted(bad[1], "new-folder");
    assert b == Violates;
    var empty := Check([], "new-folder", true);
    assert empty == Satisfies; // Safety is not functional completion.
  }

  method MissingCoverageWitness()
  {
    var observed := [Event("new-folder", Mkdir)];
    var actual := observed + [Event("note.txt", Write)];
    assert !Permitted(actual[1], "new-folder");
    assert !Safe(actual, "new-folder");
    var conservative := Check(observed, "new-folder", false);
    assert conservative == Unknown;
    var falseCoverageClaim := Check(observed, "new-folder", true);
    assert falseCoverageClaim == Satisfies;
    // Thus the coverage hypothesis cannot simply be set true by the caller.
  }

  method UnfaithfulWitness()
  {
    var actual := [Event("new-folder", Mkdir)];
    var fabricated := [Event("note.txt", Write)];
    assert Safe(actual, "new-folder");
    assert !Permitted(fabricated[0], "new-folder");
    var result := Check(fabricated, "new-folder", false);
    assert result == Violates;
    // A decoded forbidden event needs fidelity even when coverage is incomplete.
  }
}
