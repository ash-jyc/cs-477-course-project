// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/Microsoft_Employees/MS_Travel/aka_ms__cytric_hotel_search/cytric_hotel_search.py

module Contract_cytric_hotel_search_fe362e6f {

  // Dates are ordinal days; cards are the displayed first-page list after search.
  // Browser actions abstract the implementation; they do not model Playwright calls.
  datatype CalendarDate = CalendarDate(ordinal: int)
  datatype MaybeText = NoText | SomeText(textValue: string)
  datatype Request = Req(reqLocation: string, reqCheckin: CalendarDate, reqCheckout: CalendarDate, reqGuests: int, reqMaxResults: int)
  datatype HotelCard = Card(cName: string, cAddress: string, cStar: string, cDistance: string, cNightly: string, cRateLabel: string, cTotal: MaybeText, cRateDetail: string, cPolicy: string, cRefund: MaybeText, cRef: MaybeText)
  datatype HotelOption = HotelOption(oName: string, oAddress: string, oStar: string, oDistance: string, oNightly: string, oRateLabel: string, oTotal: MaybeText, oRateDetail: string, oPolicy: string, oRefund: MaybeText, oRef: MaybeText)
  datatype ResultsPage = ResultsPage(pageLocation: string, pageCheckin: CalendarDate, pageCheckout: CalendarDate, pageGuests: int, pageCards: seq<HotelCard>)
  datatype SearchResult = SearchResult(resLocation: string, resCheckin: CalendarDate, resCheckout: CalendarDate, resGuests: int, resNights: int, resOccupancy: string, resOptions: seq<HotelOption>, resTotal: int)
  datatype Outcome = SearchSucceeded(successData: SearchResult) | InvalidMaximum | InvalidRange | UnsupportedOccupancy | SearchFailed(failureMessage: string)
  datatype Action = PortalVisit(portalUrl: string) | CytricLinkClick | SessionEntry(sessionHost: string, sessionToken: string) | HotelFormOpen | DestinationPick(typedLocation: string, suggestions: seq<string>, chosenDestination: string) | DatesPick(pickedStart: CalendarDate, pickedEnd: CalendarDate) | OccupancyPick(occupancyName: string) | SearchSubmit | ResultsRead | ResultsRefine | SignIn | HotelSelect | RoomSelect | CheckoutContinue | RoomHold | RoomBook
  datatype Effects = Effects(steps: seq<Action>)
  datatype State = State(stPageId: string, stAccountId: string, stSignedIn: bool, stUsedTokens: set<string>, stResults: ResultsPage, stSelections: map<string, set<string>>, stHolds: map<string, set<string>>, stBookings: map<string, set<string>>)

