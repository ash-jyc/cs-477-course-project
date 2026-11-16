// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/maps_google_com/directions/google_maps_directions.py

module Contract_google_maps_directions_082fbc13 {

  /* PageView represents an observed directions panel. Navigation and Google's routing are abstract effects, not browser implementations. */
  datatype Request = Request(reqPage: int, origin: string, destination: string, maxRoutes: int)
  datatype MaybeText = SomeText(textValue: string) | NoText
  datatype MaybeMinutes = SomeMinutes(minuteValue: int) | NoMinutes
  datatype MaybeMiles = SomeMiles(mileValue: real) | NoMiles
  datatype TravelTime = HoursMinutes(timeText: string, hours: nat, minutes: nat) | DayLevel(dayText: string) | OtherTime(otherTimeText: string)
  datatype Distance = Miles(milesText: string, amountMiles: real) | OtherDistance(otherDistanceText: string)
  datatype RouteCard = RouteCard(cardName: string, cardTime: TravelTime, cardDistance: Distance, cardNote: MaybeText)
  datatype PageView = PageView(viewResolvedOrigin: string, viewResolvedDestination: string, viewCards: seq<RouteCard>)
  datatype State = State(pageViews: map<int, PageView>)
  datatype Effect = NoNavigation | DirectionsNavigation(navPage: int, navOrigin: string, navDestination: string, navApi: string, navMode: string)
  datatype DrivingRoute = DrivingRoute(routeRank: int, routeName: string, travelTimeText: string, travelTimeMinutes: MaybeMinutes, totalDistanceText: string, totalDistanceMiles: MaybeMiles, routeNote: MaybeText)
  datatype DirectionsData = DirectionsData(requestedOrigin: string, requestedDestination: string, resolvedOrigin: string, resolvedDestination: string, travelMode: string, routes: seq<DrivingRoute>)
  /* Error variants abstract exceptions; only Success represents a returned Python value. */
  datatype Result = Success(successData: DirectionsData) | InvalidMaxRoutes | LookupError(errorText: string)
  ghost function TimeText(t: TravelTime): string { if t.HoursMinutes? then t.timeText else if t.DayLevel? then t.dayText else t.otherTimeText }
  ghost function ParsedMinutes(t: TravelTime): MaybeMinutes { if t.HoursMinutes? then SomeMinutes(60 * t.hours + t.minutes) else NoMinutes }
  ghost function DistanceText(d: Distance): string { if d.Miles? then d.milesText else d.otherDistanceText }
  ghost function ParsedMiles(d: Distance): MaybeMiles { if d.Miles? then SomeMiles(d.amountMiles) else NoMiles }
  ghost predicate RouteMatches(r: DrivingRoute, c: RouteCard, i: int) {
    r.routeRank == i + 1 && r.routeName == c.cardName &&
    r.travelTimeText == TimeText(c.cardTime) && r.travelTimeMinutes == ParsedMinutes(c.cardTime) &&
    r.totalDistanceText == DistanceText(c.cardDistance) && r.totalDistanceMiles == ParsedMiles(c.cardDistance) &&
    r.routeNote == c.cardNote
  }
  ghost predicate Requires(req: Request, before: State) { req.reqPage in before.pageViews }
  /* Frame inference applies only to modeled page views, including on failure. */
  ghost predicate PageFrame(req: Request, before: State, after: State) {
    before.pageViews.Keys == after.pageViews.Keys &&
    (forall p: int | p in before.pageViews && p in after.pageViews && p != req.reqPage ::
       before.pageViews[p] == after.pageViews[p])
  }
  ghost predicate Successful(req: Request, panel: PageView, data: DirectionsData) {
    data.requestedOrigin == req.origin && data.requestedDestination == req.destination &&
    data.resolvedOrigin == panel.viewResolvedOrigin &&
    data.resolvedDestination == panel.viewResolvedDestination &&
    data.travelMode == "driving" &&
    |data.routes| == (if |panel.viewCards| < req.maxRoutes then |panel.viewCards| else req.maxRoutes) &&
    (forall i: int | 0 <= i < |data.routes| && i < |panel.viewCards| ::
       RouteMatches(data.routes[i], panel.viewCards[i], i))
  }
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effect: Effect) {
    Requires(req, before) && PageFrame(req, before, after) &&
    (if req.maxRoutes <= 0 then
       result.InvalidMaxRoutes? && effect.NoNavigation? && after == before
     else
       ((result.Success? &&
         effect == DirectionsNavigation(req.reqPage, req.origin, req.destination, "1", "driving") &&
         req.reqPage in after.pageViews &&
         Successful(req, after.pageViews[req.reqPage], result.successData)) ||
        (result.LookupError? &&
         (effect.NoNavigation? ||
          effect == DirectionsNavigation(req.reqPage, req.origin, req.destination, "1", "driving")))))
  }
}
