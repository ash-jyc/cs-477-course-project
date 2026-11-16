// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/dblp_org/get_bibtex/get_bibtex.py

module Contract_get_bibtex_161676b8 {

  // SearchQuery is the typed query; rendering and URL encoding are outside this model.
  // SearchView and BibPage are observations, not browser implementations.
  datatype Maybe<T> = Absent | Present(item: T)
  datatype Preference = Published | Preprint | Any
  datatype MatchStatus = Exact | NoExactMatch | NoResults
  datatype Failure = BadRequest | SearchUnavailable | RowsMissing | TitlesMissing | RecordUnavailable | RecordNotFound | BibSectionMissing | InvalidBibtex
  datatype Request = Request(title: string, year: Maybe<int>, prefer: Preference, maxCandidates: int)
  datatype SearchQuery = SearchQuery(title: string, year: Maybe<int>)
  datatype Row = Row(key: string, title: Maybe<string>, authors: seq<string>, year: Maybe<string>, venue: Maybe<string>, preprint: bool)
  datatype Entry = Entry(key: string, title: string, authors: seq<string>, year: Maybe<string>, venue: Maybe<string>, preprint: bool, url: string)
  datatype SearchView = SearchView(reportedHits: int, noMatches: bool, rows: seq<Row>)
  datatype BibPage = BibRecord(text: string) | Bib404 | BibMissing
  datatype State = State(searches: map<SearchQuery, SearchView>, records: map<string, BibPage>)
  datatype Effect = ReadSearch(query: SearchQuery) | ReadRecord(key: string)
  datatype Result = Result(query: SearchQuery, status: MatchStatus, totalHits: int, matched: Maybe<Entry>, bibtex: Maybe<string>, others: seq<Entry>, candidates: seq<Entry>)
  datatype Outcome = Returned(result: Result) | Failed(reason: Failure)

  ghost function LowerAscii(c: char): char {
    if 'A' <= c && c <= 'Z' then ((c as int) + 32) as char else c
  }
  ghost predicate WordChar(c: char) { ('a' <= c && c <= 'z') || ('0' <= c && c <= '9') }
  ghost function Canon(s: string, i: nat, acc: string, gap: bool): string
    requires i <= |s|
    decreases |s| - i
  {
    if i == |s| then acc else
    var c := LowerAscii(s[i]);
    if WordChar(c) then Canon(s, i + 1, acc + (if gap && |acc| > 0 then " " else "") + [c], false)
    else Canon(s, i + 1, acc, true)
  }
  ghost function Norm(s: string): string { Canon(s, 0, "", false) }
  ghost function QueryOf(r: Request): SearchQuery { SearchQuery(r.title, r.year) }
  ghost predicate Requires(r: Request) { Norm(r.title) != "" && r.maxCandidates > 0 }
  ghost predicate HasTitle(row: Row) { row.title.Present? && row.title.item != "" }
  ghost predicate ExactTitle(r: Request, row: Row) { HasTitle(row) && Norm(row.title.item) == Norm(r.title) }
  ghost function EntryOf(row: Row): Entry
    requires HasTitle(row)
  { Entry(row.key, row.title.item, row.authors, row.year, row.venue, row.preprint, "https://dblp.org/rec/" + row.key + ".html") }
  ghost function Hits(view: SearchView): int { if view.reportedHits > 0 then view.reportedHits else |view.rows| }
  ghost predicate Better(r: Request, a: Row, b: Row) {
    (r.prefer.Published? && !a.preprint && b.preprint) ||
    (r.prefer.Preprint? && a.preprint && !b.preprint)
  }
  ghost predicate Chosen(r: Request, view: SearchView, i: int) {
    0 <= i < |view.rows| && ExactTitle(r, view.rows[i]) &&
    (forall j | 0 <= j < |view.rows| && ExactTitle(r, view.rows[j]) ::
       !Better(r, view.rows[j], view.rows[i]) &&
       (Better(r, view.rows[i], view.rows[j]) || i <= j))
  }
  ghost predicate ValidBib(s: string) { |s| >= 2 && s[0] == '@' && s[|s| - 1] == '}' }
  ghost predicate CandidatesFrom(r: Request, view: SearchView, cs: seq<Entry>) {
    |cs| <= r.maxCandidates &&
    (forall k | 0 <= k < |cs| ::
       exists j | 0 <= j < |view.rows| :: HasTitle(view.rows[j]) && cs[k] == EntryOf(view.rows[j]))
  }
  ghost predicate OtherMatches(r: Request, view: SearchView, chosenIndex: int, others: seq<Entry>) {
    (forall j | 0 <= j < |view.rows| ::
       (ExactTitle(r, view.rows[j]) && j != chosenIndex) <==>
       (HasTitle(view.rows[j]) && EntryOf(view.rows[j]) in others)) &&
    (forall k | 0 <= k < |others| ::
       exists j | 0 <= j < |view.rows| ::
         j != chosenIndex && ExactTitle(r, view.rows[j]) && others[k] == EntryOf(view.rows[j]))
  }
  ghost predicate RecordOutcome(r: Request, q: SearchQuery, view: SearchView, i: int, before: State, out: Outcome, fx: seq<Effect>)
    requires Chosen(r, view, i)
  {
    var row := view.rows[i];
    fx == [ReadSearch(q), ReadRecord(row.key)] &&
    (if row.key !in before.records then out == Failed(RecordUnavailable)
     else if before.records[row.key].Bib404? then out == Failed(RecordNotFound)
     else if before.records[row.key].BibMissing? then out == Failed(BibSectionMissing)
     else if !ValidBib(before.records[row.key].text) then out == Failed(InvalidBibtex)
     else out.Returned? &&
          out.result.query == q && out.result.status.Exact? &&
          out.result.totalHits == Hits(view) &&
          out.result.matched == Present(EntryOf(row)) &&
          out.result.bibtex == Present(before.records[row.key].text) &&
          OtherMatches(r, view, i, out.result.others) && out.result.candidates == [])
  }
  ghost predicate SearchOutcome(r: Request, q: SearchQuery, view: SearchView, before: State, out: Outcome, fx: seq<Effect>) {
    if view.noMatches then
      fx == [ReadSearch(q)] && out == Returned(Result(q, NoResults, 0, Absent, Absent, [], []))
    else if |view.rows| == 0 then
      fx == [ReadSearch(q)] && out == Failed(RowsMissing)
    else if (forall i | 0 <= i < |view.rows| :: !view.rows[i].title.Present?) then
      fx == [ReadSearch(q)] && out == Failed(TitlesMissing)
    else if !(exists i | 0 <= i < |view.rows| :: ExactTitle(r, view.rows[i])) then
      fx == [ReadSearch(q)] && out.Returned? &&
      out.result.query == q && out.result.status.NoExactMatch? &&
      out.result.totalHits == Hits(view) &&
      out.result.matched.Absent? && out.result.bibtex.Absent? &&
      out.result.others == [] && CandidatesFrom(r, view, out.result.candidates)
    else exists i | 0 <= i < |view.rows| ::
           Chosen(r, view, i) && RecordOutcome(r, q, view, i, before, out, fx)
  }
  ghost predicate Contract(r: Request, before: State, after: State, out: Outcome, fx: seq<Effect>) {
    before == after &&
    (if !Requires(r) then out == Failed(BadRequest) && fx == []
     else if QueryOf(r) !in before.searches then
       out == Failed(SearchUnavailable) && fx == [ReadSearch(QueryOf(r))]
     else SearchOutcome(r, QueryOf(r), before.searches[QueryOf(r)], before, out, fx))
  }
}
