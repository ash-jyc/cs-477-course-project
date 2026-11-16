// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/Microsoft_Employees/MS_Travel/aka_ms__cytric_flight_search/cytric_flight_search.py

module Contract_cytric_flight_search_c3311b9f {

  // Abstract search observations and travel state; browser mechanics are outside this model.
  datatype ReturnDate = NoReturn | ReturnOn(day: int)
  datatype Cabin = Economy | PremiumEconomy | Premium | Business | First | OtherCabin(raw: string)
  datatype OptionReference = NoReference | Reference(value: string)
  datatype Request = Request(origin: string, destination: string, departDay: int, returnDay: ReturnDate, passengers: int, cabin: Cabin, maxResults: int)
  datatype FlightOption = FlightOption(airline: string, flightNumbers: string, departTime: string, arriveTime: string, flownOrigin: string, flownDestination: string, duration: string, stops: string, shownCabin: string, price: string, priceNote: string, optionRef: OptionReference)
  datatype SearchData = SearchData(origin: string, destination: string, departDay: int, returnDay: ReturnDate, passengers: int, cabin: string, tripType: string, options: seq<FlightOption>, totalReturned: int)
  datatype ErrorKind = BadLimit | UnsupportedPassengers | UnsupportedCabin | ExecutionFailure
  datatype Result = Success(data: SearchData) | Failure(error: ErrorKind)
  datatype Action = PortalEntered(url: string) | CytricOpened(host: string, session: string) | FlightFormOpened | TripDirectionChosen(direction: string) | LocationChosen(field: string, query: string, choice: string) | DepartureChosen(depChosenDay: int) | ReturnChosen(retChosenDay: int) | CabinChosen(cabinText: string) | SearchSubmitted(searchSession: string) | ResultsRead(readSession: string) | FareSelected | FareHeld | CheckoutEntered | FareBooked | SignInAttempt
  datatype State = State(account: string, signedIn: bool, suggestions: map<string, seq<string>>, knownSessions: map<string, string>, visibleOffers: map<string, seq<FlightOption>>, selections: set<string>, holds: set<string>, bookings: set<string>)
  datatype Effects = Effects(sessionId: string, actions: seq<Action>, rendered: seq<FlightOption>)

  ghost predicate Requires(r: Request, before: State) { before.signedIn && before.account != "" }
  ghost predicate LocationsAvailable(r: Request, before: State) {
    r.origin in before.suggestions && r.destination in before.suggestions &&
    |before.suggestions[r.origin]| > 0 && |before.suggestions[r.destination]| > 0
  }
  ghost predicate SupportedCabin(c: Cabin) { !c.OtherCabin? }
  ghost function CabinLabel(c: Cabin): string {
    if c.Economy? then "Economy"
    else if c.PremiumEconomy? || c.Premium? then "Premium Economy"
    else if c.Business? then "Business"
    else if c.First? then "First" else ""
  }
  ghost function TripType(r: Request): string { if r.returnDay.NoReturn? then "one_way" else "round_trip" }
  ghost function Limit(n: int, count: int): int { if count < n then count else n }
  ghost predicate BusinessFrame(before: State, after: State) {
    after.account == before.account && after.signedIn == before.signedIn &&
    after.suggestions == before.suggestions && after.selections == before.selections &&
    after.holds == before.holds && after.bookings == before.bookings
  }
  // The trace records meaningful milestones and all prohibited fare or sign-in actions.
  ghost predicate SafeEffects(e: Effects) {
    forall i | 0 <= i < |e.actions| ::
      !e.actions[i].FareSelected? && !e.actions[i].FareHeld? &&
      !e.actions[i].CheckoutEntered? && !e.actions[i].FareBooked? &&
      !e.actions[i].SignInAttempt?
  }
  ghost predicate NoSearchSubmission(e: Effects) {
    forall i | 0 <= i < |e.actions| :: !e.actions[i].SearchSubmitted?
  }
  ghost function PlannedActions(r: Request, before: State, sid: string): seq<Action>
    requires LocationsAvailable(r, before)
  {
    [PortalEntered("https://aka.ms/mytravel"), CytricOpened("americas.amadeus.cytric.net", sid), FlightFormOpened]
    + (if r.returnDay.NoReturn? then [TripDirectionChosen("one_way")] else [])
    + [LocationChosen("From", r.origin, before.suggestions[r.origin][0]),
       LocationChosen("To", r.destination, before.suggestions[r.destination][0]),
       DepartureChosen(r.departDay)]
    + (if r.returnDay.ReturnOn? then [ReturnChosen(r.returnDay.day)] else [])
    + [CabinChosen(CabinLabel(r.cabin)), SearchSubmitted(sid), ResultsRead(sid)]
  }
  ghost predicate SuccessContract(r: Request, before: State, after: State, d: SearchData, e: Effects)
    requires r.maxResults > 0
  {
    LocationsAvailable(r, before) && SupportedCabin(r.cabin) &&
    e.sessionId != "" && !(e.sessionId in before.knownSessions) &&
    after.knownSessions == before.knownSessions[e.sessionId := before.account] &&
    after.visibleOffers == before.visibleOffers[e.sessionId := e.rendered] &&
    e.actions == PlannedActions(r, before, e.sessionId) &&
    d.origin == r.origin && d.destination == r.destination &&
    d.departDay == r.departDay && d.returnDay == r.returnDay &&
    d.passengers == r.passengers && d.cabin == CabinLabel(r.cabin) &&
    d.tripType == TripType(r) &&
    d.options == e.rendered[..Limit(r.maxResults, |e.rendered|)] &&
    d.totalReturned == |d.options|
  }
  ghost predicate Contract(r: Request, before: State, after: State, result: Result, e: Effects) {
    Requires(r, before) && BusinessFrame(before, after) && SafeEffects(e) &&
    (if r.maxResults <= 0 then
       result == Failure(BadLimit) && after == before && e.actions == [] && e.rendered == []
     else if r.passengers != 1 then
       result == Failure(UnsupportedPassengers) && after == before && e.actions == [] && e.rendered == []
     else if !SupportedCabin(r.cabin) then
       NoSearchSubmission(e) &&
       (result == Failure(UnsupportedCabin) || result == Failure(ExecutionFailure))
     else
       (result.Success? && SuccessContract(r, before, after, result.data, e)) ||
       (result.Failure? && result.error == ExecutionFailure))
  }
}
