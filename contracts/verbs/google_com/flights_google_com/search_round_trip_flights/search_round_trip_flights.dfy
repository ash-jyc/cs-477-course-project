// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/flights_google_com/search_round_trip_flights/search_round_trip_flights.py

module Contract_search_round_trip_flights_440bcc82 {

  // Abstract search snapshot and effects; this does not implement browser interaction.
  datatype Cabin = Economy | PremiumEconomy | Business | First
  datatype Stops = Any | Nonstop | OneOrFewer | TwoOrFewer
  datatype Site = GoogleFlights | OtherSite
  datatype FailureKind = InvalidRequest | AirlineUnavailable | SiteFailure
  datatype Request = Request(rqOrigin: string, rqDestination: string, rqDepartureDay: int, rqReturnDay: int, rqTodayDay: int, rqAdults: int, rqCabin: Cabin, rqMaxResults: int, rqAirlines: seq<string>, rqIncludeAirlines: bool, rqMaxStops: Stops)
  datatype Leg = Leg(lgId: string, lgAirlines: set<string>, lgOrigin: string, lgDestination: string, lgDepartureTime: string, lgDepartureDate: string, lgArrivalTime: string, lgArrivalDate: string, lgDuration: string, lgStops: int)
  datatype BookingPage = BookingPage(bpUrl: string, bpSite: Site, bpOutboundId: string, bpReturnId: string, bpProviderOptions: set<string>)
  datatype ReturnOption = ReturnOption(roLeg: Leg, roPrice: real, roCurrency: string, roBookingPage: BookingPage, roSeparateTickets: bool)
  datatype DepartingOption = DepartingOption(doOutbound: Leg, doReturns: seq<ReturnOption>)
  datatype SearchData = SearchData(sdOrigin: string, sdDestination: string, sdDepartureDay: int, sdReturnDay: int, sdAdults: int, sdCabin: Cabin, sdTotal: int, sdOptions: seq<DepartingOption>, sdAvailableAirlines: set<string>)
  datatype Observation = Ready(obSearch: SearchData) | SiteError
  datatype State = State(stObservation: Observation, stIsoDates: map<int, string>, stBookings: set<string>, stPurchases: set<string>, stPageUrl: string)
  datatype Effects = Effects(efGooglePages: seq<string>, efProviderClicks: seq<string>, efPurchaseAttempts: seq<string>)
  datatype Itinerary = Itinerary(itRank: int, itAirlines: set<string>, itOutbound: Leg, itReturn: Leg, itPrice: real, itCurrency: string, itBookingUrl: string, itSeparateTickets: bool)
  datatype Result = Result(rsOrigin: string, rsDestination: string, rsDepartureDate: string, rsReturnDate: string, rsAdults: int, rsCabin: Cabin, rsItineraries: seq<Itinerary>, rsTotalDeparting: int, rsTruncated: bool)
  datatype Outcome = Success(successValue: Result) | Failure(failureKind: FailureKind)

