// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/Microsoft_Employees/Payroll/hrweb_w2/download_w2_pdf.py

module Contract_download_w2_pdf_1ff0282d {

  // Snapshot models the signed-in account, available W-2 rows, and local files.
  // BrowserAction records promised interactions, not Playwright mechanics.
  datatype NameChoice = NoName | CustomName(customName: string)
  datatype Request = DownloadRequest(requestedYear: string, destinationFolder: string, filename: NameChoice)
  datatype Result = DownloadSuccess(returnedYear: string, returnedFolder: string, savedPath: string, fileName: string, downloaded: bool) | YearNotFound(errorCode: string)
  datatype FileKey = FileKey(keyFolder: string, keyName: string)
  datatype PdfDocument = PdfData(pdfBytes: seq<int>, pdfYear: string, pdfAccount: string)
  datatype W2Statement = W2Row(statementYear: string, statementAccount: string, statementPdf: PdfDocument)
  datatype Snapshot = Snapshot(folders: set<string>, files: map<FileKey, PdfDocument>, accountId: string, rowByAccount: map<string, seq<W2Statement>>, pathSeparator: string)
  datatype LocalEffect = CreatedFolder(createdFolder: string) | WrotePdf(writtenKey: FileKey, writtenDocument: PdfDocument)
  datatype BrowserAction = HrwebOpened | OnlineW2Clicked | MyAdpTabOpened(tabAccount: string) | DashboardReady | TaxStatementsOpened | StatementViewed(viewedYear: string) | W2DialogOpened(dialogYear: string) | PdfDownloadClicked(downloadYear: string)

  ghost function Rows(s: Snapshot): seq<W2Statement> {
    if s.accountId in s.rowByAccount then s.rowByAccount[s.accountId] else []
  }
  ghost predicate FourDigitYear(y: string) {
    |y| == 4 && forall i | 0 <= i < |y| :: '0' <= y[i] && y[i] <= '9'
  }
  ghost predicate AbsoluteFolder(p: string, sep: string) {
    |sep| == 1 && |p| > 0 &&
    (p[0..1] == sep || (|p| >= 3 && p[1] == ':' && p[2..3] == sep))
  }
  ghost function EffectiveName(req: Request): string {
    if req.filename.CustomName? then req.filename.customName else "W2_" + req.requestedYear + ".pdf"
  }
  ghost predicate SafeFileName(n: string, sep: string) {
    n != "" && n != "." && n != ".." &&
    (forall i | 0 <= i < |n| :: n[i] != '/' && n[i] != ':' && n[i..i+1] != sep)
  }
  ghost function JoinedPath(folder: string, name: string, sep: string): string {
    if |folder| > 0 && folder[|folder|-1..] == sep then folder + name else folder + sep + name
  }
  ghost function FolderEffects(req: Request, before: Snapshot): seq<LocalEffect> {
    if req.destinationFolder in before.folders then [] else [CreatedFolder(req.destinationFolder)]
  }
  ghost predicate HasYear(req: Request, s: Snapshot) {
    exists i | 0 <= i < |Rows(s)| :: Rows(s)[i].statementYear == req.requestedYear
  }
  ghost predicate SelectedDocument(req: Request, s: Snapshot, doc: PdfDocument) {
    exists i | 0 <= i < |Rows(s)| ::
      Rows(s)[i].statementYear == req.requestedYear && Rows(s)[i].statementPdf == doc
  }
  ghost predicate Requires(req: Request, before: Snapshot) {
    before.accountId != "" && FourDigitYear(req.requestedYear) &&
    AbsoluteFolder(req.destinationFolder, before.pathSeparator) &&
    SafeFileName(EffectiveName(req), before.pathSeparator) &&
    (forall i | 0 <= i < |Rows(before)| ::
       Rows(before)[i].statementAccount == before.accountId &&
       Rows(before)[i].statementPdf.pdfAccount == before.accountId &&
       Rows(before)[i].statementPdf.pdfYear == Rows(before)[i].statementYear)
  }
  ghost predicate SuccessCase(req: Request, before: Snapshot, after: Snapshot, out: Result, effects: seq<LocalEffect>, steps: seq<BrowserAction>) {
    out.DownloadSuccess? && out.returnedYear == req.requestedYear &&
    out.returnedFolder == req.destinationFolder && out.fileName == EffectiveName(req) &&
    out.savedPath == JoinedPath(req.destinationFolder, EffectiveName(req), before.pathSeparator) &&
    out.downloaded &&
    steps == [HrwebOpened, OnlineW2Clicked, MyAdpTabOpened(before.accountId), DashboardReady, TaxStatementsOpened, StatementViewed(req.requestedYear), W2DialogOpened(req.requestedYear), PdfDownloadClicked(req.requestedYear)] &&
    (exists doc: PdfDocument :: SelectedDocument(req, before, doc) &&
                                after.files == before.files[FileKey(req.destinationFolder, EffectiveName(req)) := doc] &&
                                effects == FolderEffects(req, before) + [WrotePdf(FileKey(req.destinationFolder, EffectiveName(req)), doc)])
  }
  ghost predicate FailureCase(req: Request, before: Snapshot, after: Snapshot, out: Result, effects: seq<LocalEffect>, steps: seq<BrowserAction>) {
    out.YearNotFound? && out.errorCode == "year_not_found" &&
    after.files == before.files && effects == FolderEffects(req, before) &&
    steps == [HrwebOpened, OnlineW2Clicked, MyAdpTabOpened(before.accountId), DashboardReady, TaxStatementsOpened]
  }
  // Contract covers normal completion and the specified year-not-found error under Requires.
  ghost predicate Contract(req: Request, before: Snapshot, after: Snapshot, out: Result, effects: seq<LocalEffect>, steps: seq<BrowserAction>) {
    Requires(req, before) && after.accountId == before.accountId &&
    after.rowByAccount == before.rowByAccount && after.pathSeparator == before.pathSeparator &&
    after.folders == before.folders + {req.destinationFolder} &&
    (if HasYear(req, before) then SuccessCase(req, before, after, out, effects, steps)
     else FailureCase(req, before, after, out, effects, steps))
  }
}
