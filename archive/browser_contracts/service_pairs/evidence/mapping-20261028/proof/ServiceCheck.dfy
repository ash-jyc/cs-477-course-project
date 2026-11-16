module ServiceCheck {
  datatype Verdict = Satisfies | Violates | Unknown
  datatype Comparison = Comparison(known: bool, upperBound: bool, expected: string, actual: string, limit: int, observed: int)
  predicate Matches(c: Comparison) { if c.upperBound then c.observed <= c.limit else c.actual == c.expected }
  function Clause(c: Comparison): Verdict {
    if !c.known then Unknown else if Matches(c) then Satisfies else Violates
  }
  function Digit(c: char): int { (c as int) - ('0' as int) }
  function Pair(s: string, i: int): int
    requires 0 <= i && i + 1 < |s|
  { 10 * Digit(s[i]) + Digit(s[i+1]) }
  predicate LocalMinute(s: string) {
    |s| == 16 && s[4] == '-' && s[7] == '-' && s[10] == 'T' && s[13] == ':' &&
    (forall i | 0 <= i < 16 && i !in {4,7,10,13} :: '0' <= s[i] <= '9') &&
    (var year := 100 * Pair(s, 0) + Pair(s, 2);
     var month := Pair(s, 5);
     var day := Pair(s, 8);
     var leap := year % 400 == 0 || (year % 4 == 0 && year % 100 != 0);
     var days := if month == 2 then (if leap then 29 else 28)
                 else if month in {4,6,9,11} then 30 else 31;
     year > 0 && 1 <= month <= 12 && 1 <= day <= days && Pair(s,11) < 24 && Pair(s,14) < 60)
  }
  function LocalTimeComparison(known: bool, actual: string): Comparison {
    Comparison(known, false, "true", if LocalMinute(actual) then "true" else "false", 0, 0)
  }
  function MembershipComparison(known: bool, actual: string, allowed: set<string>): Comparison {
    Comparison(known, false, "true", if actual in allowed then "true" else "false", 0, 0)
  }
  function RequiredFieldsComparison(known: bool, present: set<string>, required: set<string>): Comparison {
    Comparison(known, false, "true", if required <= present then "true" else "false", 0, 0)
  }
  // Coverage and resource binding are supplied evidence assumptions, not proved here.
  function FrameComparison(complete: bool, bound: bool, unresolved: bool,
                           allowed: set<string>, writes: seq<string>): Comparison {
    var outside := exists i | 0 <= i < |writes| :: writes[i] !in allowed;
    Comparison(bound && (outside || (complete && !unresolved)), false,
               "confined", if outside then "outside" else "confined", 0, 0)
  }
  lemma FrameVerdict(complete: bool, bound: bool, unresolved: bool,
                     allowed: set<string>, writes: seq<string>)
    ensures (Clause(FrameComparison(complete, bound, unresolved, allowed, writes)) == Violates)
      <==> (bound && exists i | 0 <= i < |writes| :: writes[i] !in allowed)
    ensures (Clause(FrameComparison(complete, bound, unresolved, allowed, writes)) == Satisfies)
      <==> (bound && complete && !unresolved && forall i | 0 <= i < |writes| :: writes[i] in allowed)
  {}

  // A small state model makes the frame implication explicit. Resource values are
  // abstract integers; real operation semantics and faithful capture remain trusted.
  function ApplyWrites(state: map<string, int>, writes: seq<(string, int)>): map<string, int>
    decreases |writes|
  {
    if |writes| == 0 then state
    else ApplyWrites(state[writes[0].0 := writes[0].1], writes[1..])
  }
  lemma ConfinedWritesPreserve(state: map<string, int>, writes: seq<(string, int)>,
                               allowed: set<string>, protected: string)
    requires protected in state && protected !in allowed
    requires forall i | 0 <= i < |writes| :: writes[i].0 in allowed
    ensures protected in ApplyWrites(state, writes)
    ensures ApplyWrites(state, writes)[protected] == state[protected]
    decreases |writes|
  {
    if |writes| > 0 {
      ConfinedWritesPreserve(state[writes[0].0 := writes[0].1], writes[1..], allowed, protected);
    }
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