  ghost predicate RequestedAirline(q: Request, a: string) { exists i | 0 <= i < |q.rqAirlines| :: q.rqAirlines[i] == a }
  ghost predicate ValidRequest(q: Request) {
    q.rqOrigin != "" && q.rqDestination != "" && q.rqDepartureDay >= q.rqTodayDay &&
    q.rqReturnDay > q.rqDepartureDay && 1 <= q.rqAdults <= 9 && 1 <= q.rqMaxResults <= 10 &&
    (forall i | 0 <= i < |q.rqAirlines| :: q.rqAirlines[i] != "") &&
    (forall i, j | 0 <= i < j < |q.rqAirlines| :: q.rqAirlines[i] != q.rqAirlines[j])
  }
  ghost predicate SnapshotFor(q: Request, s: SearchData) {
    s.sdOrigin == q.rqOrigin && s.sdDestination == q.rqDestination &&
    s.sdDepartureDay == q.rqDepartureDay && s.sdReturnDay == q.rqReturnDay &&
    s.sdAdults == q.rqAdults && s.sdCabin == q.rqCabin &&
    0 <= s.sdTotal && |s.sdOptions| <= s.sdTotal
  }
  ghost predicate Requires(q: Request, before: State) {
    q.rqDepartureDay in before.stIsoDates && q.rqReturnDay in before.stIsoDates &&
    (before.stObservation.Ready? ==> SnapshotFor(q, before.stObservation.obSearch))
  }
  ghost predicate LegMatches(q: Request, leg: Leg) {
    leg.lgStops >= 0 &&
    (|q.rqAirlines| == 0 ||
     (if q.rqIncludeAirlines then exists a | a in leg.lgAirlines :: RequestedAirline(q, a)
      else forall a | a in leg.lgAirlines :: !RequestedAirline(q, a))) &&
    (q.rqMaxStops == Any ||
     (q.rqMaxStops == Nonstop && leg.lgStops == 0) ||
     (q.rqMaxStops == OneOrFewer && leg.lgStops <= 1) ||
     (q.rqMaxStops == TwoOrFewer && leg.lgStops <= 2))
  }
  ghost predicate AirlinesAvailable(q: Request, s: SearchData) {
    forall i | 0 <= i < |q.rqAirlines| :: q.rqAirlines[i] in s.sdAvailableAirlines
  }
  ghost function SelectionCount(q: Request, s: SearchData): int {
    if |s.sdOptions| < q.rqMaxResults then |s.sdOptions| else q.rqMaxResults
  }
  ghost predicate TopCompatible(q: Request, d: DepartingOption, j: int) {
    0 <= j < |d.doReturns| && LegMatches(q, d.doReturns[j].roLeg) &&
    (forall k | 0 <= k < j :: !LegMatches(q, d.doReturns[k].roLeg))
  }
  ghost predicate Complete(q: Request, s: SearchData) {
    (s.sdTotal == 0 ==> |s.sdOptions| == 0) &&
    (s.sdTotal > 0 ==> |s.sdOptions| > 0) &&
    (forall i | 0 <= i < SelectionCount(q, s) && i < |s.sdOptions| ::
       LegMatches(q, s.sdOptions[i].doOutbound) &&
       (exists j | 0 <= j < |s.sdOptions[i].doReturns| :: TopCompatible(q, s.sdOptions[i], j)))
  }
  ghost predicate SelectedItinerary(q: Request, d: DepartingOption, rank: int, it: Itinerary) {
    it.itRank == rank && it.itOutbound == d.doOutbound &&
    (exists j | 0 <= j < |d.doReturns| ::
       TopCompatible(q, d, j) &&
       it.itReturn == d.doReturns[j].roLeg &&
       it.itAirlines == d.doOutbound.lgAirlines + d.doReturns[j].roLeg.lgAirlines &&
       it.itPrice == d.doReturns[j].roPrice &&
       it.itCurrency == d.doReturns[j].roCurrency &&
       it.itSeparateTickets == d.doReturns[j].roSeparateTickets &&
       it.itBookingUrl == d.doReturns[j].roBookingPage.bpUrl &&
       it.itBookingUrl != "" &&
       d.doReturns[j].roBookingPage.bpSite == GoogleFlights &&
       d.doReturns[j].roBookingPage.bpOutboundId == d.doOutbound.lgId &&
       d.doReturns[j].roBookingPage.bpReturnId == d.doReturns[j].roLeg.lgId &&
       d.doReturns[j].roBookingPage.bpProviderOptions != {})
  }
  ghost predicate ResultShape(q: Request, before: State, s: SearchData, r: Result) {
    q.rqDepartureDay in before.stIsoDates && q.rqReturnDay in before.stIsoDates &&
    r.rsOrigin == q.rqOrigin && r.rsDestination == q.rqDestination &&
    r.rsDepartureDate == before.stIsoDates[q.rqDepartureDay] &&
    r.rsReturnDate == before.stIsoDates[q.rqReturnDay] &&
    r.rsAdults == q.rqAdults && r.rsCabin == q.rqCabin &&
    r.rsTotalDeparting == s.sdTotal &&
    |r.rsItineraries| == SelectionCount(q, s) &&
    r.rsTruncated == (s.sdTotal > |r.rsItineraries|) &&
    (forall i | 0 <= i < |r.rsItineraries| && i < |s.sdOptions| ::
       SelectedItinerary(q, s.sdOptions[i], i + 1, r.rsItineraries[i]))
  }
  ghost predicate ReadyContract(q: Request, before: State, s: SearchData, outcome: Outcome) {
    if s.sdTotal > 0 && !AirlinesAvailable(q, s) then
      outcome.Failure? && outcome.failureKind == AirlineUnavailable
    else if !Complete(q, s) then
      outcome.Failure? && outcome.failureKind == SiteFailure
    else
      outcome.Success? && ResultShape(q, before, s, outcome.successValue)
  }
  ghost predicate Contract(q: Request, before: State, after: State, outcome: Outcome, effects: Effects) {
    Requires(q, before) &&
    after.stBookings == before.stBookings && after.stPurchases == before.stPurchases &&
    effects.efProviderClicks == [] && effects.efPurchaseAttempts == [] &&
    (if !ValidRequest(q) then
       outcome.Failure? && outcome.failureKind == InvalidRequest
     else if before.stObservation.SiteError? then
       outcome.Failure? && outcome.failureKind == SiteFailure
     else ReadyContract(q, before, before.stObservation.obSearch, outcome))
  }
}
