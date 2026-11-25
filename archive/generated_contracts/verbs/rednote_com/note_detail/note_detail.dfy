// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/rednote_com/note_detail/note_detail.py

module Contract_note_detail_d37435fd {

  /* Rendered note content is abstract domain data, not a browser implementation. */
  datatype MaybeText = NoText | Text(textValue: string)
  datatype MaybeCount = NoCount | Count(countValue: nat)
  datatype Slide = SlideInfo(isDuplicate: bool)
  datatype NoteContent = Content(contentTitle: MaybeText, contentBody: MaybeText, contentAuthor: MaybeText, contentLikes: MaybeCount, contentCollects: MaybeCount, contentComments: MaybeCount, contentSlides: seq<Slide>, contentDate: MaybeText)
  datatype PageView = View(viewRequestedUrl: string, viewNoteKey: string, viewContainer: bool, viewWall: bool, viewContent: NoteContent)
  datatype BrowserState = Snapshot(activeView: PageView, navigationCompleted: bool, siteNotes: map<string, NoteContent>)
  datatype Effects = Effects(navigationAttempts: seq<string>, resourceWrites: seq<string>)
  datatype Request = NoteDetailRequest(noteUrl: string)
  datatype Result = NoteDetailResult(resultUrl: string, title: string, bodyText: string, author: MaybeText, likes: MaybeCount, collects: MaybeCount, commentsCount: MaybeCount, imageCount: MaybeCount, publishTime: MaybeText, loginRequired: bool)
  datatype Outcome = Fetched(detail: Result) | LoginBlocked(blocked: Result) | InvalidUrl | LoadFailed | BrokenPage
  ghost function TextOrEmpty(x: MaybeText): string { if x.Text? then x.textValue else "" }
  ghost predicate HasPrefix(s: string, prefix: string) { |prefix| <= |s| && s[..|prefix|] == prefix }
  ghost predicate TokenAt(s: string, i: int) { 0 <= i && i + |"xsec_token="| <= |s| && s[i..i + |"xsec_token="|] == "xsec_token=" }
  ghost predicate HasTokenMarker(s: string) { exists i {:trigger TokenAt(s, i)} :: TokenAt(s, i) }
  ghost predicate Requires(req: Request) { HasPrefix(req.noteUrl, "https://www.rednote.com/") && HasTokenMarker(req.noteUrl) }
  ghost function RealSlideIndices(c: NoteContent): set<int> { set i | 0 <= i < |c.contentSlides| && !c.contentSlides[i].isDuplicate :: i }
  ghost predicate HasVisibleContent(c: NoteContent) { TextOrEmpty(c.contentTitle) != "" || TextOrEmpty(c.contentBody) != "" }
  ghost predicate ResourceBound(req: Request, st: BrowserState) { st.activeView.viewRequestedUrl == req.noteUrl && st.activeView.viewNoteKey in st.siteNotes && st.siteNotes[st.activeView.viewNoteKey] == st.activeView.viewContent }
  ghost predicate SuccessResult(req: Request, st: BrowserState, r: Result) { ResourceBound(req, st) && r.resultUrl == req.noteUrl && r.title == TextOrEmpty(st.activeView.viewContent.contentTitle) && r.bodyText == TextOrEmpty(st.activeView.viewContent.contentBody) && r.author == st.activeView.viewContent.contentAuthor && r.likes == st.activeView.viewContent.contentLikes && r.collects == st.activeView.viewContent.contentCollects && r.commentsCount == st.activeView.viewContent.contentComments && r.imageCount == Count(|RealSlideIndices(st.activeView.viewContent)|) && r.publishTime == st.activeView.viewContent.contentDate && !r.loginRequired }
  ghost predicate WallResult(req: Request, r: Result) { r.resultUrl == req.noteUrl && r.title == "" && r.bodyText == "" && r.author.NoText? && r.likes.NoCount? && r.collects.NoCount? && r.commentsCount.NoCount? && r.imageCount.NoCount? && r.publishTime.NoText? && r.loginRequired }
  ghost predicate ReadFrame(before: BrowserState, after: BrowserState, fx: Effects) { before.siteNotes == after.siteNotes && fx.resourceWrites == [] }
  ghost predicate Contract(req: Request, before: BrowserState, after: BrowserState, outcome: Outcome, fx: Effects) { ReadFrame(before, after, fx) && (if !Requires(req) then outcome.InvalidUrl? && after == before && fx.navigationAttempts == [] else fx.navigationAttempts == [req.noteUrl] && (if !after.navigationCompleted then outcome.LoadFailed? else after.activeView.viewRequestedUrl == req.noteUrl && (if after.activeView.viewWall then outcome.LoginBlocked? && WallResult(req, outcome.blocked) else if !after.activeView.viewContainer || !HasVisibleContent(after.activeView.viewContent) then outcome.BrokenPage? else outcome.Fetched? && SuccessResult(req, after, outcome.detail)))) }
}
