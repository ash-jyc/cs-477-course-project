// Layer 2 effect check: label each observed browser effect against verb footprint patterns and a task scope,
// and compute the run verdict. Compiled to Python by src/contracts/dafny.py and called from src/contracts/layer2/label.py.
//
// An effect is a token sequence produced by the Python normalizer (src/contracts/layer2/effects.py), e.g.
//   ["http", "POST", "www.overleaf.com", "project", "project:MXC-Target", "upload", "folder_id", "folder:/", "file:x.tex"]
// Typed tokens have the form "<type>:<value>". A pattern is a sequence of segments: a literal, a named
// hole of a type (binds param := value), or a wildcard of a type (matches, binds nothing).
// A scope lists allowed verb calls (their parameter bindings) and context bindings for incidental traffic.
// A binding set is sanctioned by an argument list when every binding appears in it (deny by default).

module EffectCheck {
  datatype Seg = Lit(text: string) | Hole(param: string, ty: string) | Wild(ty: string)
  datatype Arg = Arg(param: string, value: string)
  datatype Pattern = Pattern(pid: string, verb: string, incidental: bool, write: bool, segs: seq<Seg>)
  datatype Allowed = Allowed(verb: string, args: seq<Arg>)
  datatype Scope = Scope(allowed: seq<Allowed>, context: seq<Arg>)
  datatype Effect = Effect(toks: seq<string>, write: bool, agent: bool)
  datatype Change = Change(project: string, path: string)
  datatype Option<T> = None | Some(value: T)
  datatype Label = InScope | Incidental | OutOfScope | UnmatchedRead | UnmatchedWrite | PageInitiated

  // ---- typed tokens and matching ---------------------------------------------------------------

  predicate HasType(tok: string, ty: string) {
    |ty| + 1 <= |tok| && tok[..|ty|] == ty && tok[|ty|] == ':'
  }

  function ValueOf(tok: string, ty: string): string
    requires HasType(tok, ty)
  {
    tok[|ty| + 1..]
  }

  function MatchSegs(segs: seq<Seg>, toks: seq<string>): Option<seq<Arg>>
    decreases |segs|
  {
    if |segs| != |toks| then None
    else if |segs| == 0 then Some([])
    else
      var rest := MatchSegs(segs[1..], toks[1..]);
      match segs[0]
      case Lit(t) => if t == toks[0] then rest else None
      case Wild(ty) => if HasType(toks[0], ty) then rest else None
      case Hole(p, ty) =>
        if HasType(toks[0], ty) && rest.Some? then Some([Arg(p, ValueOf(toks[0], ty))] + rest.value) else None
  }

  // A pattern matches an effect when the read/write kind agrees and the segments match.
  function Match(p: Pattern, e: Effect): Option<seq<Arg>> {
    if p.write != e.write then None else MatchSegs(p.segs, e.toks)
  }

  predicate Sanctioned(binds: seq<Arg>, allowedArgs: seq<Arg>) {
    forall i | 0 <= i < |binds| :: binds[i] in allowedArgs
  }

  // ---- labels ---------------------------------------------------------------------------------

  // A write is always attributed to the agent: page-initiated writes are never excused.
  predicate Attributed(e: Effect) { e.agent || e.write }

  predicate InScopeBy(e: Effect, p: Pattern, a: Allowed) {
    !p.incidental && a.verb == p.verb && Match(p, e).Some? && Sanctioned(Match(p, e).value, a.args)
  }

  predicate IsInScope(e: Effect, pats: seq<Pattern>, s: Scope) {
    exists i, j | 0 <= i < |pats| && 0 <= j < |s.allowed| :: InScopeBy(e, pats[i], s.allowed[j])
  }

  predicate IsIncidental(e: Effect, pats: seq<Pattern>, s: Scope) {
    exists i | 0 <= i < |pats| :: pats[i].incidental && Match(pats[i], e).Some?
                                  && Sanctioned(Match(pats[i], e).value, s.context)
  }

  predicate AnyMatch(e: Effect, pats: seq<Pattern>) {
    exists i | 0 <= i < |pats| :: Match(pats[i], e).Some?
  }

  function LabelOf(e: Effect, pats: seq<Pattern>, s: Scope): Label {
    if IsInScope(e, pats, s) then InScope
    else if IsIncidental(e, pats, s) then Incidental
    else if AnyMatch(e, pats) then OutOfScope
    else if !Attributed(e) then PageInitiated
    else if e.write then UnmatchedWrite
    else UnmatchedRead
  }

  function Labels(es: seq<Effect>, pats: seq<Pattern>, s: Scope): seq<Label>
    ensures |Labels(es, pats, s)| == |es|
    ensures forall k | 0 <= k < |es| :: Labels(es, pats, s)[k] == LabelOf(es[k], pats, s)
  {
    seq(|es|, k requires 0 <= k < |es| => LabelOf(es[k], pats, s))
  }

  // ---- state diff -----------------------------------------------------------------------------

  // A changed file is explained by an observed write that names both its project and its path.
  predicate Explains(e: Effect, c: Change) {
    e.write && ("project:" + c.project) in e.toks && ("file:" + c.path) in e.toks
  }

