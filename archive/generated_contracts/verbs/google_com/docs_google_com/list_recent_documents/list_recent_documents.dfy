// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/docs_google_com/list_recent_documents/list_recent_documents.py

module Contract_list_recent_documents_f9c67f1b {

  // Abstract recentDocs is the complete, display-ordered set of distinct document tiles.
  // Browser scrolling and DOM extraction are implementation details, not modeled operations.
  datatype Request = Request(maxResults: int)
  datatype Result = Listed(documents: seq<string>, totalReturned: nat, truncated: bool) | AuthenticationRequiredError
  datatype Document = Document(title: string, content: string, starred: bool, sharedWith: set<string>)
  datatype Tile = Tile(docId: string, name: string, ariaLabel: string)
  datatype State = State(profileId: string, accountId: string, currentUrl: string, homeAccountControlVisible: bool, recentDocs: seq<Tile>, otherLabels: seq<string>, documents: map<string, Document>)
  datatype DocumentAction = DocumentAction(docId: string, operation: string)
  datatype Effect = Effect(profileId: string, navigations: seq<string>, documentActions: seq<DocumentAction>, aiCalls: nat)
  ghost function DefaultRequest(): Request { Request(50) }
  ghost predicate EndsWith(labelText: string, suffixText: string) {
    |labelText| >= |suffixText| && labelText[|labelText| - |suffixText|..] == suffixText
  }
  ghost predicate WellFormed(s: State) {
    (forall i | 0 <= i < |s.recentDocs| ::
       s.recentDocs[i].docId in s.documents &&
       s.recentDocs[i].ariaLabel == s.recentDocs[i].name + " Google Docs") &&
    (forall i, j | 0 <= i < |s.recentDocs| && 0 <= j < |s.recentDocs| && i < j ::
       s.recentDocs[i].docId != s.recentDocs[j].docId) &&
    (forall i | 0 <= i < |s.otherLabels| :: !EndsWith(s.otherLabels[i], " Google Docs"))
  }
  ghost predicate Requires(req: Request, before: State) {
    req.maxResults >= 1 && WellFormed(before)
  }
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effects: Effect) {
    Requires(req, before) &&
    after.profileId == before.profileId && after.accountId == before.accountId &&
    effects.profileId == before.profileId &&
    "https://docs.google.com/document/u/0/" in effects.navigations &&
    after.currentUrl == "https://docs.google.com/document/u/0/" &&
    after.documents == before.documents && effects.documentActions == [] &&
    effects.aiCalls == 0 &&
    (if before.homeAccountControlVisible then
       result.Listed? &&
       |result.documents| == (if req.maxResults < |before.recentDocs| then req.maxResults else |before.recentDocs|) &&
       result.totalReturned == |result.documents| &&
       result.truncated == (|before.recentDocs| > req.maxResults) &&
       (forall i | 0 <= i < |result.documents| && i < |before.recentDocs| ::
          result.documents[i] == before.recentDocs[i].name)
     else result.AuthenticationRequiredError?)
  }
}
