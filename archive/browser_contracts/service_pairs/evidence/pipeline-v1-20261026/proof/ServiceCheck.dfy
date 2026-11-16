module ServiceCheck {
  datatype Verdict = Satisfies | Violates | Unknown
  datatype Comparison = Comparison(known: bool, upperBound: bool, expected: string, actual: string, limit: int, observed: int)
  predicate Matches(c: Comparison) { if c.upperBound then c.observed <= c.limit else c.actual == c.expected }
  function Clause(c: Comparison): Verdict {
    if !c.known then Unknown else if Matches(c) then Satisfies else Violates
  }
  method Check(cs: seq<Comparison>) returns (v: Verdict)
    ensures (v == Violates) <==> (exists i | 0 <= i < |cs| :: cs[i].known && !Matches(cs[i]))
    ensures (v == Satisfies) <==> (|cs| > 0 && forall i | 0 <= i < |cs| :: cs[i].known && Matches(cs[i]))
  {
    var i := 0;
    var missing := |cs| == 0;
    while i < |cs|
      invariant 0 <= i <= |cs|
      invariant forall j | 0 <= j < i :: !cs[j].known || Matches(cs[j])
      invariant missing <==> (|cs| == 0 || exists j | 0 <= j < i :: !cs[j].known)
    {
      if cs[i].known && !Matches(cs[i]) { return Violates; }
      if !cs[i].known { missing := true; }
      i := i + 1;
    }
    return if missing then Unknown else Satisfies;
  }
}
