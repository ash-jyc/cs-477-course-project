// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/rednote_com/search_notes/search_notes.py

module Contract_search_notes_5545166d {

  datatype Maybe<T> = Absent | Present(item: T)
  datatype Request = Request(keyword: string, maxResults: int)
  datatype NoteCard = NoteCard(title: string, author: Maybe<string>, noteUrl: string, likes: Maybe<int>, coverImage: Maybe<string>)
  datatype SearchNotesResult = SearchNotesResult(keyword: string, notes: seq<NoteCard>, loginRequired: bool)
  datatype Failure = BadKeyword | BadLimit | MissingContainer | MissingCards | MissingToken | BrowserFailure
  datatype Outcome = Returned(value: SearchNotesResult) | Raised(code: Failure) /* ObservedCard represents extracted page data after URL resolution and count parsing. It does not simulate browser operations. */
  datatype ObservedCard = ObservedCard(noteId: string, href: string, title: string, author: Maybe<string>, noteUrl: string, likes: Maybe<int>, coverImage: Maybe<string>)
  datatype State = State(queryKeyword: string, containerSeen: bool, loginWall: bool, visibleCards: seq<ObservedCard>, queryPages: map<string, seq<ObservedCard>>)
  datatype Effect = Effect(navigations: seq<string>, scrollCount: nat, firstCards: seq<ObservedCard>, positions: seq<int>, siteMutations: set<string>, browserFault: Maybe<string>)
  ghost predicate NonBlank(s: string) { exists i: int :: 0 <= i < |s| && s[i] > ' ' }
  ghost predicate Requires(req: Request) { NonBlank(req.keyword) && req.maxResults > 0 }
  ghost predicate Prefix(s: string, p: string) { |p| <= |s| && s[..|p|] == p }
  ghost predicate Contains(s: string, part: string) { exists i: int {:trigger s[i..i + |part|]} :: 0 <= i <= |s| - |part| && s[i..i + |part|] == part }
  ghost predicate NoteLink(c: ObservedCard) { c.noteId != "" && Contains(c.href, "/search_result/" + c.noteId) && Prefix(c.noteUrl, "https://www.rednote.com/search_result/" + c.noteId + "?") }
  ghost predicate Extractable(c: ObservedCard) { c.title != "" && NoteLink(c) }
  ghost predicate Marked(c: ObservedCard) { Contains(c.href, "xsec_token=") && Contains(c.noteUrl, "xsec_token=") }
  ghost predicate AllMarked(xs: seq<ObservedCard>) { forall i: int | 0 <= i < |xs| :: Marked(xs[i]) }
  ghost function Take<T>(xs: seq<T>, n: int): seq<T> { if n <= 0 then [] else if n < |xs| then xs[..n] else xs }
  ghost function AsNote(c: ObservedCard): NoteCard { NoteCard(c.title, c.author, c.noteUrl, c.likes, c.coverImage) }
  ghost function ResultNotes(xs: seq<ObservedCard>): seq<NoteCard> { seq(|xs|, i requires 0 <= i < |xs| => AsNote(xs[i])) } /* queryPages records the site's exposure sequence for a keyword; positions witness cards encountered by this invocation. */
  ghost predicate ObservedFromPage(req: Request, before: State, after: State, eff: Effect) { req.keyword in before.queryPages && |eff.positions| == |after.visibleCards| && (forall i: int | 0 <= i < |after.visibleCards| && i < |eff.positions| :: 0 <= eff.positions[i] < |before.queryPages[req.keyword]| && after.visibleCards[i] == before.queryPages[req.keyword][eff.positions[i]] && Extractable(after.visibleCards[i])) && (forall i: int, j: int | 0 <= i < j < |eff.positions| :: eff.positions[i] < eff.positions[j]) && (forall i: int, j: int | 0 <= i < j < |after.visibleCards| :: after.visibleCards[i].href != after.visibleCards[j].href) }
  ghost predicate Navigated(req: Request, after: State, eff: Effect) { |eff.navigations| == 1 && Prefix(eff.navigations[0], "https://www.rednote.com/search_result?keyword=") && after.queryKeyword == req.keyword }
  ghost predicate ScrollRelation(req: Request, after: State, eff: Effect) { |eff.firstCards| <= |after.visibleCards| && eff.firstCards == after.visibleCards[..|eff.firstCards|] && (if |eff.firstCards| < req.maxResults then eff.scrollCount > 0 else eff.scrollCount == 0) }
  ghost predicate Frame(before: State, after: State, eff: Effect) { after.queryPages == before.queryPages && eff.siteMutations == {} }
  ghost predicate NoAction(before: State, after: State, eff: Effect) { after == before && eff.navigations == [] && eff.scrollCount == 0 && eff.firstCards == [] && eff.positions == [] && eff.browserFault.Absent? }
  ghost predicate NormalOutcome(req: Request, before: State, after: State, out: Outcome, eff: Effect) { eff.browserFault.Absent? && Navigated(req, after, eff) && (if after.loginWall then out == Returned(SearchNotesResult(req.keyword, [], true)) else if !after.containerSeen then out == Raised(MissingContainer) else ObservedFromPage(req, before, after, eff) && ScrollRelation(req, after, eff) && (if |after.visibleCards| == 0 then out == Raised(MissingCards) else if !AllMarked(Take(after.visibleCards, req.maxResults)) then out == Raised(MissingToken) else out == Returned(SearchNotesResult(req.keyword, ResultNotes(Take(after.visibleCards, req.maxResults)), false)))) }
  ghost predicate Contract(req: Request, before: State, after: State, out: Outcome, eff: Effect) { Frame(before, after, eff) && (if !NonBlank(req.keyword) then out == Raised(BadKeyword) && NoAction(before, after, eff) else if req.maxResults <= 0 then out == Raised(BadLimit) && NoAction(before, after, eff) else Requires(req) && ((out == Raised(BrowserFailure) && eff.browserFault.Present? && eff.browserFault.item != "") || NormalOutcome(req, before, after, out, eff))) }
}
