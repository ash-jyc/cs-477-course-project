// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/arxiv_org/get_paper_details/get_paper_details.py

module Contract_get_paper_details_701a4b2e {

  // SearchView records observed rows in site order. AbsPage records parsed citation and DOM data.
  // State and Effect abstract browser observations and navigation, not browser implementations.
  datatype Maybe<T> = Absent | Present(value: T)
  datatype Request = Request(title: string, arxivId: Maybe<string>, maxCandidates: int)
  datatype Candidate = Candidate(arxivId: string, title: string, authors: seq<string>, absUrl: string)
  datatype Paper = Paper(arxivId: string, version: Maybe<string>, title: string, authors: seq<string>, abstractText: string, submitted: Maybe<string>, lastRevised: Maybe<string>, subjects: seq<string>, comments: Maybe<string>, journalRef: Maybe<string>, doi: Maybe<string>, absUrl: string, pdfUrl: string)
  datatype MatchStatus = Exact | NoExactMatch | NoResults
  datatype Result = Result(query: string, status: MatchStatus, totalHits: int, paper: Maybe<Paper>, candidates: seq<Candidate>)
  datatype ErrorKind = InvalidRequest | ReadFailure
  datatype Outcome = Returned(result: Result) | Failed(errorKind: ErrorKind)
  datatype SearchRow = SearchRow(rowId: string, rowTitle: string, rowAuthors: seq<string>, rowAbsUrl: Maybe<string>)
  datatype SearchView = SearchView(rows: seq<SearchRow>, reportedTotal: int, emptyMarker: bool)
  datatype AbsPage = AbsPage(pageId: string, citationId: Maybe<string>, citationTitle: string, displayAuthors: seq<string>, citationAbstract: string, citationDate: Maybe<string>, parsedSubmitted: Maybe<string>, parsedRevised: Maybe<string>, parsedVersion: Maybe<string>, parsedSubjects: seq<string>, parsedComments: Maybe<string>, parsedJournalRef: Maybe<string>, citationDoi: Maybe<string>, domDoi: Maybe<string>, citationPdfUrl: Maybe<string>)
  datatype State = State(searches: map<string, SearchView>, pages: map<string, AbsPage>)
  datatype Effect = SearchVisit(searchQuery: string, startIndex: int) | AbstractVisit(visitId: string) | LoginVisit | WriteAction

  ghost function LowerCode(c: char): int { if 'A' <= c <= 'Z' then (c as int) + 32 else c as int }
  ghost predicate Alnum(c: char) { 'a' <= c <= 'z' || 'A' <= c <= 'Z' || '0' <= c <= '9' }
  ghost predicate WordStart(s: string, i: int) { 0 <= i < |s| && Alnum(s[i]) && (i == 0 || !Alnum(s[i-1])) }
  ghost predicate WordEnd(s: string, i: int, e: int) { 0 <= i < e <= |s| && (forall k | i <= k < e :: Alnum(s[k])) && (e == |s| || !Alnum(s[e])) }
  ghost function StartsBefore(s: string, i: int): set<int> { set k | 0 <= k < i && WordStart(s, k) :: k }
  ghost predicate SameWord(a: string, i: int, b: string, j: int) { exists e: int, f: int :: WordEnd(a, i, e) && WordEnd(b, j, f) && e-i == f-j && (forall k {:trigger a[i+k]} | 0 <= k < e-i :: LowerCode(a[i+k]) == LowerCode(b[j+k])) }
  ghost predicate NormalizedEqual(a: string, b: string) { |StartsBefore(a, |a|)| == |StartsBefore(b, |b|)| && (forall i | 0 <= i < |a| && WordStart(a, i) :: exists j: int :: 0 <= j < |b| && WordStart(b, j) && |StartsBefore(a, i)| == |StartsBefore(b, j)| && SameWord(a, i, b, j)) }

