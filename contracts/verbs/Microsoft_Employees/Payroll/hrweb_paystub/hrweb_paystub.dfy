// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/Microsoft_Employees/Payroll/hrweb_paystub/hrweb_paystub.py

module Contract_hrweb_paystub_35cd4c90 {

  // Browser actions and Markdown documents are semantic observations, not Playwright or byte-level implementations.
  datatype YearArg = NumericYear(number: int) | TextYear(text: string)
  datatype MonthArg = NumericMonth(number: int) | TextMonth(text: string)
  datatype OptionalName = NoName | SuppliedName(value: string)
  datatype Request = ExportRequest(year: YearArg, month: MonthArg, half: string, destination: string, filename: OptionalName)
  datatype Row = DetailRow(rowLabel: string, value: string)
  datatype Category = DetailCategory(name: string, amount: string, rows: seq<Row>)
  datatype Section = MarkdownSection(heading: string, amount: string, entries: seq<Row>)
  datatype Document = MarkdownDocument(title: string, payDate: string, sections: seq<Section>)
  datatype Statement = PayStatement(sid: string, owner: string, payYear: int, payMonth: int, payDay: int, detail: seq<Category>)
  datatype State = Snapshot(account: string, statements: seq<Statement>, files: map<string, Document>, directories: set<string>, separator: char)
  datatype Write = LocalWrite(path: string, document: Document)
  datatype NavAction = VisitHRweb | OpenAdpPopup | EnterPayStatements | SelectYear(selected: int) | ShowMore | OpenStatement(sid: string) | ExpandAll(sid: string) | ReadDetail(sid: string)
  datatype Effect = Trace(navigation: seq<NavAction>, loaded: seq<Statement>, writes: seq<Write>)
  datatype ExportInfo = ExportInfoValue(year: int, month: int, half: string, selectedPayDate: string, destination: string, savedPath: string, fileName: string, exported: bool, categories: seq<Category>)
  datatype Result = Success(info: ExportInfo) | HalfNotFound | Failure(reason: string)
  ghost function Digit(c: char): int { (c as int) - ('0' as int) }
  ghost predicate Digits(s: string) { forall i | 0 <= i < |s| :: '0' <= s[i] <= '9' }
  ghost predicate FourDigitYear(s: string, y: int) { |s| == 4 && Digits(s) && y == 1000 * Digit(s[0]) + 100 * Digit(s[1]) + 10 * Digit(s[2]) + Digit(s[3]) }
  ghost predicate YearMatches(a: YearArg, y: int) { 1000 <= y <= 9999 && ((a.NumericYear? && a.number == y) || (a.TextYear? && FourDigitYear(a.text, y))) }
  ghost function MonthSpellings(m: int): set<string> {
    match m
    case 1 => {"January", "Jan"}
    case 2 => {"February", "Feb"}
    case 3 => {"March", "Mar"}
    case 4 => {"April", "Apr"}
    case 5 => {"May"}
    case 6 => {"June", "Jun"}
    case 7 => {"July", "Jul"}
    case 8 => {"August", "Aug"}
    case 9 => {"September", "Sep"}
    case 10 => {"October", "Oct"}
    case 11 => {"November", "Nov"}
    case 12 => {"December", "Dec"}
    case _ => {}
  }
  ghost predicate MonthMatches(a: MonthArg, m: int) { 1 <= m <= 12 && ((a.NumericMonth? && a.number == m) || (a.TextMonth? && a.text in MonthSpellings(m))) }
  ghost function MonthNumberText(m: int): string {
    match m
    case 1 => "1" case 2 => "2" case 3 => "3" case 4 => "4"
    case 5 => "5" case 6 => "6" case 7 => "7" case 8 => "8"
    case 9 => "9" case 10 => "10" case 11 => "11" case 12 => "12"
    case _ => ""
  }
  ghost predicate AbsolutePath(p: string) { |p| > 0 && (p[0] == '/' || (p[0] as int) == 92 || (|p| >= 3 && (('A' <= p[0] <= 'Z') || ('a' <= p[0] <= 'z')) && p[1] == ':' && (p[2] == '/' || (p[2] as int) == 92))) }
  ghost predicate BaseName(n: string) { n != "" && n != "." && n != ".." && forall i | 0 <= i < |n| :: n[i] != '/' && (n[i] as int) != 92 && n[i] != ':' }
  ghost predicate EffectiveName(r: Request, y: int, m: int, n: string) { (r.filename.NoName? && (exists ys: string :: FourDigitYear(ys, y) && n == "paystub_" + ys + "_" + MonthNumberText(m) + "_" + r.half + ".md")) || (r.filename.SuppliedName? && n == r.filename.value) }
  ghost function Joined(folder: string, n: string, sep: char): string { if |folder| > 0 && (folder[|folder|-1] == '/' || (folder[|folder|-1] as int) == 92) then folder + n else folder + [sep] + n }
  ghost predicate Requires(r: Request, before: State) {
    (exists y: int :: YearMatches(r.year, y)) && (exists m: int :: MonthMatches(r.month, m)) &&
    (r.half == "first" || r.half == "second") && AbsolutePath(r.destination) &&
    (r.filename.NoName? || (r.filename.SuppliedName? && BaseName(r.filename.value))) &&
    (before.separator == '/' || (before.separator as int) == 92) &&
    (forall i | 0 <= i < |before.statements| :: 1000 <= before.statements[i].payYear <= 9999 && 1 <= before.statements[i].payMonth <= 12 && 1 <= before.statements[i].payDay <= 31) &&
    (forall i, j | 0 <= i < |before.statements| && 0 <= j < |before.statements| && i != j :: before.statements[i].sid != before.statements[j].sid)
  }
  ghost predicate Matches(s: Statement, acct: string, y: int, m: int) { s.owner == acct && s.payYear == y && s.payMonth == m }
  ghost predicate AtLeastTwo(xs: seq<Statement>, acct: string, y: int, m: int) { exists i, j :: 0 <= i < |xs| && 0 <= j < |xs| && i != j && Matches(xs[i], acct, y, m) && Matches(xs[j], acct, y, m) }
  ghost predicate AllTargetLoaded(all: seq<Statement>, loaded: seq<Statement>, acct: string, y: int, m: int) { (forall i | 0 <= i < |loaded| :: loaded[i] in all && loaded[i].owner == acct) && (forall i | 0 <= i < |all| :: Matches(all[i], acct, y, m) ==> all[i] in loaded) }
  ghost predicate Chosen(xs: seq<Statement>, s: Statement, acct: string, y: int, m: int, half: string) { s in xs && Matches(s, acct, y, m) && (forall i | 0 <= i < |xs| :: Matches(xs[i], acct, y, m) ==> (if half == "first" then s.payDay <= xs[i].payDay else xs[i].payDay <= s.payDay)) }
  ghost predicate NavigationStart(t: seq<NavAction>, y: int) { |t| >= 4 && t[..4] == [VisitHRweb, OpenAdpPopup, EnterPayStatements, SelectYear(y)] }
  ghost predicate NavigationSuccess(t: seq<NavAction>, y: int, sid: string) { |t| >= 7 && NavigationStart(t, y) && (forall i | 4 <= i < |t|-3 :: t[i].ShowMore?) && t[|t|-3..] == [OpenStatement(sid), ExpandAll(sid), ReadDetail(sid)] }
  ghost predicate NavigationMissing(t: seq<NavAction>, y: int) { NavigationStart(t, y) && (forall i | 4 <= i < |t| :: t[i].ShowMore?) }
  ghost predicate TwoDigits(s: string, n: int) { |s| == 2 && Digits(s) && n == 10 * Digit(s[0]) + Digit(s[1]) }
  ghost predicate ISODate(text: string, s: Statement) { |text| == 10 && text[4] == '-' && text[7] == '-' && FourDigitYear(text[..4], s.payYear) && TwoDigits(text[5..7], s.payMonth) && TwoDigits(text[8..], s.payDay) }
  ghost predicate MarkdownFor(doc: Document, date: string, cats: seq<Category>) { doc.title == "Paystub" && doc.payDate == date && |doc.sections| == |cats| && (forall i | 0 <= i < |cats| :: doc.sections[i].heading == cats[i].name && doc.sections[i].amount == cats[i].amount && doc.sections[i].entries == cats[i].rows) }
  ghost predicate DirectoryAncestor(d: string, destination: string) { d == destination || (|d| > 0 && |d| < |destination| && destination[..|d|] == d && (d[|d|-1] == '/' || (d[|d|-1] as int) == 92 || destination[|d|] == '/' || (destination[|d|] as int) == 92)) }
  ghost predicate ScopedFrame(before: State, after: State, destination: string, target: string) { before.account == after.account && before.statements == after.statements && before.separator == after.separator && (forall p: string | p != target :: (p in before.files <==> p in after.files) && (p in before.files ==> before.files[p] == after.files[p])) && before.directories <= after.directories && (forall d: string | d in after.directories && d !in before.directories :: DirectoryAncestor(d, destination)) }
  ghost predicate WritesConsistent(before: State, after: State, eff: Effect, target: string) { |eff.writes| <= 1 && (|eff.writes| == 0 ==> after.files == before.files) && (|eff.writes| == 1 ==> eff.writes[0].path == target && target in after.files && after.files[target] == eff.writes[0].document) }
  ghost predicate Contract(r: Request, before: State, after: State, outcome: Result, eff: Effect) {
    Requires(r, before) && (exists y: int, m: int, n: string ::
                              YearMatches(r.year, y) && MonthMatches(r.month, m) && EffectiveName(r, y, m, n) && BaseName(n) &&
                              ScopedFrame(before, after, r.destination, Joined(r.destination, n, before.separator)) &&
                              WritesConsistent(before, after, eff, Joined(r.destination, n, before.separator)) &&
                              (if outcome.Success? then
                                 AtLeastTwo(before.statements, before.account, y, m) && AllTargetLoaded(before.statements, eff.loaded, before.account, y, m) &&
                                 (exists s: Statement :: Chosen(eff.loaded, s, before.account, y, m, r.half) && NavigationSuccess(eff.navigation, y, s.sid) && ISODate(outcome.info.selectedPayDate, s) && outcome.info.categories == s.detail) &&
                                 outcome.info.year == y && outcome.info.month == m && outcome.info.half == r.half && outcome.info.destination == r.destination && outcome.info.fileName == n && outcome.info.savedPath == Joined(r.destination, n, before.separator) && outcome.info.exported &&
                                 r.destination in after.directories && |eff.writes| == 1 && MarkdownFor(eff.writes[0].document, outcome.info.selectedPayDate, outcome.info.categories)
                               else if outcome.HalfNotFound? then
                                 !AtLeastTwo(before.statements, before.account, y, m) && AllTargetLoaded(before.statements, eff.loaded, before.account, y, m) && NavigationMissing(eff.navigation, y) && |eff.writes| == 0 && after.directories == before.directories
                               else outcome.Failure?))
  }
}
