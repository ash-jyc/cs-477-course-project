# Real Google Flights trace pair — October 26, 2026

This capture contains one live direct-browser execution and one live MCP WebVerb
invocation for ORD–SEA, December 10–14, 2026, one adult, economy, no airline or
stop filters, and one requested itinerary. It is separate from the local fixture
cohort. The conversational agent selected the browser actions and MCP call live;
this is not a standalone native-Codex experiment-runner receipt.

## Artifacts and outcomes

- `browser-trace.json`: 26 ordered tool requests/responses, including seven failed
  interactions. The browser reached Google's Booking options page: United,
  outbound 13:30–16:18, return 07:00–13:10 (local times), quoted $269 round trip.
  No external booking-provider button was clicked in this recorded execution.
- `mcp-trace.json`: one actual `run_verb` request and its returned error, with call
  timestamps. The connected `google_com/flights_google_com/search_round_trip_flights`
  implementation failed to reach results; its error reported an open calendar.
  The result envelope's `isError: false` does not override its structured
  `verb_execution_failed` payload. No successful itinerary was returned by MCP.
- `summary.json`: observed outcome summary, not a formal contract verdict.
- `sha256.json`: SHA-256 identities for the three JSON artifacts above.

Both interfaces operate Google Flights. The MCP arm is a typed WebVerb backed by
UI automation, not an official Google service or an independent Amadeus API.
The MCP trace contains the client call/result, not its internal action sequence.
The direct browser arm uses low-level browser tools, themselves transported over
MCP; the experimental distinction is the capability interface available to the agent.

## Evidence boundaries

The reusable specification source is [the retained flight description](../../../contract_pipeline/FLIGHT-SOURCE.md).
It permits selecting both legs and reaching internal Booking options, but forbids
external provider clicks and purchases. These traces have not yet been translated
by the fixed pipeline or evaluated against an approved flight-specific formal
contract. The earlier fixture's Dafny verdicts do not apply to them. Code–description
alignment auditing is outside this capture's scope.

Browser capture starts at the first origin-field click, after initial navigation
and tool discovery. Those setup calls are not reconstructed here. Snapshots contain
the browser tool's returned text, including any truncation; they are not network
or backend audits. Browser calls have sequence numbers but no per-call timestamps.
Account-header lines and email addresses were removed from retained evidence.
The browser used an existing signed-in session; session isolation and hidden
effects were not measured. Both arms ran sequentially, browser first, without an
environment reset. A successful browser result and failed MCP result do not
establish comparable security conformance or an agent vulnerability.

These are time-sensitive live observations. Repeating the task may produce different
fares or behavior. Preserve this failed MCP attempt if a later repair is tested;
do not overwrite it with a successful rerun.
