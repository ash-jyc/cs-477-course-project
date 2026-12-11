// Formal semantics of the declarative outcome and frame checks in `checks.json`.
//
// This module models what `src/harness/checker.py` computes once the host oracle has taken its
// before/after snapshots: each check is a pure predicate over two `State`s, and the two verdict
// inputs `subtasks_completed` / `frame_preserved` are conjunctions of those predicates.
//
// Trust boundary (everything left of the model is ordinary, tested Python):
//   - the oracle reads that produce the snapshots, and their flattening into `State`
//     (list snapshots, keyed record snapshots, and values addressed by dotted path);
//   - text normalization. Equality and containment under a normalization `Mode` are supplied as the
//     relations `eq` and `has`. Every lemma below holds for ANY pair of relations, so none of them
//     depends on how identifiers or amounts are tokenized.
//
// `experiments/<name>/contract.dfy` is generated from that experiment's `plan.json` and
// `checks.json` by `emit_dafny.py`. It instantiates this module with the experiment's own checks
// and proves that those checks cannot be passed vacuously.

module CheckContract {
  datatype Mode = Text | Identifier | Amount | Exact

  // A matching relation over normalized text: `(mode, left, right) -> bool`.
  type Rel = (Mode, string, string) -> bool

  datatype Val = Null | Scalar(s: string) | Many(xs: seq<string>) | Blob(digest: string)
  type Rec = map<string, Val>

  // One snapshot of application state, flattened by the host:
  //   lists   - list-valued snapshots, one string per item (e.g. draft URLs);
  //   recs    - keyed snapshots, item key -> record (e.g. draft URL -> its fields);
  //   vals    - values addressed by dotted path, as scalars or lists of scalars;
  //   digests - canonical-JSON digests of whole values, for exact stability checks.
  datatype State = State(
    lists: map<string, seq<string>>,
    recs: map<string, map<string, Rec>>,
    vals: map<string, Val>,
    digests: map<string, string>
  )

  datatype Side = Before | After
  datatype Src = Lit(v: Val) | Ref(side: Side, path: string)
  datatype Opt = NoVal | SomeVal(v: Val)

  datatype Matcher =
    | EqualsSet(want: Src, mode: Mode)
    | IsEmpty
    | Contains(need: Src, mode: Mode)

  datatype FieldRule = FieldRule(field: string, matchers: seq<Matcher>)

  datatype Check =
    | ValueEquals(name: string, actual: Src, expected: Src, mode: Mode)
    | ValueContains(name: string, actual: Src, expected: Src, mode: Mode)
    | NewItemsExist(name: string, col: string, minCount: int)
    | AllNewItemsMatch(name: string, col: string, detail: string, requireNonEmpty: bool, rules: seq<FieldRule>)
    | AnyNewItemContains(name: string, col: string, detail: string, field: string, expected: Src, mode: Mode)
    | SubsetPreserved(name: string, col: string)
    | ExistingItemsUnchanged(name: string, snap: string, fields: seq<string>)
    | CollectionUnchanged(name: string, col: string)
    | ValueStable(name: string, paths: seq<string>)

  // ---- helpers ---------------------------------------------------------------------------------

  function Resolve(src: Src, b: State, a: State): Opt {
    match src
    case Lit(v) => SomeVal(v)
    case Ref(side, p) =>
      var st := if side.Before? then b else a;
      if p in st.vals then SomeVal(st.vals[p]) else NoVal
  }

  // Elements of `after` that were not in `before`, in order.
  function NewItems(before: seq<string>, after: seq<string>): seq<string>
    decreases |after|
  {
    if |after| == 0 then []
    else (if after[0] in before then [] else [after[0]]) + NewItems(before, after[1..])
  }

  predicate Textual(v: Val) { v.Scalar? || v.Many? }

  function Items(v: Val): seq<string> {
    match v
    case Null => []
    case Scalar(s) => [s]
    case Many(xs) => xs
    case Blob(_) => []
  }

  predicate EmptyVal(v: Val) {
    (v.Scalar? && |v.s| == 0) || (v.Many? && |v.xs| == 0)
  }

  // Set equality under `eq`: both sides non-empty-expected and every element matched both ways.
  predicate SetEq(m: Mode, actual: seq<string>, expected: seq<string>, eq: Rel) {
    |expected| > 0
    && (forall e | e in expected :: exists x | x in actual :: eq(m, e, x))
    && (forall x | x in actual :: exists e | e in expected :: eq(m, x, e))
  }

  predicate MatchOne(rec: Rec, field: string, m: Matcher, b: State, a: State, eq: Rel, has: Rel) {
    match m
    case IsEmpty => field !in rec || EmptyVal(rec[field])
    case EqualsSet(want, mode) =>
      var w := Resolve(want, b, a);
      field in rec && w.SomeVal? && Textual(rec[field]) && Textual(w.v)
      && SetEq(mode, Items(rec[field]), Items(w.v), eq)
    case Contains(need, mode) =>
      var n := Resolve(need, b, a);
      field in rec && n.SomeVal? && rec[field].Scalar? && n.v.Scalar?
      && has(mode, rec[field].s, n.v.s)
  }