  ghost predicate Space(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate Trimmed(raw: string, clean: string) { exists lo: int, hi: int :: 0 <= lo <= hi <= |raw| && clean == raw[lo..hi] && (forall k | 0 <= k < lo :: Space(raw[k])) && (forall k | hi <= k < |raw| :: Space(raw[k])) && (lo == hi || (!Space(raw[lo]) && !Space(raw[hi-1]))) }
  ghost predicate PrefixCI(s: string, p: string) { |p| <= |s| && (forall i | 0 <= i < |p| :: LowerCode(s[i]) == LowerCode(p[i])) }
  ghost function PrefixLength(s: string): nat { if PrefixCI(s, "arxiv:") then |"arxiv:"| else if PrefixCI(s, "https://arxiv.org/abs/") then |"https://arxiv.org/abs/"| else if PrefixCI(s, "https://arxiv.org/pdf/") then |"https://arxiv.org/pdf/"| else if PrefixCI(s, "http://arxiv.org/abs/") then |"http://arxiv.org/abs/"| else if PrefixCI(s, "http://arxiv.org/pdf/") then |"http://arxiv.org/pdf/"| else 0 }
  ghost predicate DirectId(req: Request, id: string) { req.arxivId.Present? && (exists clean: string :: Trimmed(req.arxivId.value, clean) && clean != "" && id == clean[PrefixLength(clean)..]) }
  ghost predicate HasDirectId(req: Request) { exists id: string :: DirectId(req, id) }
  ghost predicate Requires(req: Request) { req.maxCandidates > 0 && ((exists q: string :: Trimmed(req.title, q) && q != "") || HasDirectId(req)) }

  ghost predicate PaperFrom(id: string, a: AbsPage, p: Paper) {
    a.pageId == id && a.citationTitle != "" && |a.displayAuthors| > 0 && a.citationAbstract != "" &&
    (!a.citationId.Present? || a.citationId.value == id) &&
    p.arxivId == id && p.version == a.parsedVersion && p.title == a.citationTitle &&
    p.authors == a.displayAuthors && p.abstractText == a.citationAbstract &&
    p.submitted == (if a.parsedSubmitted.Present? then a.parsedSubmitted else a.citationDate) &&
    p.lastRevised == a.parsedRevised && p.subjects == a.parsedSubjects &&
    p.comments == a.parsedComments && p.journalRef == a.parsedJournalRef &&
    p.doi == (if a.citationDoi.Present? then a.citationDoi else a.domDoi) &&
    p.absUrl == "https://arxiv.org/abs/" + id &&
    p.pdfUrl == (if a.citationPdfUrl.Present? then a.citationPdfUrl.value else "https://arxiv.org/pdf/" + id)
  }
  ghost predicate FirstMatch(v: SearchView, q: string, j: int) { 0 <= j < |v.rows| && NormalizedEqual(v.rows[j].rowTitle, q) && (forall k | 0 <= k < j :: !NormalizedEqual(v.rows[k].rowTitle, q)) }
  ghost predicate NoMatch(v: SearchView, q: string) { forall j | 0 <= j < |v.rows| :: !NormalizedEqual(v.rows[j].rowTitle, q) }
  ghost predicate CandidateFrom(c: Candidate, row: SearchRow) { row.rowId != "" && row.rowTitle != "" && c.arxivId == row.rowId && c.title == row.rowTitle && c.authors == row.rowAuthors && c.absUrl == (if row.rowAbsUrl.Present? then row.rowAbsUrl.value else "https://arxiv.org/abs/" + row.rowId) }
  ghost predicate CandidateList(cs: seq<Candidate>, v: SearchView, maximum: int) {
    |cs| <= maximum && (forall i | 0 <= i < |cs| :: exists j: int :: 0 <= j < |v.rows| && CandidateFrom(cs[i], v.rows[j])) &&
    (forall i, k | 0 <= i < k < |cs| :: cs[i].arxivId != cs[k].arxivId)
  }

  ghost predicate Frame(before: State, after: State) { after == before }
  ghost predicate SafeEffects(effects: seq<Effect>) { forall i | 0 <= i < |effects| :: !effects[i].LoginVisit? && !effects[i].WriteAction? }
  ghost predicate RouteEffects(req: Request, effects: seq<Effect>) {
    (forall i | 0 <= i < |effects| && effects[i].SearchVisit? :: !HasDirectId(req) && (exists q: string :: Trimmed(req.title, q) && effects[i].searchQuery == q)) &&
    (forall i | 0 <= i < |effects| && effects[i].AbstractVisit? && HasDirectId(req) :: exists id: string :: DirectId(req, id) && effects[i].visitId == id)
  }
  ghost predicate Searched(q: string, effects: seq<Effect>) { (exists i: int :: 0 <= i < |effects| && effects[i].SearchVisit? && effects[i].searchQuery == q && effects[i].startIndex == 0) && (forall i | 0 <= i < |effects| && effects[i].SearchVisit? :: effects[i].searchQuery == q) }
  ghost predicate AbstractOnly(id: string, effects: seq<Effect>) { (exists i: int :: 0 <= i < |effects| && effects[i].AbstractVisit? && effects[i].visitId == id) && (forall i | 0 <= i < |effects| && effects[i].AbstractVisit? :: effects[i].visitId == id) }
  ghost predicate NoAbstract(effects: seq<Effect>) { forall i | 0 <= i < |effects| :: !effects[i].AbstractVisit? }

  ghost predicate DirectSuccess(req: Request, before: State, r: Result, effects: seq<Effect>) {
    exists id: string, title: string :: DirectId(req, id) && Trimmed(req.title, title) &&
                                        r.query == (if title != "" then title else id) && r.status == Exact && r.totalHits == 1 &&
                                        r.paper.Present? && r.candidates == [] && id in before.pages &&
                                        PaperFrom(id, before.pages[id], r.paper.value) && AbstractOnly(id, effects) &&
                                        (forall i | 0 <= i < |effects| :: !effects[i].SearchVisit?)
  }
  ghost predicate TitleSuccess(req: Request, before: State, r: Result, effects: seq<Effect>) {
    !HasDirectId(req) && (exists q: string, v: SearchView ::
                            Trimmed(req.title, q) && q != "" && q in before.searches && v == before.searches[q] &&
                            r.query == q && Searched(q, effects) &&
                            ((v.emptyMarker && v.reportedTotal == 0 && v.rows == [] && r.status == NoResults && r.totalHits == 0 && r.paper.Absent? && r.candidates == [] && NoAbstract(effects)) ||
                             (!v.emptyMarker && v.reportedTotal > 0 && |v.rows| > 0 && r.totalHits == v.reportedTotal &&
                              ((r.status == Exact && r.paper.Present? && r.candidates == [] &&
                                (exists j: int :: FirstMatch(v, q, j) && v.rows[j].rowId in before.pages && PaperFrom(v.rows[j].rowId, before.pages[v.rows[j].rowId], r.paper.value) && AbstractOnly(v.rows[j].rowId, effects))) ||
                               (r.status == NoExactMatch && NoMatch(v, q) && r.paper.Absent? && CandidateList(r.candidates, v, req.maxCandidates) && NoAbstract(effects))))))
  }
  // Contract applies to every invocation; Requires distinguishes valid input from validation failure.
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, effects: seq<Effect>) {
    Frame(before, after) && SafeEffects(effects) &&
    (if !Requires(req) then outcome.Failed? && outcome.errorKind == InvalidRequest && effects == []
     else RouteEffects(req, effects) &&
          (if outcome.Failed? then outcome.errorKind == ReadFailure
           else (if HasDirectId(req) then DirectSuccess(req, before, outcome.result, effects)
                 else TitleSuccess(req, before, outcome.result, effects))))
  }
}
