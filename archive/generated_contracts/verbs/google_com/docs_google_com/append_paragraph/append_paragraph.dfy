// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/docs_google_com/append_paragraph/append_paragraph.py

module Contract_append_paragraph_6bd5dfc7 {

  // Abstract document state and observed action events; browser UI behavior is outside this model.
  // Top results is a search snapshot of document IDs, so equal titles can denote distinct tiles.
  datatype Request = MkRequest(documentTitle: string, text: string)
  datatype Result = MkResult(documentTitle: string, appended: bool, wordsBefore: nat, wordsAfter: nat)
  datatype Doc = MkDoc(title: string, paragraphs: seq<string>, wordCount: nat, sharedWith: set<string>, starred: bool, folder: string, trashed: bool)
  datatype State = MkState(accountId: string, accountVisible: bool, topResults: seq<string>, docs: map<string, Doc>)
  datatype WordRead = MkWordRead(targetId: string, words: nat)
  datatype BodyWrite = MkBodyWrite(targetId: string, text: string)
  datatype Effects = MkEffects(visitedHome: bool, searches: seq<string>, openedDocs: seq<string>, counts: seq<WordRead>, writes: seq<BodyWrite>, copies: set<string>)
  datatype Outcome = Success(value: Result) | AuthenticationRequired | DocumentNotFound | DocumentTitleAmbiguous | OtherFailure

  ghost predicate Requires(req: Request, before: State) {
    forall i: int :: 0 <= i && i < |before.topResults| ==> before.topResults[i] in before.docs.Keys
  }

  ghost predicate MatchAt(s: State, req: Request, i: int) {
    0 <= i && i < |s.topResults| && s.topResults[i] in s.docs.Keys &&
    s.docs[s.topResults[i]].title == req.documentTitle
  }

  ghost predicate NoMatch(s: State, req: Request) {
    forall i: int :: 0 <= i && i < |s.topResults| ==> !MatchAt(s, req, i)
  }

  ghost predicate MultipleMatches(s: State, req: Request) {
    exists i: int :: 0 <= i && i < |s.topResults| && MatchAt(s, req, i) &&
                     (exists j: int :: i < j && j < |s.topResults| && MatchAt(s, req, j))
  }

  ghost predicate UniqueMatch(s: State, req: Request, docId: string) {
    exists i: int :: 0 <= i && i < |s.topResults| && MatchAt(s, req, i) &&
                     s.topResults[i] == docId &&
                     (forall j: int :: 0 <= j && j < |s.topResults| && MatchAt(s, req, j) ==> j == i)
  }

  ghost predicate Prefix(xs: seq<string>, ys: seq<string>) {
    |xs| <= |ys| && (forall i: int :: 0 <= i && i < |xs| ==> xs[i] == ys[i])
  }

  ghost predicate WroteTo(fx: Effects, docId: string) {
    exists k: int :: 0 <= k && k < |fx.writes| && fx.writes[k].targetId == docId
  }

  // The selected body may have a partial append on failure; metadata and other documents remain fixed.
  ghost predicate SafeFrame(before: State, after: State, fx: Effects) {
    before.accountId == after.accountId && before.docs.Keys == after.docs.Keys && fx.copies == {} &&
    (forall docId: string :: docId in before.docs.Keys && docId in after.docs.Keys ==>
                               before.docs[docId].title == after.docs[docId].title &&
                               before.docs[docId].sharedWith == after.docs[docId].sharedWith &&
                               before.docs[docId].starred == after.docs[docId].starred &&
                               before.docs[docId].folder == after.docs[docId].folder &&
                               before.docs[docId].trashed == after.docs[docId].trashed &&
                               Prefix(before.docs[docId].paragraphs, after.docs[docId].paragraphs) &&
                               (!WroteTo(fx, docId) ==> before.docs[docId] == after.docs[docId]))
  }

  ghost predicate SafeEffects(req: Request, before: State, fx: Effects) {
    (fx.searches == [] || fx.searches == [req.documentTitle]) &&
    (fx.searches != [] ==> fx.visitedHome) && |fx.openedDocs| <= 1 && |fx.writes| <= 1 &&
    (forall k: int :: 0 <= k && k < |fx.openedDocs| ==> UniqueMatch(before, req, fx.openedDocs[k])) &&
    (forall k: int :: 0 <= k && k < |fx.counts| ==> fx.counts[k].targetId in fx.openedDocs) &&
    (forall k: int :: 0 <= k && k < |fx.writes| ==>
                        fx.writes[k].targetId in fx.openedDocs && fx.writes[k].text == req.text)
  }

  ghost predicate AuthBranch(before: State, fx: Effects) {
    !before.accountVisible && fx.visitedHome && fx.searches == [] &&
    fx.openedDocs == [] && fx.counts == [] && fx.writes == []
  }

  ghost predicate NotFoundBranch(req: Request, before: State, fx: Effects) {
    before.accountVisible && NoMatch(before, req) && fx.visitedHome &&
    fx.searches == [req.documentTitle] && fx.openedDocs == [] && fx.counts == [] && fx.writes == []
  }

  ghost predicate AmbiguousBranch(req: Request, before: State, fx: Effects) {
    before.accountVisible && MultipleMatches(before, req) && fx.visitedHome &&
    fx.searches == [req.documentTitle] && fx.openedDocs == [] && fx.counts == [] && fx.writes == []
  }

  ghost predicate SuccessBranch(req: Request, before: State, after: State, res: Result, fx: Effects) {
    before.accountVisible &&
    (exists docId: string ::
       UniqueMatch(before, req, docId) && docId in before.docs.Keys && docId in after.docs.Keys &&
       fx.visitedHome && fx.searches == [req.documentTitle] && fx.openedDocs == [docId] &&
       fx.counts == [MkWordRead(docId, res.wordsBefore), MkWordRead(docId, res.wordsAfter)] &&
       fx.writes == [MkBodyWrite(docId, req.text)] &&
       after.docs[docId].paragraphs == before.docs[docId].paragraphs + [req.text] &&
       res.documentTitle == before.docs[docId].title &&
       res.wordsBefore == before.docs[docId].wordCount &&
       res.wordsAfter == after.docs[docId].wordCount &&
       res.appended == (res.wordsAfter > res.wordsBefore))
  }

  // OtherFailure covers unmodeled browser and dialog errors; the safety frame still applies.
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, fx: Effects) {
    Requires(req, before) && SafeFrame(before, after, fx) && SafeEffects(req, before, fx) &&
    (if outcome.Success? then SuccessBranch(req, before, after, outcome.value, fx)
     else if outcome.AuthenticationRequired? then AuthBranch(before, fx)
     else if outcome.DocumentNotFound? then NotFoundBranch(req, before, fx)
     else if outcome.DocumentTitleAmbiguous? then AmbiguousBranch(req, before, fx)
     else outcome.OtherFailure?)
  }
}