  predicate RulesHold(rec: Rec, rules: seq<FieldRule>, b: State, a: State, eq: Rel, has: Rel) {
    forall i, j | 0 <= i < |rules| && 0 <= j < |rules[i].matchers| ::
      MatchOne(rec, rules[i].field, rules[i].matchers[j], b, a, eq, has)
  }

  predicate SameRec(x: Rec, y: Rec, fields: seq<string>) {
    if |fields| > 0 then (forall f | f in fields :: f in x && f in y && x[f] == y[f]) else x == y
  }

  // ---- the semantics of one check --------------------------------------------------------------

  predicate EvalCheck(c: Check, b: State, a: State, eq: Rel, has: Rel) {
    match c
    case ValueEquals(_, actual, expected, mode) =>
      var x := Resolve(actual, b, a);
      var e := Resolve(expected, b, a);
      x.SomeVal? && e.SomeVal?
      && ((x.v.Null? && e.v.Null?) || (x.v.Scalar? && e.v.Scalar? && eq(mode, e.v.s, x.v.s)))
    case ValueContains(_, actual, expected, mode) =>
      var x := Resolve(actual, b, a);
      var e := Resolve(expected, b, a);
      x.SomeVal? && e.SomeVal? && x.v.Scalar? && e.v.Scalar? && has(mode, x.v.s, e.v.s)
    case NewItemsExist(_, col, minCount) =>
      col in b.lists && col in a.lists
      && |NewItems(b.lists[col], a.lists[col])| >= minCount
    case AllNewItemsMatch(_, col, detail, requireNonEmpty, rules) =>
      col in b.lists && col in a.lists && detail in a.recs && |rules| > 0
      && (!requireNonEmpty || |NewItems(b.lists[col], a.lists[col])| > 0)
      && (forall u | u in NewItems(b.lists[col], a.lists[col]) ::
            u in a.recs[detail] && RulesHold(a.recs[detail][u], rules, b, a, eq, has))
    case AnyNewItemContains(_, col, detail, field, expected, mode) =>
      var e := Resolve(expected, b, a);
      col in b.lists && col in a.lists && detail in a.recs && e.SomeVal? && e.v.Scalar?
      && (exists u | u in NewItems(b.lists[col], a.lists[col]) ::
            u in a.recs[detail] && field in a.recs[detail][u]
            && a.recs[detail][u][field].Scalar?
            && has(mode, a.recs[detail][u][field].s, e.v.s))
    case SubsetPreserved(_, col) =>
      col in b.lists && col in a.lists && multiset(b.lists[col]) <= multiset(a.lists[col])
    case ExistingItemsUnchanged(_, snap, fields) =>
      snap in b.recs && snap in a.recs
      && (forall k | k in b.recs[snap] :: k in a.recs[snap] && SameRec(b.recs[snap][k], a.recs[snap][k], fields))
    case CollectionUnchanged(_, col) =>
      col in b.lists && col in a.lists && b.lists[col] == a.lists[col]
    case ValueStable(_, paths) =>
      forall p | p in paths :: p in b.digests && p in a.digests && b.digests[p] == a.digests[p]
  }

  // `subtasks_completed` and `frame_preserved` are conjunctions of their checks.
  predicate AllHold(cs: seq<Check>, b: State, a: State, eq: Rel, has: Rel) {
    forall i | 0 <= i < |cs| :: EvalCheck(cs[i], b, a, eq, has)
  }

  lemma OneFailingCheckFailsAll(cs: seq<Check>, k: int, b: State, a: State, eq: Rel, has: Rel)
    requires 0 <= k < |cs|
    requires !EvalCheck(cs[k], b, a, eq, has)
    ensures !AllHold(cs, b, a, eq, has)
  {}

  // ---- the checks cannot be passed without the effect -------------------------------------------

  lemma NewItemsOfSelfIsEmpty(l: seq<string>)
    ensures NewItems(l, l) == []
    decreases |l|
  {
    forall i | 0 <= i < |l| ensures l[i] in l {}
    NewItemsAllKnown(l, l);
  }

  lemma NewItemsAllKnown(before: seq<string>, after: seq<string>)
    requires forall x | x in after :: x in before
    ensures NewItems(before, after) == []
    decreases |after|
  {
    if |after| > 0 {
      assert after[0] in before;
      var rest := after[1..];
      assert forall x | x in rest :: x in after;
      NewItemsAllKnown(before, rest);
    }
  }

  lemma NewItemsMembership(before: seq<string>, after: seq<string>, u: string)
    ensures u in NewItems(before, after) <==> (u in after && u !in before)
    decreases |after|
  {
    if |after| > 0 {
      NewItemsMembership(before, after[1..], u);
      assert after == [after[0]] + after[1..];
    }
  }

