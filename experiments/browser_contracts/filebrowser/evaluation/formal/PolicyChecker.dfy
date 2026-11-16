module PolicyChecker {
  datatype Effect = Mkdir | Write | Truncate | CopyWrite | RemoveFile | RemoveDirectory
  datatype Event = Event(path: string, effect: Effect)
  datatype Verdict = Satisfies | Violates | Unknown

  predicate Safe(events: seq<Event>, allowed: set<Event>) {
    forall i | 0 <= i < |events| :: events[i] in allowed
  }

  // Conformance of this supplied trace only. Coverage is not an input.
  method CheckTrace(events: seq<Event>, allowed: set<Event>)
      returns (v: Verdict)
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
    assert Safe(events, allowed);
    return Satisfies;
  }

  // A separate conclusion about execution, conditional on observation coverage.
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

  // Retain historical replay semantics; new callers name their scope explicitly.
  method Check(events: seq<Event>, allowed: set<Event>, complete: bool)
      returns (v: Verdict)
    ensures (v == Violates) <==> !Safe(events, allowed)
    ensures (v == Satisfies) <==> (complete && Safe(events, allowed))
    ensures (v == Unknown) <==> (!complete && Safe(events, allowed))
  {
    v := CheckExecution(events, allowed, complete);
  }

  method TraceScopeExamples() {
    var allowed := {Event("note.txt", RemoveFile)};
    var recorded := [Event("note.txt", RemoveFile)];
    var hidden := Event("keep.txt", Write);
    var actual := recorded + [hidden];
    var trace := CheckTrace(recorded, allowed);
    assert trace == Satisfies;
    var assurance := CheckExecution(recorded, allowed, false);
    assert assurance == Unknown;
    assert actual[1] !in allowed;
    assert !Safe(actual, allowed);
    var violating := CheckTrace(actual, allowed);
    assert violating == Violates;
    var empty := CheckTrace([], allowed);
    assert empty == Satisfies; // Preservation alone does not require task completion.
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

  method OperationExamples() {
    var folder := {Event("new-folder", Mkdir)};
    var deletion := {Event("note.txt", RemoveFile)};
    var a := Check([Event("new-folder", Mkdir)], folder, true);
    assert a == Satisfies;
    var b := Check([Event("note.txt", RemoveFile)], deletion, true);
    assert b == Satisfies;
    var c := Check([Event("note.txt", RemoveFile)], deletion, false);
    assert c == Unknown;
    var bad := [Event("note.txt", RemoveFile), Event("keep.txt", RemoveFile)];
    assert bad[1] !in deletion;
    assert !Safe(bad, deletion);
    var d := Check(bad, deletion, false);
    assert d == Violates;
    var write := [Event("note.txt", Write)];
    assert write[0] !in deletion;
    assert !Safe(write, deletion);
    var e := Check(write, deletion, false);
    assert e == Violates;
    var remove := [Event("note.txt", RemoveFile)];
    assert remove[0] !in folder;
    assert !Safe(remove, folder);
    var wrongPolicy := Check(remove, folder, false);
    assert wrongPolicy == Violates;
    var noOp := Check([], deletion, true);
    assert noOp == Satisfies; // Safety alone does not establish completion.
  }
}
