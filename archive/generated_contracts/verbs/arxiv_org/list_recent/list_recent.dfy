// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/arxiv_org/list_recent/list_recent.py

module Contract_list_recent_eb0388a3 {

  // Catalog pages model public arXiv facts. Browser timing and DOM selectors are outside this model.
  datatype Listing = New | Recent
  datatype EntryKind = Fresh | CrossListed | Replaced
  datatype MaybeText = Missing | Text(content: string)
  datatype Request = MkRequest(category: string, listing: Listing, maxResults: int, skip: int)
  datatype Entry = MkEntry(arxivId: string, title: string, authors: seq<string>, primaryCategory: MaybeText, categories: seq<string>, subjects: MaybeText, comments: MaybeText, journalRef: MaybeText, abstractText: MaybeText, kind: EntryKind, announced: MaybeText, absUrl: string, pdfUrl: string)
  datatype CatalogRow = MkRow(entry: Entry, replacement: bool, crossListedFrom: MaybeText)
  datatype Day = MkDay(ordinal: int, rendered: string)
  datatype ListingPage = MkPage(heading: string, total: int, sections: seq<string>, days: seq<Day>, dayRanks: seq<int>, rows: seq<CatalogRow>)
  datatype CategoryPages = MkPages(today: ListingPage, recent: ListingPage)
  datatype State = MkState(catalog: map<string, CategoryPages>)
  datatype Effects = MkEffects(visited: seq<string>, logins: seq<string>, remoteWrites: seq<string>)
  datatype Result = MkResult(category: string, categoryName: string, listing: Listing, totalEntries: int, sections: seq<string>, entries: seq<Entry>, truncated: bool, listingUrl: string)
  datatype Outcome = Success(successResult: Result) | InvalidRequest(invalidMessage: string) | FetchFailed(fetchMessage: string) | ParseFailed(parseMessage: string)

  ghost predicate Alpha(c: char) { ('A' <= c && c <= 'Z') || ('a' <= c && c <= 'z') }
  ghost predicate Segment(s: string) { |s| > 0 && Alpha(s[0]) && (forall i | 0 <= i < |s| :: Alpha(s[i]) || s[i] == '-') }
  ghost predicate ValidCategory(s: string) { Segment(s) || (exists i | 1 <= i < |s| - 1 :: s[i] == '.' && Segment(s[..i]) && Segment(s[i+1..])) }
  ghost predicate InputValid(req: Request) { ValidCategory(req.category) && 1 <= req.maxResults <= 100 && req.skip >= 0 }
  ghost predicate Requires(req: Request, before: State) { forall c | c in before.catalog :: ValidCategory(c) }
  ghost function ListingName(listing: Listing): string { if listing == New then "new" else "recent" }
  ghost function BaseUrl(req: Request): string { "https://arxiv.org/list/" + req.category + "/" + ListingName(req.listing) }
  ghost predicate ListingEndpoint(req: Request, url: string) { if req.listing == New then url == BaseUrl(req) else |url| > |BaseUrl(req)| && url[..|BaseUrl(req)|] == BaseUrl(req) && url[|BaseUrl(req)|] == '?' }

  ghost predicate ValidEntry(e: Entry) {
    e.arxivId != "" && e.title != "" && |e.authors| > 0 &&
    (forall j | 0 <= j < |e.authors| :: e.authors[j] != "") &&
    e.primaryCategory == (if |e.categories| == 0 then Missing else Text(e.categories[0])) &&
    e.announced.Text? &&
    e.absUrl == "https://arxiv.org/abs/" + e.arxivId &&
    e.pdfUrl == "https://arxiv.org/pdf/" + e.arxivId
  }
  ghost predicate RowKind(row: CatalogRow) {
    row.entry.kind == (if row.replacement then Replaced else if row.crossListedFrom.Text? then CrossListed else Fresh)
  }
  ghost predicate PageWellFormed(p: ListingPage, listing: Listing) {
    p.heading != "" && p.total == |p.rows| && |p.dayRanks| == |p.rows| &&
    |p.days| <= (if listing == New then 1 else 5) &&
    (forall i | 0 <= i < |p.days| - 1 :: p.days[i].ordinal > p.days[i+1].ordinal) &&
    (forall i | 0 <= i < |p.rows| && i < |p.dayRanks| ::
       0 <= p.dayRanks[i] < |p.days| && ValidEntry(p.rows[i].entry) && RowKind(p.rows[i]) &&
       p.rows[i].entry.announced == Text(p.days[p.dayRanks[i]].rendered) &&
       (if listing == New then p.rows[i].entry.abstractText.Text? else p.rows[i].entry.abstractText == Missing)) &&
    (forall i | 0 <= i < |p.dayRanks| - 1 :: p.dayRanks[i] <= p.dayRanks[i+1])
  }

  ghost predicate SuccessRel(req: Request, before: State, r: Result, eff: Effects)
    requires req.category in before.catalog
  {
    var p := if req.listing == New then before.catalog[req.category].today else before.catalog[req.category].recent;
    PageWellFormed(p, req.listing) && r.category == req.category && r.listing == req.listing &&
    r.categoryName == p.heading && r.totalEntries == p.total && r.sections == p.sections &&
    |eff.visited| == 1 && r.listingUrl == eff.visited[0] &&
    |r.entries| == (if req.skip >= p.total then 0 else if req.maxResults < p.total - req.skip then req.maxResults else p.total - req.skip) &&
    (forall i | 0 <= i < |r.entries| && 0 <= req.skip + i < |p.rows| :: r.entries[i] == p.rows[req.skip + i].entry) &&
    r.truncated == (req.skip + |r.entries| < p.total)
  }

  ghost predicate Contract(req: Request, before: State, after: State, out: Outcome, eff: Effects) {
    Requires(req, before) && after.catalog == before.catalog && eff.logins == [] && eff.remoteWrites == [] &&
    (!InputValid(req) ==> out.InvalidRequest? && eff.visited == []) &&
    (InputValid(req) ==> |eff.visited| == 1 && ListingEndpoint(req, eff.visited[0]) &&
                         (out.FetchFailed? || out.ParseFailed? ||
                          (out.Success? && req.category in before.catalog && SuccessRel(req, before, out.successResult, eff))))
  }
}
