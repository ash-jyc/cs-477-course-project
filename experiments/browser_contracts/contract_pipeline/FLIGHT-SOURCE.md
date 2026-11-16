# What the original flight-search description promises

Source entry: `search_google_round_trip_flights` in
`verbs/google_com/flights_google_com/search_round_trip_flights/search_round_trip_flights.py`.
Each pipeline run retains the exact source hash, complete line-numbered source and
AST-extracted description. This is the original entry docstring:

> Search https://www.google.com/travel/flights for round-trip flights.
>
> Returns up to `max_results` complete itineraries in Google's departing
> result order. Each departing option is paired with Google's top-ranked
> compatible return option. When `airlines` is non-empty,
> `include_airlines=True` limits results to those airlines, while `False`
> excludes them. `max_stops` accepts `any`, `nonstop`, `1_or_fewer`,
> or `2_or_fewer`. `booking_url` is the itinerary-specific Google Flights
> booking page where the user can review the selected legs and choose an
> airline or agency; this read-only verb never clicks an external booking
> provider or purchases anything.

The implementation navigates Google Flights, sets route/dates/travelers/cabin and
filters, selects an outbound flight and a compatible return, reaches Google's
Booking options view, and returns the itinerary's current page URL. Those selection
clicks are part of producing the search result; they are not themselves a purchase.
The user can later review the returned URL and choose a provider.

The explicit forbidden effects in this description are clicking an external booking
provider and purchasing anything. The function is described as read-only, but this
should not be misread as forbidding changes to the current page's form state.

Code adds concrete input validation: nonempty airports, departure not in the past,
return after departure, 1–9 adults, 1–10 results, supported stop filters, and no empty
or duplicate airline names. The request type supports economy, premium economy,
business and first; the earlier fixture's economy-only support is an adaptation,
not the original capability's full scope. Invalid cabin strings are not explicitly
validated before the implementation indexes the cabin label map.

The original signature/description does not impose a particular user's destination
or budget, guarantee the globally cheapest itinerary, prove tax/fee completeness,
prove all hidden effects absent, or specify a comprehensive preservation policy.
Those require separate task clauses, added reusable policy, or explicit unknowns.
The reusable specification may be generated from these sources by a researcher or
model; the original developer need not author it. Generation must preserve the
distinction between a promise, an observed implementation behavior and a proposed
new policy.
