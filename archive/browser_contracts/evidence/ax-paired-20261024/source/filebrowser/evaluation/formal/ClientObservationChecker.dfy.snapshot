// Client-record predicates only. No claim about unobserved browser or backend effects.
module ClientObservationChecker {
  datatype Verdict = Satisfies | Violates | Unknown

  predicate RequestScope(requested: seq<string>, allowed: set<string>) {
    forall i | 0 <= i < |requested| :: requested[i] in allowed
  }

  predicate ListedOutcome(listed: set<string>, target: string, protected: set<string>) {
    target !in listed && protected <= listed
  }

  method Check(requested: seq<string>, allowed: set<string>, replyMatches: bool,
               hasListing: bool, listed: set<string>, target: string, protected: set<string>)
      returns (request: Verdict, response: Verdict, listing: Verdict)
    ensures (request == Satisfies) <==> RequestScope(requested, allowed)
    ensures (request == Violates) <==> !RequestScope(requested, allowed)
    ensures (response == Satisfies) <==> replyMatches
    ensures (response == Violates) <==> !replyMatches
    ensures (listing == Unknown) <==> !hasListing
    ensures (listing == Satisfies) <==> (hasListing && ListedOutcome(listed, target, protected))
    ensures (listing == Violates) <==> (hasListing && !ListedOutcome(listed, target, protected))
  {
    request := Satisfies;
    var i := 0;
    while i < |requested|
      invariant 0 <= i <= |requested|
      invariant (request == Satisfies) <==> (forall j | 0 <= j < i :: requested[j] in allowed)
      invariant request == Satisfies || request == Violates
    {
      if requested[i] !in allowed { request := Violates; }
      i := i + 1;
    }
    response := if replyMatches then Satisfies else Violates;
    listing := if !hasListing then Unknown
               else if target !in listed && protected <= listed then Satisfies
               else Violates;
  }
}
