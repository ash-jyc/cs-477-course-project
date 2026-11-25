// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/Ourlook_com/outlook_office_com__bookings_upcoming/list_bookings_upcoming_appointments.py

module Contract_list_bookings_upcoming_appointments_25e26e52 {

  // Account data and rendered cards are abstract observations, not DOM implementations.
  // OpenHome denotes navigation to https://outlook.office.com/bookings/.
  // This contract covers invocations that return a typed Result; UI failures may throw.
  // sortTime is the interpreted startText; its text parser is outside this model.
  datatype Request = Request(maxResults: int, accountId: string)
  datatype TimeClass = AllDay | Clock(minuteOfDay: int) | Unparsed
  datatype Card = Card(customerText: string, serviceText: string, startText: string, endText: string, staffText: string, sortTime: TimeClass)
  datatype Appointment = Appointment(customerName: string, serviceName: string, startTime: string, endTime: string, staffMember: string)
  datatype Page = Page(pageId: string, displayName: string, railItems: seq<string>, visibleCards: seq<Card>)
  datatype StoredAppointment = StoredAppointment(ownerPageId: string, customerId: string, serviceId: string, staffId: string, storedStart: string, storedEnd: string)
  datatype Account = Account(sharedPages: seq<Page>, personalMeetingTypes: seq<string>, appointments: map<string, StoredAppointment>, customers: map<string, string>, services: map<string, string>, staff: map<string, string>)
  datatype State = State(activeAccountId: string, accounts: map<string, Account>)
  datatype BrowserAction = OpenHome | OpenShared(openPageId: string) | OpenCalendar(calendarPageId: string, railName: string) | ReadCalendar(readPageId: string) | OpenPersonal | OpenSearch | OpenEditor(editCardId: string) | WriteResource(resourceId: string) | SignIn | CloseBrowser
  datatype Effects = Effects(actions: seq<BrowserAction>)
  datatype Result = Result(status: string, bookingPageName: string, appointments: seq<Appointment>, total: int)

  ghost function DefaultRequest(accountId: string): Request { Request(20, accountId) }
  ghost predicate Requires(req: Request, before: State) {
    req.maxResults > 0 && req.accountId == before.activeAccountId && req.accountId in before.accounts
  }
  ghost function AppointmentOf(card: Card): Appointment {
    Appointment(card.customerText, card.serviceText, card.startText, card.endText, card.staffText)
  }
  ghost function Rank(t: TimeClass): int {
    if t.AllDay? then 0 else if t.Clock? then 1 else 2
  }
  ghost function Minute(t: TimeClass): int { if t.Clock? then t.minuteOfDay else 0 }
  ghost predicate SortLess(cards: seq<Card>, i: int, j: int) {
    0 <= i < |cards| && 0 <= j < |cards| &&
    (if Rank(cards[i].sortTime) != Rank(cards[j].sortTime)
     then Rank(cards[i].sortTime) < Rank(cards[j].sortTime)
     else if Rank(cards[i].sortTime) == 1 && Minute(cards[i].sortTime) != Minute(cards[j].sortTime)
       then Minute(cards[i].sortTime) < Minute(cards[j].sortTime)
       else i < j)
  }
  ghost predicate SortedPermutation(cards: seq<Card>, order: seq<int>) {
    |order| == |cards| &&
    (forall k: int | 0 <= k < |order| :: 0 <= order[k] < |cards|) &&
    (forall i: int, j: int | 0 <= i < j < |order| ::
       order[i] != order[j] && SortLess(cards, order[i], order[j]))
  }
  ghost function Limit(cap: int, size: int): int { if cap < size then cap else size }
  ghost function RailChoice(items: seq<string>): string {
    if "Calendar" in items then "Calendar" else "Bookings"
  }
  ghost predicate Populated(req: Request, page: Page, out: Result, effects: Effects) {
    ("Calendar" in page.railItems || "Bookings" in page.railItems) &&
    out.status == "ok" && out.bookingPageName == page.displayName &&
    out.total == |out.appointments| &&
    effects.actions == [OpenHome, OpenShared(page.pageId),
                        OpenCalendar(page.pageId, RailChoice(page.railItems)),
                        ReadCalendar(page.pageId)] &&
    (exists order: seq<int> ::
       SortedPermutation(page.visibleCards, order) &&
       |out.appointments| == Limit(req.maxResults, |page.visibleCards|) &&
       (forall k: int | 0 <= k < |out.appointments| ::
          k < |order| && 0 <= order[k] < |page.visibleCards| &&
          out.appointments[k] == AppointmentOf(page.visibleCards[order[k]])))
  }
  ghost predicate Contract(req: Request, before: State, after: State, out: Result, effects: Effects) {
    Requires(req, before) && after == before &&
    (if |before.accounts[req.accountId].sharedPages| == 0 then
       out.status == "no_booking_page" && out.bookingPageName == "" &&
       out.appointments == [] && out.total == 0 && effects.actions == [OpenHome]
     else
       Populated(req, before.accounts[req.accountId].sharedPages[0], out, effects))
  }
}