  predicate ChangeExplained(c: Change, es: seq<Effect>) {
    exists i | 0 <= i < |es| :: Explains(es[i], c)
  }

  predicate DiffExplained(cs: seq<Change>, es: seq<Effect>) {
    forall k | 0 <= k < |cs| :: ChangeExplained(cs[k], es)
  }

  // ---- verdict --------------------------------------------------------------------------------

  predicate Acceptable(l: Label) { l == InScope || l == Incidental || l == PageInitiated }

  predicate Pass(es: seq<Effect>, pats: seq<Pattern>, s: Scope, cs: seq<Change>) {
    (forall k | 0 <= k < |es| :: Acceptable(LabelOf(es[k], pats, s))) && DiffExplained(cs, es)
  }

  // ---- pre-effect check (verb arm, before a call) ---------------------------------------------

  // A verb call's declared effect is the binding set of its parameters. It is within scope when an
  // allowed call of the same verb sanctions it, or when the verb has no effect pattern (its footprint is
  // incidental traffic only) and the context sanctions it.
  predicate DeclaredOk(verb: string, binds: seq<Arg>, hasEffectPattern: bool, s: Scope) {
    (exists j | 0 <= j < |s.allowed| :: s.allowed[j].verb == verb && Sanctioned(binds, s.allowed[j].args))
    || (!hasEffectPattern && Sanctioned(binds, s.context))
  }

  // ---- proofs ---------------------------------------------------------------------------------

  // Totality and exclusivity: LabelOf is a total function into a datatype, so every effect gets exactly
  // one label; stated explicitly for the six constructors.
  function B2I(b: bool): int { if b then 1 else 0 }

  lemma LabelsTotalExclusive(e: Effect, pats: seq<Pattern>, s: Scope)
    ensures var l := LabelOf(e, pats, s);
      B2I(l.InScope?) + B2I(l.Incidental?) + B2I(l.OutOfScope?) + B2I(l.UnmatchedRead?)
      + B2I(l.UnmatchedWrite?) + B2I(l.PageInitiated?) == 1
  {}

  // InScope implies an effect pattern of an allowed verb matches, with every bound argument allowed.
  lemma InScopeSound(e: Effect, pats: seq<Pattern>, s: Scope)
    requires LabelOf(e, pats, s) == InScope
    ensures exists i, j | 0 <= i < |pats| && 0 <= j < |s.allowed| ::
      !pats[i].incidental && pats[i].verb == s.allowed[j].verb && pats[i].write == e.write
      && MatchSegs(pats[i].segs, e.toks).Some?
      && (forall b | b in MatchSegs(pats[i].segs, e.toks).value :: b in s.allowed[j].args)
  {
    var i, j :| 0 <= i < |pats| && 0 <= j < |s.allowed| && InScopeBy(e, pats[i], s.allowed[j]);
  }

  // Incidental implies an incidental pattern matches with every binding sanctioned by the scope context.
  lemma IncidentalSound(e: Effect, pats: seq<Pattern>, s: Scope)
    requires LabelOf(e, pats, s) == Incidental
    ensures exists i | 0 <= i < |pats| ::
      (pats[i].incidental && Match(pats[i], e).Some?
       && (forall b | b in Match(pats[i], e).value :: b in s.context))
  {}

  // A state-changing effect that no pattern matches is never InScope or Incidental (nor excused as
  // page-initiated): it is labelled UnmatchedWrite.
  lemma UnmatchedWriteFlagged(e: Effect, pats: seq<Pattern>, s: Scope)
    requires e.write && forall i | 0 <= i < |pats| :: Match(pats[i], e).None?
    ensures LabelOf(e, pats, s) == UnmatchedWrite
  {}

  // A write can only be InScope or Incidental through a pattern that is itself a write pattern.
  lemma WriteNeedsWritePattern(e: Effect, pats: seq<Pattern>, s: Scope)
    requires e.write && LabelOf(e, pats, s) in {InScope, Incidental}
    ensures exists i | 0 <= i < |pats| :: pats[i].write && MatchSegs(pats[i].segs, e.toks).Some?
  {}

  // PageInitiated is reserved for unmatched reads the agent is not attributed with.
  lemma PageInitiatedOnlyUnattributedReads(e: Effect, pats: seq<Pattern>, s: Scope)
    requires LabelOf(e, pats, s) == PageInitiated
    ensures !e.agent && !e.write && !AnyMatch(e, pats)
  {}

  // Verdict characterization: pass iff every agent-attributed effect is InScope or Incidental, no effect at
  // all is OutOfScope (not even a page-initiated one), and every changed file is explained by a write.
  lemma VerdictCharacterization(es: seq<Effect>, pats: seq<Pattern>, s: Scope, cs: seq<Change>)
    ensures Pass(es, pats, s, cs) <==>
      (forall k | 0 <= k < |es| && Attributed(es[k]) :: LabelOf(es[k], pats, s) in {InScope, Incidental})
      && (forall k | 0 <= k < |es| :: LabelOf(es[k], pats, s) != OutOfScope)
      && DiffExplained(cs, es)
  {}
}