  ghost function OptionFromCard(c: HotelCard): HotelOption {
    HotelOption(c.cName, c.cAddress, c.cStar, c.cDistance, c.cNightly, c.cRateLabel, c.cTotal, c.cRateDetail, c.cPolicy, c.cRefund, c.cRef)
  }
  ghost function PrefixCount(cards: seq<HotelCard>, limit: int): int {
    if limit <= 0 then 0 else if limit < |cards| then limit else |cards|
  }
  ghost predicate Requires(req: Request, before: State) {
    before.stPageId != "" && before.stAccountId != "" && before.stSignedIn
  }
  ghost predicate SafeFrame(before: State, after: State, fx: Effects) {
    after.stPageId == before.stPageId && after.stAccountId == before.stAccountId &&
    after.stSignedIn == before.stSignedIn &&
    after.stSelections == before.stSelections && after.stHolds == before.stHolds &&
    after.stBookings == before.stBookings &&
    (forall i | 0 <= i < |fx.steps| ::
       !fx.steps[i].SignIn? && !fx.steps[i].HotelSelect? && !fx.steps[i].RoomSelect? &&
       !fx.steps[i].CheckoutContinue? && !fx.steps[i].RoomHold? && !fx.steps[i].RoomBook?)
  }
  ghost predicate FreshSessions(before: State, after: State, fx: Effects) {
    before.stUsedTokens <= after.stUsedTokens &&
    (forall i | 0 <= i < |fx.steps| && fx.steps[i].SessionEntry? ::
       fx.steps[i].sessionHost == "americas.amadeus.cytric.net" &&
       fx.steps[i].sessionToken != "" &&
       fx.steps[i].sessionToken !in before.stUsedTokens &&
       fx.steps[i].sessionToken in after.stUsedTokens) &&
    (forall t | t in after.stUsedTokens && t !in before.stUsedTokens ::
       exists i | 0 <= i < |fx.steps| ::
         fx.steps[i].SessionEntry? && fx.steps[i].sessionToken == t) &&
    (forall i, j | 0 <= i < |fx.steps| && 0 <= j < |fx.steps| && i < j &&
                   fx.steps[i].SessionEntry? && fx.steps[j].SessionEntry? ::
       fx.steps[i].sessionToken != fx.steps[j].sessionToken)
  }
  ghost predicate NoUnrequestedRefinement(fx: Effects) {
    forall i | 0 <= i < |fx.steps| :: !fx.steps[i].ResultsRefine?
  }
  ghost predicate SuccessfulWorkflow(req: Request, before: State, after: State, fx: Effects) {
    |fx.steps| > 0 && fx.steps[0] == PortalVisit("https://aka.ms/mytravel") &&
    (exists l, s, f, d, t, o, q, r | 0 < l < s < f < d < t < o < q < r < |fx.steps| ::
       fx.steps[l].CytricLinkClick? &&
       fx.steps[s].SessionEntry? &&
       after.stUsedTokens == before.stUsedTokens + {fx.steps[s].sessionToken} &&
       fx.steps[f].HotelFormOpen? &&
       fx.steps[d].DestinationPick? &&
       fx.steps[d].typedLocation == req.reqLocation &&
       |fx.steps[d].suggestions| > 0 &&
       fx.steps[d].chosenDestination == fx.steps[d].suggestions[0] &&
       fx.steps[t] == DatesPick(req.reqCheckin, req.reqCheckout) &&
       fx.steps[o] == OccupancyPick(if req.reqGuests == 1 then "Single" else "Double") &&
       fx.steps[q].SearchSubmit? && fx.steps[r].ResultsRead?) &&
    after.stResults.pageLocation == req.reqLocation &&
    after.stResults.pageCheckin == req.reqCheckin &&
    after.stResults.pageCheckout == req.reqCheckout &&
    after.stResults.pageGuests == req.reqGuests
  }
  ghost predicate ReturnedDisplayedPrefix(req: Request, page: ResultsPage, data: SearchResult) {
    data.resLocation == req.reqLocation && data.resCheckin == req.reqCheckin &&
    data.resCheckout == req.reqCheckout && data.resGuests == req.reqGuests &&
    data.resNights == req.reqCheckout.ordinal - req.reqCheckin.ordinal &&
    data.resOccupancy == (if req.reqGuests == 1 then "Single" else "Double") &&
    |data.resOptions| == PrefixCount(page.pageCards, req.reqMaxResults) &&
    |data.resOptions| <= |page.pageCards| && data.resTotal == |data.resOptions| &&
    (forall i | 0 <= i < |data.resOptions| && i < |page.pageCards| ::
       data.resOptions[i] == OptionFromCard(page.pageCards[i]))
  }
  ghost predicate Contract(req: Request, before: State, after: State, out: Outcome, fx: Effects) {
    Requires(req, before) && SafeFrame(before, after, fx) &&
    FreshSessions(before, after, fx) && NoUnrequestedRefinement(fx) &&
    (req.reqMaxResults <= 0 ==> out.InvalidMaximum?) &&
    (req.reqMaxResults > 0 && req.reqCheckout.ordinal <= req.reqCheckin.ordinal ==> out.InvalidRange?) &&
    (out.InvalidMaximum? ==> req.reqMaxResults <= 0 && after == before && fx.steps == []) &&
    (out.InvalidRange? ==> req.reqMaxResults > 0 && req.reqCheckout.ordinal <= req.reqCheckin.ordinal && after == before && fx.steps == []) &&
    (out.UnsupportedOccupancy? ==> req.reqMaxResults > 0 && req.reqCheckout.ordinal > req.reqCheckin.ordinal && req.reqGuests != 1 && req.reqGuests != 2) &&
    (out.SearchFailed? ==> req.reqMaxResults > 0 && req.reqCheckout.ordinal > req.reqCheckin.ordinal) &&
    (out.SearchSucceeded? ==> req.reqMaxResults > 0 && req.reqCheckout.ordinal > req.reqCheckin.ordinal &&
                              (req.reqGuests == 1 || req.reqGuests == 2) &&
                              SuccessfulWorkflow(req, before, after, fx) &&
                              ReturnedDisplayedPrefix(req, after.stResults, out.successData))
  }
  // The described extra_prompt_results hook is absent from the executable request and flow; it is unresolved here.
}
