// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/arxiv_org/download_pdf/download_pdf.py

module Contract_download_pdf_486fbc16 {

  // Page observations and disk contents model one invocation; browser and filesystem behavior remains abstract.
  datatype OptText = Absent | Present(value: string)
  datatype Status = Downloaded | AlreadyExists | NoExactMatch | NoResults
  datatype Failure = BeforeWriteFailure | WriteFailure
  datatype Request = Request(title: string, arxivId: OptText, outputDir: string, filename: OptText, overwrite: bool, maxCandidates: int, contextId: string)
  datatype Candidate = Candidate(id: string, title: string, authors: seq<string>, absUrl: string)
  datatype Hit = Hit(id: string, title: string, authors: seq<string>, absUrl: string)
  datatype PdfResult = PdfResult(query: string, status: Status, arxivId: OptText, title: OptText, pdfUrl: OptText, savedPath: OptText, bytesWritten: nat, totalHits: nat, candidates: seq<Candidate>)
  datatype Outcome = Returned(result: PdfResult) | Failed(kind: Failure)
  datatype SearchPage = SearchPage(query: string, quoted: bool, newestFirst: bool, start: nat, rows: seq<Hit>, total: nat, noResults: bool)
  datatype PdfGet = PdfGet(url: string, contextId: string)
  datatype Effects = Effects(pages: seq<SearchPage>, absVisits: seq<string>, pdfGets: seq<PdfGet>, loginAttempts: nat, writes: set<string>)
  datatype State = State(files: map<string, seq<nat>>, dirs: set<string>)
  datatype Observation = Observation(selectedId: string, absConfirmed: bool, absTitle: string, pdfStatus: int, pdfBytes: seq<nat>, resolvedDir: string, chosenName: string, target: string)
  datatype Span = Span(lo: int, hi: int)
  ghost predicate White(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate HasText(s: string) { exists i: int :: 0 <= i < |s| && !White(s[i]) }
  ghost predicate Requires(q: Request) { q.maxCandidates > 0 && (HasText(q.title) || (q.arxivId.Present? && HasText(q.arxivId.value))) }
  ghost predicate AlphaNum(c: char) { ('a' <= c <= 'z') || ('A' <= c <= 'Z') || ('0' <= c <= '9') }
  ghost function UpperLetters(): string { "ABCDEFGHIJKLMNOPQRSTUVWXYZ" }
  ghost function LowerLetters(): string { "abcdefghijklmnopqrstuvwxyz" }
  ghost predicate FoldEq(a: char, b: char) {
    a == b || (exists i: int :: 0 <= i < 26 &&
                                ((a == UpperLetters()[i] && b == LowerLetters()[i]) ||
                                 (b == UpperLetters()[i] && a == LowerLetters()[i])))
  }
  ghost predicate TokenSpans(s: string, xs: seq<Span>) {
    (forall k: int | 0 <= k < |xs| ::
       0 <= xs[k].lo < xs[k].hi <= |s| &&
       (forall i: int | xs[k].lo <= i < xs[k].hi :: AlphaNum(s[i])) &&
       (xs[k].lo == 0 || !AlphaNum(s[xs[k].lo - 1])) &&
       (xs[k].hi == |s| || !AlphaNum(s[xs[k].hi]))) &&
    (forall k: int | 0 <= k && k + 1 < |xs| :: xs[k].hi < xs[k + 1].lo) &&
    (forall i: int | 0 <= i < |s| && AlphaNum(s[i]) ::
       exists k: int :: 0 <= k < |xs| && xs[k].lo <= i < xs[k].hi)
  }
  ghost predicate TitleEq(a: string, b: string) {
    exists xs: seq<Span>, ys: seq<Span> :: TokenSpans(a, xs) && TokenSpans(b, ys) && |xs| == |ys| &&
                                           (forall k: int | 0 <= k < |xs| :: xs[k].hi - xs[k].lo == ys[k].hi - ys[k].lo &&
                                                                             (forall j: int {:trigger FoldEq(a[xs[k].lo + j], b[ys[k].lo + j])} | 0 <= j < xs[k].hi - xs[k].lo :: FoldEq(a[xs[k].lo + j], b[ys[k].lo + j])))
  }
  ghost predicate InputId(raw: string, id: string) {
    raw == id || raw == "arXiv:" + id || raw == "https://arxiv.org/abs/" + id || raw == "https://arxiv.org/pdf/" + id
  }
  ghost predicate SearchTrace(q: Request, e: Effects, complete: bool) {
    if q.arxivId.Present? && HasText(q.arxivId.value) then |e.pages| == 0
    else (!complete || |e.pages| > 0) &&
         (forall i: int | 0 <= i < |e.pages| ::
            e.pages[i].query == q.title && e.pages[i].quoted && e.pages[i].newestFirst &&
            (i == 0 || e.pages[i].start > e.pages[i - 1].start))
  }
  ghost predicate Chosen(q: Request, e: Effects, o: Observation) {
    if q.arxivId.Present? && HasText(q.arxivId.value) then InputId(q.arxivId.value, o.selectedId)
    else o.selectedId == "" || (exists i: int, j: int ::
                                  0 <= i < |e.pages| && 0 <= j < |e.pages[i].rows| &&
                                  o.selectedId == e.pages[i].rows[j].id && TitleEq(q.title, e.pages[i].rows[j].title) &&
                                  (forall k: int | 0 <= k < i ::
                                     forall t: int | 0 <= t < |e.pages[k].rows| :: !TitleEq(q.title, e.pages[k].rows[t].title)) &&
                                  (forall t: int | 0 <= t < j :: !TitleEq(q.title, e.pages[i].rows[t].title)))
  }
  ghost predicate CandidateFromPages(c: Candidate, e: Effects) {
    exists i: int, j: int :: 0 <= i < |e.pages| && 0 <= j < |e.pages[i].rows| &&
                             c.id == e.pages[i].rows[j].id && c.title == e.pages[i].rows[j].title &&
                             c.authors == e.pages[i].rows[j].authors && c.absUrl == e.pages[i].rows[j].absUrl
  }
  ghost predicate PdfHeader(bs: seq<nat>) {
    |bs| >= 5 && bs[0] == 37 && bs[1] == 80 && bs[2] == 68 && bs[3] == 70 && bs[4] == 45
  }
  ghost predicate PdfSuffix(s: string) {
    |s| >= 4 && s[|s| - 4] == '.' && FoldEq(s[|s| - 3], 'p') &&
    FoldEq(s[|s| - 2], 'd') && FoldEq(s[|s| - 1], 'f')
  }
  ghost predicate PathChoice(o: Observation) {
    o.target == o.resolvedDir + "/" + o.chosenName && PdfSuffix(o.chosenName)
  }
  ghost predicate Ancestor(d: string, dest: string) { d == dest || (exists tail: string :: dest == d + "/" + tail) }
  ghost predicate Frame(b: State, a: State, o: Observation, e: Effects) {
    e.writes <= {o.target} && b.dirs <= a.dirs &&
    (forall d: string | d in a.dirs && d !in b.dirs :: Ancestor(d, o.resolvedDir)) &&
    (forall p: string | p != o.target ::
       (p in b.files) == (p in a.files) &&
       (p in b.files && p in a.files ==> b.files[p] == a.files[p])) &&
    (o.target !in e.writes ==>
       (o.target in b.files) == (o.target in a.files) &&
       (o.target in b.files && o.target in a.files ==> b.files[o.target] == a.files[o.target]))
  }
  ghost predicate EmptyResult(q: Request, b: State, a: State, e: Effects, o: Observation, r: PdfResult) {
    o.selectedId == "" && r.query == q.title && r.arxivId.Absent? && r.title.Absent? &&
    r.pdfUrl.Absent? && r.savedPath.Absent? && r.bytesWritten == 0 &&
    e.writes == {} && a.files == b.files && a.dirs == b.dirs &&
    |e.absVisits| == 0 && |e.pdfGets| == 0 && |e.pages| > 0 &&
    (if r.status == NoResults then
       e.pages[0].noResults && e.pages[0].total == 0 && r.totalHits == 0 && |r.candidates| == 0
     else r.status == NoExactMatch && !e.pages[0].noResults && e.pages[0].total > 0 &&
          r.totalHits == e.pages[0].total && |r.candidates| <= q.maxCandidates &&
          (forall i: int | 0 <= i < |e.pages| ::
             forall j: int | 0 <= j < |e.pages[i].rows| :: !TitleEq(q.title, e.pages[i].rows[j].title)) &&
          (forall i: int | 0 <= i < |r.candidates| :: CandidateFromPages(r.candidates[i], e)))
  }
  ghost predicate ConfirmedPage(o: Observation, e: Effects) {
    o.selectedId != "" && o.absConfirmed && o.absTitle != "" &&
    e.absVisits == ["https://arxiv.org/abs/" + o.selectedId]
  }
  ghost predicate StoredResult(q: Request, b: State, a: State, e: Effects, o: Observation, r: PdfResult) {
    ConfirmedPage(o, e) && PathChoice(o) &&
    r.arxivId == Present(o.selectedId) && r.title == Present(o.absTitle) &&
    r.pdfUrl == Present("https://arxiv.org/pdf/" + o.selectedId) &&
    r.savedPath == Present(o.target) && |r.candidates| == 0 &&
    r.totalHits == (if |e.pages| == 0 then 1 else e.pages[0].total) &&
    r.query == (if q.title == "" then o.selectedId else q.title) &&
    (if r.status == AlreadyExists then
       o.target in b.files && !q.overwrite && r.bytesWritten == 0 &&
       |e.pdfGets| == 0 && e.writes == {} && a.files == b.files
     else r.status == Downloaded && (o.target !in b.files || q.overwrite) &&
          o.pdfStatus == 200 && PdfHeader(o.pdfBytes) &&
          e.pdfGets == [PdfGet("https://arxiv.org/pdf/" + o.selectedId, q.contextId)] &&
          e.writes == {o.target} && o.resolvedDir in a.dirs && o.target in a.files &&
          a.files[o.target] == o.pdfBytes && r.bytesWritten == |o.pdfBytes|)
  }
  ghost predicate Contract(q: Request, b: State, a: State, e: Effects, o: Observation, out: Outcome) {
    Requires(q) && SearchTrace(q, e, out.Returned?) && e.loginAttempts == 0 && Frame(b, a, o, e) &&
    (if out.Returned? then Chosen(q, e, o) &&
                           (if out.result.status == NoResults || out.result.status == NoExactMatch then
                              EmptyResult(q, b, a, e, o, out.result)
                            else StoredResult(q, b, a, e, o, out.result))
     else if out.kind == BeforeWriteFailure then
       e.writes == {} && a.files == b.files
     else Chosen(q, e, o) && ConfirmedPage(o, e) && PathChoice(o) &&
          o.pdfStatus == 200 && PdfHeader(o.pdfBytes) &&
          e.pdfGets == [PdfGet("https://arxiv.org/pdf/" + o.selectedId, q.contextId)] &&
          e.writes == {o.target})
  }
}
