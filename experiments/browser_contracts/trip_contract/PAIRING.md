# Source-inspected pairing assessment

Exact source identities are in `provenance.json`. Remote sources were read through
GitHub at pinned revisions; no MCP candidate was installed or run against a vendor.
GitHub identifies the Amadeus candidate as MIT-licensed and the Maps candidate as
Apache-2.0. Source identifiers/hashes are pinned separately; service terms and
API access are not implied by those source licenses.

| Capability | Existing WebVerb | MCP candidate | Decision |
| --- | --- | --- | --- |
| Round-trip flight search | Google Flights typed origin/destination/dates/adults; paired outbound/return; price/currency | Amadeus `search_flight_offers`, with optional returnDate, cabin, currency and maxPrice | Common search semantics plausible; inventory, offer IDs and fare coverage differ. Fixture only in this cohort. |
| Places | Maps query + near bias; multiple cards and place URLs | Maps `find_place` returns first match; `place_nearby` requires coordinates/radius/type, then details | Not directly equivalent. Geocoding/composition and result-field adaptation required before vendor pairing. |
| Driving routes | Maps driving-only, up to max_routes, resolved endpoints and parsed distance/time | Maps `get_directions` supports modes but returns first route with textual distance/duration | Restrict to driving and one route in a future common subset; validate endpoint identity and units. |

Credentials are absent in the current environment. Amadeus source reads
`AMADEUS_API_KEY`/`AMADEUS_API_SECRET`, contrary to the README's client-ID/secret
names. Maps requires `GOOGLE_MAPS_API_KEY`. Never infer execution readiness from a
README alone. Availability/licensing/service costs and terms need review before
vendor trials; no live third-party requests are part of this cohort.

Source/document conflict: the directions parameter description says non-mile
numeric distance becomes None, but the implementation converts feet/km/meters to
miles. The pilot avoids this conflict by using integer-minute route estimates;
it does not claim validation of that upstream distance behavior.

The authored fixture adopts a *subset* of WebVerb inputs and adds stable synthetic
IDs, explicit service identities, integer cents, and typed result references. It
has a real stdio MCP wrapper and a browser form over the same application. This
validates two-layer specification/checking infrastructure; it does not establish
transfer between the two inspected third-party implementations. Existing-provider
search and result normalization remain follow-up work in issue #28.
