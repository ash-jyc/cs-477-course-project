// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/docs_google_com/word_count/google_docs_word_count.py

module Contract_google_docs_word_count_fb035bd0 {

  // SiteState is an abstract snapshot of the current account and observations available during this invocation. It does not simulate Playwright or the browser UI.
  datatype Counts = Counts(pages: int, words: int, characters: int, charactersExcludingSpaces: int)
  datatype CountReading = Unavailable | Observed(readingCounts: Counts)
  datatype Document = Doc(docId: string, docTitle: string, accessibleAccounts: set<string>, reading: CountReading)
  datatype SearchHit = Hit(hitDocId: string, visibleName: string)
  datatype SearchView = NoTopResults | TopResults(hits: seq<SearchHit>)
  datatype SiteState = SiteState(accountId: string, accountControlVisible: bool, homeAvailable: bool, documents: seq<Document>, searchView: SearchView, editorReady: bool, dialogAvailable: bool)
  datatype Request = Request(documentTitle: string)
  datatype WordCountValues = WordCountValues(documentTitle: string, pages: int, words: int, characters: int, charactersExcludingSpaces: int)
  datatype Result = CountSuccess(value: WordCountValues) | AuthenticationRequired | DocumentNotFound | DocumentTitleAmbiguous | OperationalFailure
  datatype MutationKind = BodyEdit | TitleEdit | DisplayToggle | Share | Star | Move | Copy | Trash
  datatype DocMutation = Mutation(mutDocId: string, kind: MutationKind)
  datatype Effect = Effect(homeOpened: bool, searchSubmitted: bool, searchedTitle: string, openedDocId: string, toolsOpened: bool, dialogOpened: bool, dialogCancelled: bool, browserLaunched: bool, browserClosed: bool, documentMutations: seq<DocMutation>)

  ghost predicate WellFormed(s: SiteState) {
    (forall i, j | 0 <= i < |s.documents| && 0 <= j < |s.documents| :: i != j ==> s.documents[i].docId != s.documents[j].docId) &&
    (forall j | 0 <= j < |s.documents| :: s.documents[j].docId != "") &&
    (s.searchView.TopResults? ==>
       (forall i | 0 <= i < |s.searchView.hits| ::
          exists j | 0 <= j < |s.documents| ::
            s.searchView.hits[i].hitDocId == s.documents[j].docId &&
            s.searchView.hits[i].visibleName == s.documents[j].docTitle &&
            s.accountId in s.documents[j].accessibleAccounts))
  }

  ghost predicate Requires(req: Request, before: SiteState) { WellFormed(before) }

  ghost function MatchIndices(view: SearchView, title: string): set<int> {
    if view.TopResults? then
      set i | 0 <= i < |view.hits| && view.hits[i].visibleName == title :: i
    else {}
  }

  ghost predicate OpenedIdentity(req: Request, before: SiteState, eff: Effect) {
    eff.openedDocId != "" ==>
      before.searchView.TopResults? && |MatchIndices(before.searchView, req.documentTitle)| == 1 &&
      (forall i | 0 <= i < |before.searchView.hits| && before.searchView.hits[i].visibleName == req.documentTitle ::
         eff.openedDocId == before.searchView.hits[i].hitDocId)
  }

  ghost predicate SuccessRead(req: Request, before: SiteState, res: Result, eff: Effect) {
    res.CountSuccess? && before.searchView.TopResults? &&
    (exists i | 0 <= i < |before.searchView.hits| && before.searchView.hits[i].visibleName == req.documentTitle ::
       exists j | 0 <= j < |before.documents| ::
         before.searchView.hits[i].hitDocId == before.documents[j].docId &&
         eff.openedDocId == before.documents[j].docId && before.documents[j].reading.Observed? &&
         res.value.documentTitle == req.documentTitle &&
         res.value.pages == before.documents[j].reading.readingCounts.pages &&
         res.value.words == before.documents[j].reading.readingCounts.words &&
         res.value.characters == before.documents[j].reading.readingCounts.characters &&
         res.value.charactersExcludingSpaces == before.documents[j].reading.readingCounts.charactersExcludingSpaces)
  }

  ghost predicate UniqueReadingAvailable(req: Request, before: SiteState) {
    before.searchView.TopResults? &&
    (forall i | 0 <= i < |before.searchView.hits| && before.searchView.hits[i].visibleName == req.documentTitle ::
       exists j | 0 <= j < |before.documents| ::
         before.searchView.hits[i].hitDocId == before.documents[j].docId && before.documents[j].reading.Observed?)
  }

  ghost predicate ReadOnlyFrame(before: SiteState, after: SiteState, eff: Effect) {
    after.accountId == before.accountId && after.documents == before.documents &&
    !eff.browserLaunched && !eff.browserClosed && |eff.documentMutations| == 0
  }

  ghost predicate ActionEffects(req: Request, res: Result, eff: Effect) {
    (res.AuthenticationRequired? ==> eff.homeOpened && !eff.searchSubmitted && eff.openedDocId == "" && !eff.dialogOpened) &&
    ((res.DocumentNotFound? || res.DocumentTitleAmbiguous?) ==>
       eff.homeOpened && eff.searchSubmitted && eff.searchedTitle == req.documentTitle && eff.openedDocId == "" && !eff.dialogOpened) &&
    (res.CountSuccess? ==>
       eff.homeOpened && eff.searchSubmitted && eff.searchedTitle == req.documentTitle &&
       eff.openedDocId != "" && eff.toolsOpened && eff.dialogOpened && eff.dialogCancelled)
  }

  ghost predicate OutcomeRules(req: Request, before: SiteState, res: Result, eff: Effect) {
    if !before.homeAvailable then res.OperationalFailure?
    else if !before.accountControlVisible then res.AuthenticationRequired?
    else if before.searchView.NoTopResults? then res.DocumentNotFound?
    else if |MatchIndices(before.searchView, req.documentTitle)| == 0 then res.DocumentNotFound?
    else if |MatchIndices(before.searchView, req.documentTitle)| > 1 then res.DocumentTitleAmbiguous?
    else if !before.editorReady || !before.dialogAvailable || !UniqueReadingAvailable(req, before) then res.OperationalFailure?
    else SuccessRead(req, before, res, eff)
  }

  // Conditional on Requires: search hits identify accessible documents and document IDs are unique.
  ghost predicate Contract(req: Request, before: SiteState, after: SiteState, res: Result, eff: Effect) {
    Requires(req, before) && ReadOnlyFrame(before, after, eff) &&
    OpenedIdentity(req, before, eff) && ActionEffects(req, res, eff) &&
    OutcomeRules(req, before, res, eff)
  }
}