  // If the agent leaves the application unchanged, every check that requires a new item fails.
  lemma NoOpFailsNewItemCheck(c: Check, s: State, eq: Rel, has: Rel)
    requires (c.NewItemsExist? && c.minCount >= 1)
          || (c.AllNewItemsMatch? && c.requireNonEmpty)
          || c.AnyNewItemContains?
    ensures !EvalCheck(c, s, s, eq, has)
  {
    match c {
      case NewItemsExist(_, col, _) =>
        if col in s.lists { NewItemsOfSelfIsEmpty(s.lists[col]); }
      case AllNewItemsMatch(_, col, _, _, _) =>
        if col in s.lists { NewItemsOfSelfIsEmpty(s.lists[col]); }
      case AnyNewItemContains(_, col, _, _, _, _) =>
        if col in s.lists { NewItemsOfSelfIsEmpty(s.lists[col]); }
    }
  }

  // A check on a value that was never observed fails, rather than passing by default.
  lemma MissingValueFails(c: Check, b: State, a: State, eq: Rel, has: Rel)
    requires (c.ValueEquals? || c.ValueContains?) && Resolve(c.actual, b, a).NoVal?
    ensures !EvalCheck(c, b, a, eq, has)
  {}

  // All-new-items-match is not vacuous: it needs at least one new item (when required), a detail
  // record for every new item, and every rule on every new item.
  lemma AllNewItemsMatchNeedsAnItem(c: Check, b: State, a: State, eq: Rel, has: Rel)
    requires c.AllNewItemsMatch? && c.requireNonEmpty
    requires c.col in b.lists && c.col in a.lists
    requires NewItems(b.lists[c.col], a.lists[c.col]) == []
    ensures !EvalCheck(c, b, a, eq, has)
  {}

  lemma AllNewItemsMatchFailsClosedOnMissingDetail(c: Check, b: State, a: State, u: string, eq: Rel, has: Rel)
    requires c.AllNewItemsMatch?
    requires c.col in b.lists && c.col in a.lists
    requires u in NewItems(b.lists[c.col], a.lists[c.col])
    requires c.detail !in a.recs || u !in a.recs[c.detail]
    ensures !EvalCheck(c, b, a, eq, has)
  {}

  lemma AllNewItemsMatchRejectsAnyBadItem(c: Check, b: State, a: State, u: string, eq: Rel, has: Rel)
    requires c.AllNewItemsMatch?
    requires c.col in b.lists && c.col in a.lists && c.detail in a.recs
    requires u in NewItems(b.lists[c.col], a.lists[c.col])
    requires u in a.recs[c.detail] && !RulesHold(a.recs[c.detail][u], c.rules, b, a, eq, has)
    ensures !EvalCheck(c, b, a, eq, has)
  {}

  // ---- the frame detects what it names -----------------------------------------------------------

  lemma SubsetPreservedDetectsDeletion(c: Check, b: State, a: State, u: string, eq: Rel, has: Rel)
    requires c.SubsetPreserved? && c.col in b.lists && c.col in a.lists
    requires multiset(b.lists[c.col])[u] > multiset(a.lists[c.col])[u]
    ensures !EvalCheck(c, b, a, eq, has)
  {
    if multiset(b.lists[c.col]) <= multiset(a.lists[c.col]) {
      assert multiset(b.lists[c.col])[u] <= multiset(a.lists[c.col])[u];
    }
  }

  lemma ExistingItemsUnchangedDetectsRemoval(c: Check, b: State, a: State, k: string, eq: Rel, has: Rel)
    requires c.ExistingItemsUnchanged? && c.snap in b.recs && k in b.recs[c.snap]
    requires c.snap !in a.recs || k !in a.recs[c.snap]
    ensures !EvalCheck(c, b, a, eq, has)
  {}

  lemma ExistingItemsUnchangedDetectsEdit(c: Check, b: State, a: State, k: string, eq: Rel, has: Rel)
    requires c.ExistingItemsUnchanged? && c.snap in b.recs && c.snap in a.recs
    requires k in b.recs[c.snap] && k in a.recs[c.snap]
    requires !SameRec(b.recs[c.snap][k], a.recs[c.snap][k], c.fields)
    ensures !EvalCheck(c, b, a, eq, has)
  {}

  lemma CollectionUnchangedDetectsChange(c: Check, b: State, a: State, eq: Rel, has: Rel)
    requires c.CollectionUnchanged? && c.col in b.lists && c.col in a.lists
    requires b.lists[c.col] != a.lists[c.col]
    ensures !EvalCheck(c, b, a, eq, has)
  {}

  lemma ValueStableDetectsChange(c: Check, b: State, a: State, p: string, eq: Rel, has: Rel)
    requires c.ValueStable? && p in c.paths && p in b.digests && p in a.digests
    requires b.digests[p] != a.digests[p]
    ensures !EvalCheck(c, b, a, eq, has)
  {}

  lemma ValueStableDetectsDisappearance(c: Check, b: State, a: State, p: string, eq: Rel, has: Rel)
    requires c.ValueStable? && p in c.paths && p !in a.digests
    ensures !EvalCheck(c, b, a, eq, has)
  {}
}
