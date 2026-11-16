// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_powerpoint__slides/powerpoint_list_slides.py

module Contract_powerpoint_list_slides_a27fbe0a {

  // Abstract observations belong to the requested deck; browser polling and DOM access are outside this model.
  datatype SlidesRequest = SlidesRequest(deckUrl: string)
  datatype SlideOption = SlideOption(slideLabel: string, parsedPosition: int)
  datatype RailSnapshot = RailSnapshot(present: bool, header: string, options: seq<SlideOption>)
  datatype DeckObservation = DeckObservation(readyRail: RailSnapshot, extractedRail: RailSnapshot)
  datatype SlideRow = SlideRow(index: int, title: string, layoutName: string)
  datatype SlidesResult = SlidesResult(deckUrl: string, deckTitle: string, slideRows: seq<SlideRow>, totalSlides: int)
  datatype SlideOutcome = SlidesReturned(slidesValue: SlidesResult) | BlankUrl | GotoFailed | ViewerTimedOut | SlideListMissing | ReadFailed
  datatype UiAction = SelectSlide | ScrollSlides | ClickSlide | OpenFlyout | TypeOnSlide | ChangeSlides | EnterSlideShow | EnterSorter | ChangeFile | ChangeMetadata | Login | CloseBrowser
  datatype Effect = Effect(navigations: seq<string>, interactions: seq<UiAction>)
  datatype State = State(decks: map<string, DeckObservation>, browserOpen: bool)

  ghost predicate Space(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate NonBlank(s: string) { exists i :: 0 <= i < |s| && !Space(s[i]) }
  ghost function JoinWords(words: seq<string>): string
    decreases |words|
  {
    if |words| == 0 then "" else if |words| == 1 then words[0] else words[0] + " " + JoinWords(words[1..])
  }
  // The intervals partition all non-whitespace text into ordered words.
  ghost predicate Clean(s: string, t: string) {
    exists starts: seq<int>, ends: seq<int>, words: seq<string> ::
      |starts| == |ends| && |ends| == |words| &&
      (forall i | 0 <= i < |words| ::
         0 <= starts[i] < ends[i] <= |s| && words[i] == s[starts[i]..ends[i]] &&
         (forall j | starts[i] <= j < ends[i] :: !Space(s[j]))) &&
      (|words| == 0 ==> (t == "" && forall j | 0 <= j < |s| :: Space(s[j]))) &&
      (|words| > 0 ==>
         (t == JoinWords(words) &&
          (forall j | 0 <= j < starts[0] :: Space(s[j])) &&
          (forall j | ends[|words|-1] <= j < |s| :: Space(s[j])))) &&
      (forall i | 0 <= i && i + 1 < |words| ::
         ends[i] < starts[i+1] &&
         (forall j | ends[i] <= j < starts[i+1] :: Space(s[j])))
  }

  ghost predicate TitleFromLabel(slideLabel: string, title: string) {
    if slideLabel == "Slide" then title == ""
    else if |slideLabel| >= 6 && slideLabel[..6] == "Slide " then Clean(slideLabel[6..], title)
    else Clean(slideLabel, title)
  }
  ghost predicate Ready(rail: RailSnapshot) {
    rail.present && |rail.options| > 0 && exists title: string :: Clean(rail.header, title) && title != ""
  }
  ghost predicate Requires(request: SlidesRequest) { NonBlank(request.deckUrl) }
  ghost predicate ResultMatches(request: SlidesRequest, view: DeckObservation, result: SlidesResult) {
    view.extractedRail.present &&
    result.deckUrl == request.deckUrl &&
    Clean(view.extractedRail.header, result.deckTitle) &&
    result.totalSlides == |result.slideRows| &&
    |result.slideRows| == |view.extractedRail.options| &&
    (forall i | 0 <= i < |result.slideRows| ::
       result.slideRows[i].index ==
       (if view.extractedRail.options[i].parsedPosition > 0
        then view.extractedRail.options[i].parsedPosition else i + 1) &&
       TitleFromLabel(view.extractedRail.options[i].slideLabel, result.slideRows[i].title) &&
       result.slideRows[i].layoutName == "")
  }
  // Effects record actions initiated by this invocation, including an attempted goto.
  ghost predicate Contract(request: SlidesRequest, before: State, after: State, outcome: SlideOutcome, effect: Effect) {
    before.decks == after.decks && before.browserOpen == after.browserOpen &&
    effect.interactions == [] &&
    (if !Requires(request) then
       outcome.BlankUrl? && effect.navigations == []
     else
       effect.navigations == [request.deckUrl] &&
       (if outcome.SlidesReturned? then
          request.deckUrl in before.decks &&
          Ready(before.decks[request.deckUrl].readyRail) &&
          ResultMatches(request, before.decks[request.deckUrl], outcome.slidesValue)
        else if outcome.ViewerTimedOut? then
          request.deckUrl !in before.decks || !Ready(before.decks[request.deckUrl].readyRail)
        else if outcome.SlideListMissing? then
          request.deckUrl in before.decks && Ready(before.decks[request.deckUrl].readyRail) &&
          !before.decks[request.deckUrl].extractedRail.present
        else outcome.GotoFailed? || outcome.ReadFailed?))
  }
}
