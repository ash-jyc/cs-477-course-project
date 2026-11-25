// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_powerpoint__extract_slide_text/extract_powerpoint_slide_text.py

module Contract_extract_powerpoint_slide_text_45c40b9b {

  // Slides and shape labels are observations of the editor. Their cleaned text is supplied by the observation boundary; this module specifies the action over those observations.
  datatype Request = Request(deckUrl: string, slideIndex: int)
  datatype Shape = Shape(cleanedLabel: string, unfilledPlaceholder: bool)
  datatype Slide = Slide(cleanTitle: string, shapeLabels: seq<Shape>, speakerNotes: string, ghostNotes: bool)
  datatype Deck = Deck(accountId: string, slides: seq<Slide>)
  datatype ViewMode = Editing | SlideShow | Sorter
  datatype BrowserState = BrowserState(decks: map<string, Deck>, signedIn: set<string>, pageUrl: string, selected: int, notesOpen: bool, mode: ViewMode, browserOpen: bool)
  datatype UiEvent = Navigate(navUrl: string) | SelectThumbnail(selectedUrl: string, selectedIndex: int) | ToggleNotes(toggledUrl: string) | ViewTab | HomeTab | EditDeck(editedUrl: string) | LoginAttempt(loginAccount: string) | EnterSlideShow | EnterSorter | CloseBrowser
  datatype Effect = Effect(events: seq<UiEvent>)
  datatype Result = Success(outUrl: string, outIndex: int, outTitle: string, outBody: string, outNotes: string) | InvalidUrl | SlideNotFound | ViewerFailure
  ghost predicate Requires(r: Request, before: BrowserState) { before.browserOpen && before.mode == Editing }
  ghost predicate Usable(r: Request, before: BrowserState) { r.deckUrl in before.decks && before.decks[r.deckUrl].accountId in before.signedIn && 1 <= r.slideIndex <= |before.decks[r.deckUrl].slides| }
  ghost function KeptLabels(xs: seq<Shape>): seq<string> decreases |xs| { if |xs| == 0 then [] else (if xs[0].unfilledPlaceholder || xs[0].cleanedLabel == "" then [] else [xs[0].cleanedLabel]) + KeptLabels(xs[1..]) }
  ghost function DropFirst(xs: seq<string>, title: string): seq<string> decreases |xs| { if |xs| == 0 then [] else if title != "" && xs[0] == title then xs[1..] else [xs[0]] + DropFirst(xs[1..], title) }
  ghost function JoinLines(xs: seq<string>): string decreases |xs| { if |xs| == 0 then "" else if |xs| == 1 then xs[0] else xs[0] + "\n" + JoinLines(xs[1..]) }
  ghost function BodyOf(sl: Slide): string { JoinLines(DropFirst(KeptLabels(sl.shapeLabels), sl.cleanTitle)) }
  ghost function NotesOf(sl: Slide): string { if sl.ghostNotes || sl.speakerNotes == "Click to add notes" then "" else sl.speakerNotes }
  ghost predicate AllowedEvent(ev: UiEvent, r: Request, before: BrowserState) { (ev.Navigate? && ev.navUrl == r.deckUrl) || (ev.SelectThumbnail? && Usable(r, before) && ev.selectedUrl == r.deckUrl && ev.selectedIndex == r.slideIndex) || (ev.ToggleNotes? && Usable(r, before) && !before.notesOpen && ev.toggledUrl == r.deckUrl) || ev.ViewTab? || ev.HomeTab? }
  ghost predicate SafeTrace(fx: Effect, r: Request, before: BrowserState) { forall i | 0 <= i < |fx.events| :: AllowedEvent(fx.events[i], r, before) }
  ghost predicate HasClick(fx: Effect) { exists i | 0 <= i < |fx.events| :: fx.events[i].SelectThumbnail? }
  ghost predicate HasToggle(fx: Effect) { exists i | 0 <= i < |fx.events| :: fx.events[i].ToggleNotes? }
  ghost predicate NavigatedThenClicked(fx: Effect, r: Request) { exists i, j | 0 <= i < j < |fx.events| :: fx.events[i].Navigate? && fx.events[i].navUrl == r.deckUrl && fx.events[j].SelectThumbnail? && fx.events[j].selectedUrl == r.deckUrl && fx.events[j].selectedIndex == r.slideIndex }
  ghost predicate HasNavigation(fx: Effect, r: Request) { exists i | 0 <= i < |fx.events| :: fx.events[i].Navigate? && fx.events[i].navUrl == r.deckUrl }
  ghost predicate FileAndBrowserFrame(before: BrowserState, after: BrowserState) { after.decks == before.decks && after.signedIn == before.signedIn && after.browserOpen == before.browserOpen && after.mode == before.mode }
  ghost predicate Contract(r: Request, before: BrowserState, after: BrowserState, out: Result, fx: Effect) { Requires(r, before) && FileAndBrowserFrame(before, after) && SafeTrace(fx, r, before) && ((out.Success? && Usable(r, before) && NavigatedThenClicked(fx, r) && after.selected == r.slideIndex && (!HasToggle(fx) ==> after.notesOpen == before.notesOpen) && out.outUrl == r.deckUrl && out.outIndex == r.slideIndex && out.outTitle == before.decks[r.deckUrl].slides[r.slideIndex - 1].cleanTitle && out.outBody == BodyOf(before.decks[r.deckUrl].slides[r.slideIndex - 1]) && out.outNotes == NotesOf(before.decks[r.deckUrl].slides[r.slideIndex - 1])) || (out.InvalidUrl? && r.deckUrl == "" && after == before && |fx.events| == 0) || (out.SlideNotFound? && (r.slideIndex < 1 || (r.deckUrl in before.decks && r.slideIndex > |before.decks[r.deckUrl].slides|)) && !HasClick(fx) && after.selected == before.selected && (r.slideIndex < 1 ==> (after == before && |fx.events| == 0)) && (r.slideIndex >= 1 ==> HasNavigation(fx, r))) || (out.ViewerFailure? && r.deckUrl != "")) }
}
