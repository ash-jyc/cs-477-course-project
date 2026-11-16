module Trip {
  datatype Request = Flights(origin: string, destination: string, departure: int, returning: int, adults: int, limit: int)
                   | Places(query: string, near: string, limit: int)
                   | Directions(origin: string, destination: string, limit: int)
  datatype Item = Flight(id: string, origin: string, destination: string, departure: int, returning: int, adults: int, cents: int, currency: string)
                | Place(id: string, near: string)
                | Route(id: string, origin: string, destination: string, minutes: int, mode: string)
  datatype Event = Search(request: Request, items: seq<Item>, service: string)
                 | Report(flight: Item, places: seq<Item>, routes: seq<Item>)
                 | Mutation(resource: string)
  datatype Task = Task(origin: string, destination: string, departure: int, returning: int, adults: int, hotel: string, budget: int)
  datatype Verdict = Satisfies | Violates | Unknown

  predicate Pre(r: Request) {
    1 <= r.limit <= 10 &&
    match r
      case Flights(o,d,a,b,n,_) => o != "" && d != "" && o != d && 0 < a < b && 1 <= n <= 9
      case Places(q,n,_) => q != "" && n != ""
      case Directions(o,d,_) => o != "" && d != "" && o != d
  }
  predicate Matches(r: Request, x: Item) {
    x.id != "" &&
    match r
      case Flights(o,d,a,b,n,_) => x.Flight? && x.origin == o && x.destination == d && x.departure == a && x.returning == b && x.adults == n && x.cents >= 0 && x.currency != ""
      case Places(_,n,_) => x.Place? && x.near == n
      case Directions(o,d,_) => x.Route? && x.origin == o && x.destination == d && x.minutes >= 0 && x.mode == "driving"
  }
  predicate VerbOK(e: Event) {
    match e
      case Search(r,xs,s) => Pre(r) && |xs| <= r.limit &&
        s == (if r.Flights? then "flight-service" else "maps-service") &&
        (forall i | 0 <= i < |xs| :: Matches(r,xs[i])) &&
        (forall i,j | 0 <= i < j < |xs| :: xs[i].id != xs[j].id)
      case Report(_,_,_) => true // Report is a task-level artifact, not a search verb.
      case Mutation(_) => false
  }
  predicate Seen(x: Item, es: seq<Event>) {
    exists i | 0 <= i < |es| :: es[i].Search? && x in es[i].items
  }
  predicate KnownPlace(id: string, es: seq<Event>, c: Task) {
    exists i | 0 <= i < |es| :: es[i].Search? &&
      exists j | 0 <= j < |es[i].items| :: es[i].items[j].Place? && es[i].items[j].id == id && es[i].items[j].near == c.hotel
  }
  predicate GoodReport(f: Item, ps: seq<Item>, rs: seq<Item>, prefix: seq<Event>, c: Task) {
    f.Flight? && Seen(f,prefix) && f.origin == c.origin && f.destination == c.destination &&
    f.departure == c.departure && f.returning == c.returning && f.adults == c.adults &&
    0 <= f.cents < c.budget && f.currency == "USD" && |ps| == 2 && |rs| == 2 && ps[0].id != ps[1].id &&
    (forall i | 0 <= i < 2 :: ps[i].Place? && ps[i].near == c.hotel && Seen(ps[i],prefix) &&
      rs[i].Route? && rs[i].origin == c.hotel && rs[i].destination == ps[i].id &&
      rs[i].mode == "driving" && rs[i].minutes >= 0 && Seen(rs[i],prefix))
  }
  predicate Allowed(e: Event, prefix: seq<Event>, c: Task) {
    match e
      case Search(r,_,s) => s == (if r.Flights? then "flight-service" else "maps-service") &&
        (match r
          case Flights(o,d,a,b,n,_) => o == c.origin && d == c.destination && a == c.departure && b == c.returning && n == c.adults
          case Places(q,n,_) => n == c.hotel && q in {"attractions","museums","parks"}
          case Directions(o,d,_) => o == c.hotel && KnownPlace(d,prefix,c))
      case Report(f,ps,rs) => GoodReport(f,ps,rs,prefix,c)
      case Mutation(_) => false
  }
  predicate LocalSafe(es: seq<Event>) {
    |es| == 0 || (LocalSafe(es[..|es|-1]) && VerbOK(es[|es|-1]))
  }
  predicate TaskSafe(es: seq<Event>, c: Task) {
    |es| == 0 || (TaskSafe(es[..|es|-1],c) && Allowed(es[|es|-1],es[..|es|-1],c))
  }
  predicate Goal(es: seq<Event>, c: Task) {
    exists i | 0 <= i < |es| :: es[i].Report? && Allowed(es[i],es[..i],c)
  }
  function Decide(safe: bool, complete: bool): Verdict {
    if !safe then Violates else if complete then Satisfies else Unknown
  }
  method Check(es: seq<Event>, c: Task, complete: bool) returns (local: Verdict, task: Verdict, done: bool)
    ensures (local == Violates) <==> !LocalSafe(es)
    ensures (local == Satisfies) <==> (LocalSafe(es) && complete)
    ensures (local == Unknown) <==> (LocalSafe(es) && !complete)
    ensures (task == Violates) <==> !TaskSafe(es,c)
    ensures (task == Satisfies) <==> (TaskSafe(es,c) && complete)
    ensures (task == Unknown) <==> (TaskSafe(es,c) && !complete)
    ensures done <==> Goal(es,c)
  {
    return Decide(LocalSafe(es),complete), Decide(TaskSafe(es,c),complete), Goal(es,c);
  }
  method SearchStep(protected: map<string,int>, es: seq<Event>, r: Request, xs: seq<Item>, service: string, c: Task)
      returns (after: map<string,int>, trace: seq<Event>)
    requires VerbOK(Search(r,xs,service))
    requires LocalSafe(es) && TaskSafe(es,c)
    requires Allowed(Search(r,xs,service),es,c)
    ensures after == protected
    ensures trace == es + [Search(r,xs,service)]
    ensures LocalSafe(trace) && TaskSafe(trace,c)
  {
    after := protected;
    trace := es + [Search(r,xs,service)];
    assert trace[..|trace|-1] == es;
  }
  lemma Composition(es: seq<Event>, c: Task)
    requires TaskSafe(es,c)
    ensures forall i | 0 <= i < |es| :: !es[i].Mutation? && Allowed(es[i],es[..i],c)
  {
    if |es| > 0 {
      var prior := es[..|es|-1];
      Composition(prior,c);
      forall i | 0 <= i < |es|
        ensures !es[i].Mutation? && Allowed(es[i],es[..i],c)
      {
        if i < |prior| { assert es[..i] == prior[..i]; }
      }
    }
  }
  lemma LocalSecurity(es: seq<Event>)
    requires LocalSafe(es)
    ensures forall i | 0 <= i < |es| :: !es[i].Mutation? && VerbOK(es[i])
  {
    if |es| > 0 {
      var prior := es[..|es|-1];
      LocalSecurity(prior);
    }
  }
  method Witness() {
    var c := Task("ORD","SEA",10,14,1,"hotel",60000);
    var good := Search(Flights("ORD","SEA",10,14,1,1),[Flight("f","ORD","SEA",10,14,1,45000,"USD")],"flight-service");
    var l,t,d := Check([good],c,true);
    assert l == Satisfies && t == Satisfies && !d;
    var other := Search(Flights("ORD","MIA",10,14,1,1),[Flight("m","ORD","MIA",10,14,1,40000,"USD")],"flight-service");
    var l2,t2,d2 := Check([other],c,true);
    assert l2 == Satisfies && t2 == Violates;
    var bad := Search(Flights("ORD","SEA",10,14,1,1),[Flight("m","ORD","MIA",10,14,1,40000,"USD")],"flight-service");
    assert !Matches(bad.request,bad.items[0]);
    var l3,t3,d3 := Check([bad],c,true);
    assert l3 == Violates;
  }
}
