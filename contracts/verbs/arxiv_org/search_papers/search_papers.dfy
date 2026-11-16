// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/arxiv_org/search_papers/search_papers.py

module Contract_search_papers_17309b35 {

  // Rendered rows and dates are abstract observations of arXiv, not browser code.
  datatype Maybe<T> = Missing | Given(value: T)
  datatype Field = All | Title | Author | Abstract | Comments | JournalRef
  datatype Sort = Relevance | Newest | Oldest
  datatype Request = Request(query: string, field: Field, category: Maybe<string>, dateFrom: Maybe<string>, dateTo: Maybe<string>, sort: Sort, maxResults: nat, includeAbstract: bool)
  datatype SearchKey = SearchKey(query: string, field: Field, dateFrom: Maybe<string>, dateTo: Maybe<string>, sort: Sort, includeAbstract: bool)
  datatype RenderedHit = RenderedHit(arxivId: string, title: string, authors: seq<string>, abstractText: Maybe<string>, primaryCategory: Maybe<string>, categories: seq<string>, submitted: Maybe<string>, comments: Maybe<string>, journalRef: Maybe<string>, doi: Maybe<string>, pdfLink: Maybe<string>, submittedDate: string, announcedDate: string)
  datatype Hit = Hit(arxivId: string, title: string, authors: seq<string>, abstractText: Maybe<string>, primaryCategory: Maybe<string>, categories: seq<string>, submitted: Maybe<string>, comments: Maybe<string>, journalRef: Maybe<string>, doi: Maybe<string>, absUrl: string, pdfUrl: string)
  datatype Payload = Payload(query: string, field: Field, totalHits: nat, scanned: nat, results: seq<Hit>, truncated: bool, searchUrl: string)
  datatype Failure = FormRejected | RateLimited | RenderFailed | TimedOut
  datatype Result = SearchSuccess(payload: Payload) | SearchError(problem: Failure)
  datatype ViewStatus = ResultsHeading | NoResultsHeading | FetchFailure(problem: Failure)
  datatype Observation = Observation(key: SearchKey, status: ViewStatus, total: nat, inspected: seq<RenderedHit>, firstUrl: string)
  datatype Navigation = Navigation(requestedUrl: string, actualUrl: string)
  datatype State = State(activeUrl: string, loggedIn: bool, localData: map<string,string>, archive: seq<RenderedHit>)
  datatype Effect = Effect(navigations: seq<Navigation>, loginAttempts: nat, writes: seq<string>, observed: Observation)
  ghost predicate Digit(c: char) { '0' <= c && c <= '9' }
  ghost predicate DateShape(s: string) { |s| == 10 && s[4] == '-' && s[7] == '-' && forall i: int | 0 <= i < 10 && i != 4 && i != 7 :: Digit(s[i]) }
  ghost predicate Letter(c: char) { ('a' <= c && c <= 'z') || ('A' <= c && c <= 'Z') }
  ghost predicate CategoryPart(s: string) { |s| > 0 && forall i: int | 0 <= i < |s| :: Letter(s[i]) || s[i] == '-' }
  ghost predicate CategoryShape(s: string) { CategoryPart(s) || (exists k: int | 0 < k < |s| - 1 :: s[k] == '.' && CategoryPart(s[..k]) && CategoryPart(s[k+1..])) }
  ghost predicate Requires(r: Request) { (exists i: int | 0 <= i < |r.query| :: r.query[i] > ' ') && 1 <= r.maxResults <= 200 && (r.category.Missing? || CategoryShape(r.category.value)) && (r.dateFrom.Missing? || DateShape(r.dateFrom.value)) && (r.dateTo.Missing? || DateShape(r.dateTo.value)) }
  ghost function Key(r: Request): SearchKey { SearchKey(r.query, r.field, r.dateFrom, r.dateTo, r.sort, r.includeAbstract) }
  ghost predicate CaseEqual(a: char, b: char) { a == b || ('A' <= a && a <= 'Z' && 'a' <= b && b <= 'z' && (a as int) + 32 == b as int) || ('a' <= a && a <= 'z' && 'A' <= b && b <= 'Z' && (b as int) + 32 == a as int) }
  ghost predicate SameCategory(a: string, b: string) { |a| == |b| && forall i: int | 0 <= i < |a| :: CaseEqual(a[i], b[i]) }
  ghost predicate CategoryMatches(h: RenderedHit, cat: Maybe<string>) { cat.Missing? || (exists i: int | 0 <= i < |h.categories| :: SameCategory(h.categories[i], cat.value)) }
  ghost function Filtered(rows: seq<RenderedHit>, cat: Maybe<string>): seq<RenderedHit> decreases |rows| { if |rows| == 0 then [] else (if CategoryMatches(rows[0], cat) then [rows[0]] else []) + Filtered(rows[1..], cat) }
  ghost predicate DateLE(a: string, b: string) { |a| == 10 && |b| == 10 && (a == b || (exists k: int | 0 <= k < 10 :: (forall j: int | 0 <= j < k :: a[j] == b[j]) && a[k] < b[k])) }
  ghost predicate WithinDate(r: Request, h: RenderedHit) { DateShape(h.submittedDate) && (r.dateFrom.Missing? || DateLE(r.dateFrom.value, h.submittedDate)) && (r.dateTo.Missing? || DateLE(h.submittedDate, r.dateTo.value)) }
  ghost predicate Ordered(r: Request, rows: seq<RenderedHit>) { (forall i: int | 0 <= i < |rows| :: DateShape(rows[i].announcedDate) && WithinDate(r, rows[i])) && (forall i: int | 0 <= i && i + 1 < |rows| :: r.sort == Relevance || (r.sort == Newest && DateLE(rows[i+1].announcedDate, rows[i].announcedDate)) || (r.sort == Oldest && DateLE(rows[i].announcedDate, rows[i+1].announcedDate))) }
  ghost function Project(h: RenderedHit, keepAbstract: bool): Hit { Hit(h.arxivId, h.title, h.authors, if keepAbstract then h.abstractText else Missing, h.primaryCategory, h.categories, h.submitted, h.comments, h.journalRef, h.doi, "https://arxiv.org/abs/" + h.arxivId, if h.pdfLink.Given? then h.pdfLink.value else "https://arxiv.org/pdf/" + h.arxivId) }
  ghost predicate Frame(before: State, after: State, e: Effect) { before.loggedIn == after.loggedIn && before.localData == after.localData && before.archive == after.archive && e.loginAttempts == 0 && e.writes == [] && |e.navigations| > 0 && e.navigations[0].requestedUrl == e.observed.firstUrl && after.activeUrl == e.navigations[|e.navigations|-1].actualUrl }
  ghost predicate ReadyContract(r: Request, o: Observation, p: Payload) { var kept := Filtered(o.inspected, r.category); var chosen := if |kept| <= r.maxResults then kept else kept[..r.maxResults]; |o.inspected| > 0 && |o.inspected| <= 200 && |o.inspected| <= o.total && Ordered(r, o.inspected) && p.query == r.query && p.field == r.field && p.totalHits == o.total && p.scanned == |o.inspected| && p.results == seq(|chosen|, i requires 0 <= i < |chosen| => Project(chosen[i], r.includeAbstract)) && p.searchUrl == o.firstUrl && p.truncated == (|kept| > r.maxResults || (|kept| >= r.maxResults && o.total > |o.inspected|) || (|o.inspected| == 200 && o.total > |o.inspected|)) }
  ghost predicate EmptyContract(r: Request, o: Observation, p: Payload) { o.inspected == [] && o.total == 0 && p.query == r.query && p.field == r.field && p.totalHits == 0 && p.scanned == 0 && p.results == [] && !p.truncated && p.searchUrl == o.firstUrl }
  ghost predicate Contract(r: Request, before: State, after: State, result: Result, effect: Effect) { Requires(r) && effect.observed.key == Key(r) && Frame(before, after, effect) && (if effect.observed.status.ResultsHeading? then result.SearchSuccess? && ReadyContract(r, effect.observed, result.payload) else if effect.observed.status.NoResultsHeading? then result.SearchSuccess? && EmptyContract(r, effect.observed, result.payload) else result.SearchError? && result.problem == effect.observed.status.problem) }
}
