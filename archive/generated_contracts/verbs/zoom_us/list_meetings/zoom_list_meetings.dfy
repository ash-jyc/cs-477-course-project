// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/zoom_us/list_meetings/zoom_list_meetings.py
include "../../../src/webverb_mcp/verb_support/zoom.dfy"
module Contract_zoom_list_meetings_0f525741 {
  import D0 = Contract_zoom_4eed796e
  // The wrapper delegates to D0. State and effects model portal outcomes, not browser steps.
  datatype Request = Request(pageNumber: int)

  ghost predicate Requires(req: Request) {
    D0.list_meetings_Requires(req.pageNumber)
  }

  // A missing page in the modeled authenticated portal listing must raise.
  // Treating listPages membership as page availability is an inference.
  ghost predicate UnavailablePageRaises(
    req: Request, before: D0.ZoomState, out: D0.ListOutcome
  ) {
    before.authenticated && req.pageNumber !in before.listPages
    ==> out.ListRejected?
  }

  // D0 supplies the row, count, date-range, read-only, and effect semantics.
  // A returned ListData is the successful listing; ListLogin and ListRejected
  // are distinct non-success outcomes.
  ghost predicate Contract(
    req: Request, before: D0.ZoomState, after: D0.ZoomState,
    out: D0.ListOutcome, effects: seq<D0.ZoomEffect>
  ) {
    Requires(req)
    && D0.list_meetings(req.pageNumber, before, after, out, effects)
    && UnavailablePageRaises(req, before, out)
  }
}
