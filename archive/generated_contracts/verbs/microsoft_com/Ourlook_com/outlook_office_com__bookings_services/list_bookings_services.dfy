// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/Ourlook_com/outlook_office_com__bookings_services/list_bookings_services.py

module Contract_list_bookings_services_12703c69 {

  // Abstract UI events record the promised path, not Playwright calls or redirects.
  // visibleServices represents rendered rows; extraction fidelity remains an open runtime question.
  datatype Request = Request(maxResults: int)
  datatype RenderedPrice = NoPrice | ShownPrice(priceText: string)
  datatype ServiceView = ServiceView(serviceId: string, visibleName: string, visibleDuration: string, visiblePrice: RenderedPrice, visibleAssignees: seq<string>)
  datatype SharedPage = SharedPage(pageId: string, displayName: string, visibleServices: seq<ServiceView>)
  datatype AccountData = AccountData(sharedPages: seq<SharedPage>, personalMeetingTypes: seq<string>, staff: seq<string>, customers: seq<string>)
  datatype State = State(activeAccount: string, signedIn: bool, browserOpen: bool, activeData: AccountData, otherAccounts: map<string, AccountData>)
  datatype BookingService = BookingService(name: string, duration: string, price: string, defaultAssignees: seq<string>)
  datatype Result = Result(status: string, bookingPageName: string, services: seq<BookingService>, total: int)
  datatype Effect = NavigateTo(url: string) | ObserveBothHomepageHeadings | OpenSharedPage(accountId: string, pageId: string) | ObserveServicesRail(railAccount: string, railPageId: string) | OpenServicesList(listAccount: string, listPageId: string) | ObserveServicesList(rowsAccount: string, rowsPageId: string)

  ghost function DefaultRequest(): Request { Request(100) }

  ghost predicate Requires(r: Request, before: State) {
    r.maxResults > 0 && before.signedIn && before.browserOpen
  }

  ghost function PriceText(p: RenderedPrice): string {
    match p
    case NoPrice => ""
    case ShownPrice(value) => value
  }

  ghost function OutputService(s: ServiceView): BookingService {
    BookingService(s.visibleName, s.visibleDuration, PriceText(s.visiblePrice), s.visibleAssignees)
  }

  ghost function CappedCount(rows: seq<ServiceView>, cap: int): nat {
    if cap <= 0 then 0 else if cap < |rows| then cap else |rows|
  }

  ghost function ProjectFirst(rows: seq<ServiceView>, cap: int): seq<BookingService> {
    seq(CappedCount(rows, cap), i requires 0 <= i < CappedCount(rows, cap) => OutputService(rows[i]))
  }

  ghost predicate NoMutation(before: State, after: State) { after == before }

  ghost predicate HomepageVisit(effects: seq<Effect>) {
    |effects| >= 2 &&
    effects[0] == NavigateTo("https://outlook.office.com/bookings/") &&
    effects[1] == ObserveBothHomepageHeadings
  }

  ghost predicate EmptySharedAbort(before: State, out: Result, effects: seq<Effect>) {
    |before.activeData.sharedPages| == 0 && HomepageVisit(effects) &&
    effects == [NavigateTo("https://outlook.office.com/bookings/"), ObserveBothHomepageHeadings] &&
    out.status == "no_booking_page" && out.bookingPageName == "" &&
    out.services == [] && out.total == 0
  }

  ghost predicate DisplayedFields(r: Request, page: SharedPage, out: Result) {
    out.services == ProjectFirst(page.visibleServices, r.maxResults) &&
    out.total == |out.services|
  }

  ghost predicate PopulatedSharedSuccess(r: Request, before: State, out: Result, effects: seq<Effect>) {
    |before.activeData.sharedPages| > 0 &&
    HomepageVisit(effects) &&
    out.status == "ok" &&
    out.bookingPageName == before.activeData.sharedPages[0].displayName &&
    DisplayedFields(r, before.activeData.sharedPages[0], out) &&
    effects == [NavigateTo("https://outlook.office.com/bookings/"), ObserveBothHomepageHeadings,
                OpenSharedPage(before.activeAccount, before.activeData.sharedPages[0].pageId),
                ObserveServicesRail(before.activeAccount, before.activeData.sharedPages[0].pageId),
                OpenServicesList(before.activeAccount, before.activeData.sharedPages[0].pageId),
                ObserveServicesList(before.activeAccount, before.activeData.sharedPages[0].pageId)]
  }

  // Conditional on Requires and a returned Result; operational exceptions have no typed Result.
  ghost predicate Contract(r: Request, before: State, after: State, out: Result, effects: seq<Effect>) {
    Requires(r, before) && NoMutation(before, after) &&
    (if |before.activeData.sharedPages| == 0
     then EmptySharedAbort(before, out, effects)
     else PopulatedSharedSuccess(r, before, out, effects))
  }
}
