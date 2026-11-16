// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_excel__read_range/excel_read_range.py

module Contract_excel_read_range_f782a757 {

  // Workbook cells carry underlying text and the displayed text observed through Excel's UI.
  // Browser timing and readout freshness are abstracted as possible operation failures.
  datatype Request = Request(workbookUrl:string, sheetName:string, rangeText:string, maxCells:int)
  datatype Cell = Cell(underlying:string, display:string)
  datatype Sheet = Sheet(cells:map<(int,int),Cell>)
  datatype Book = Book(sheets:map<string,Sheet>, visible:set<string>, initialSheet:string)
  datatype State = State(browserAttached:bool, books:map<string,Book>, pageUrl:string, activeSheet:string, activeRow:int, activeCol:int)
  datatype Rect = Rect(cLo:int, rLo:int, cHi:int, rHi:int)
  datatype Failure = BadUrl | BadSheet | BadCap | BadRange | ViewerTimeout | SheetMissing | SheetTimeout | SelectionTimeout | MoveTimeout
  datatype Result = Ok(resultUrl:string, resultSheet:string, resultRange:string, rows:seq<seq<string>>, truncated:bool) | Err(failure:Failure)
  datatype UIEvent = Navigate(targetUrl:string) | TabClick(tabName:string) | NameBoxEntry(entry:string) | GridRight | CellWrite | FormulaWrite | SheetChange | MenuOpen | Login | BrowserClose
  type Effects = seq<UIEvent>
  ghost predicate White(c:char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate Trimmed(s:string, t:string) { exists lo:int, hi:int :: 0 <= lo <= hi <= |s| && t == s[lo..hi] && (forall i | 0 <= i < lo :: White(s[i])) && (forall i | hi <= i < |s| :: White(s[i])) }
  ghost predicate NonBlank(s:string) { exists t:string :: Trimmed(s,t) && |t| > 0 }
  ghost predicate Letter(c:char) { ('A' <= c <= 'Z') || ('a' <= c <= 'z') }
  ghost function LetterCode(c:char):int { if 'A' <= c <= 'Z' then (c as int) - ('A' as int) + 1 else (c as int) - ('a' as int) + 1 }
  ghost function ColIndex(s:string):int { if |s| == 1 then LetterCode(s[0]) else if |s| == 2 then 26*LetterCode(s[0])+LetterCode(s[1]) else if |s| == 3 then 676*LetterCode(s[0])+26*LetterCode(s[1])+LetterCode(s[2]) else 0 }
  ghost predicate Digits(d:string, n:int) { 1 <= |d| <= 7 && d[0] != '0' && (exists p:seq<nat> :: |p| == |d|+1 && p[0] == 0 && (forall i | 0 <= i < |d| :: '0' <= d[i] <= '9' && p[i+1] == 10*p[i] + (d[i] as int) - ('0' as int)) && n == p[|d|]) }
  ghost predicate Address(s:string, c:int, r:int) { exists k:int :: 1 <= k <= 3 && k < |s| && (forall i | 0 <= i < k :: Letter(s[i])) && Digits(s[k..],r) && c == ColIndex(s[..k]) && 1 <= c <= 16384 && 1 <= r <= 1048576 }
  ghost predicate CanonicalAddress(s:string, c:int, r:int) { Address(s,c,r) && (forall i | 0 <= i < |s| :: !('a' <= s[i] <= 'z')) }
  ghost predicate ParsedRange(s:string, q:Rect) { (exists t:string, c:int, r:int :: Trimmed(s,t) && Address(t,c,r) && q == Rect(c,r,c,r)) || (exists k:int, a:string, b:string, c1:int, r1:int, c2:int, r2:int :: 0 <= k < |s| && s[k] == ':' && Trimmed(s[..k],a) && Trimmed(s[k+1..],b) && Address(a,c1,r1) && Address(b,c2,r2) && q == Rect(if c1 <= c2 then c1 else c2, if r1 <= r2 then r1 else r2, if c1 <= c2 then c2 else c1, if r1 <= r2 then r2 else r1)) }
  ghost predicate CanonicalRange(s:string, q:Rect) { exists k:int :: 0 <= k < |s| && s[k] == ':' && CanonicalAddress(s[..k],q.cLo,q.rLo) && CanonicalAddress(s[k+1..],q.cHi,q.rHi) }
  ghost function Width(q:Rect):int { q.cHi-q.cLo+1 }
  ghost function Total(q:Rect):int { Width(q)*(q.rHi-q.rLo+1) }
  ghost function ReadCount(q:Rect, cap:int):int { if Total(q) <= cap then Total(q) else cap }
  ghost function DisplayAt(b:Book, sh:string, row:int, col:int):string requires sh in b.sheets { if (row,col) in b.sheets[sh].cells then b.sheets[sh].cells[(row,col)].display else "" }
  ghost predicate RowsMatch(xs:seq<seq<string>>, q:Rect, n:int, b:Book, sh:string) { sh in b.sheets && Width(q) > 0 && n > 0 && |xs| == (n+Width(q)-1)/Width(q) && (forall i | 0 <= i < |xs| :: |xs[i]| == (if n-i*Width(q) < Width(q) then n-i*Width(q) else Width(q)) && (forall j | 0 <= j < |xs[i]| :: xs[i][j] == DisplayAt(b,sh,q.rLo+i,q.cLo+j))) }
  ghost predicate NoTabClick(e:Effects) { forall i | 0 <= i < |e| :: !e[i].TabClick? }
  ghost predicate SomeTabClick(e:Effects) { exists i:int :: 0 <= i < |e| && e[i].TabClick? }
  ghost predicate AllowedEffects(req:Request, before:State, after:State, e:Effects) { after.books == before.books && after.browserAttached == before.browserAttached && (|e| == 0 || e[0].Navigate?) && (forall i | 0 <= i < |e| :: (e[i].Navigate? && i == 0 && e[i].targetUrl == req.workbookUrl) || (e[i].TabClick? && e[i].tabName == req.sheetName) || e[i].NameBoxEntry? || e[i].GridRight?) && (forall i,j | 0 <= i < j < |e| :: !(e[i].TabClick? && e[j].TabClick?)) && after.pageUrl == (if |e| == 0 then before.pageUrl else req.workbookUrl) }
  ghost predicate Requires(req:Request, before:State) { before.browserAttached }
  ghost predicate EarlyError(out:Result, reason:Failure, before:State, after:State, e:Effects) { out.Err? && out.failure == reason && after == before && e == [] }
  ghost predicate Success(req:Request, before:State, after:State, out:Result, e:Effects, q:Rect) { out.Ok? && req.workbookUrl in before.books && req.sheetName in before.books[req.workbookUrl].visible && req.sheetName in before.books[req.workbookUrl].sheets && out.resultUrl == req.workbookUrl && out.resultSheet == req.sheetName && CanonicalRange(out.resultRange,q) && out.truncated == (Total(q) > req.maxCells) && RowsMatch(out.rows,q,ReadCount(q,req.maxCells),before.books[req.workbookUrl],req.sheetName) && |e| > 0 && e[0].Navigate? && (exists i:int :: 0 <= i < |e| && e[i].NameBoxEntry? && e[i].entry == out.resultRange) && (if before.books[req.workbookUrl].initialSheet == req.sheetName then NoTabClick(e) else SomeTabClick(e)) && after.activeSheet == req.sheetName && after.activeRow == q.rLo+(ReadCount(q,req.maxCells)-1)/Width(q) && after.activeCol == q.cLo+(ReadCount(q,req.maxCells)-1)%Width(q) }
  ghost predicate Operational(req:Request, before:State, after:State, out:Result, e:Effects, q:Rect) { Success(req,before,after,out,e,q) || (out.Err? && ((out.failure == ViewerTimeout) || (out.failure == SheetMissing && req.workbookUrl in before.books && req.sheetName !in before.books[req.workbookUrl].visible && |e| > 0 && NoTabClick(e)) || (out.failure == SheetTimeout && req.workbookUrl in before.books && req.sheetName in before.books[req.workbookUrl].visible) || (out.failure == SelectionTimeout && req.workbookUrl in before.books && req.sheetName in before.books[req.workbookUrl].visible) || (out.failure == MoveTimeout && req.workbookUrl in before.books && req.sheetName in before.books[req.workbookUrl].visible))) }
  ghost predicate Contract(req:Request, before:State, after:State, out:Result, e:Effects) { Requires(req,before) && AllowedEffects(req,before,after,e) && (if !NonBlank(req.workbookUrl) then EarlyError(out,BadUrl,before,after,e) else if req.sheetName == "" then EarlyError(out,BadSheet,before,after,e) else if req.maxCells < 1 then EarlyError(out,BadCap,before,after,e) else if !(exists q:Rect :: ParsedRange(req.rangeText,q)) then EarlyError(out,BadRange,before,after,e) else (exists q:Rect :: ParsedRange(req.rangeText,q) && Operational(req,before,after,out,e,q))) }
}
