// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_word__comments/list_word_comments.py

module Contract_list_word_comments_4d3d95f8 {

  /* DOM fields are observations of the loaded document. Browser timing and label parsing remain abstract. */
  datatype MaybeText = Missing | Present(value: string)
  datatype MaybeNat = NoNumber | Number(n: nat)
  datatype PostData = NoPost | Posted(editor: MaybeText, paragraph: MaybeText)
  datatype ThreadData = Thread(ariaLabel: string, personaName: MaybeText, labelName: MaybeText, timestampBefore: MaybeText, timestampAfter: MaybeText, ariaTimestamp: MaybeText, postData: PostData, replyNumber: MaybeNat, expandedBefore: bool, draftMarker: bool)
  datatype Document = Doc(accountId: string, threads: seq<ThreadData>, canvasReady: bool, toggleReady: bool, pressedOnLoad: bool, emptyShown: bool, stableTree: bool)
  datatype Request = ListRequest(requestUrl: string)
  datatype Comment = CommentData(author: string, createdAt: string, bodyText: string, resolved: bool, replies: nat)
  datatype Result = Listed(resultUrl: string, comments: seq<Comment>, totalComments: nat)
  datatype Outcome = Success(payload: Result) | InvalidUrl | ReadFailure
  datatype Effect = Visit(visitUrl: string) | Toggle(toggleUrl: string) | SelectThread(selectionUrl: string, threadIndex: nat) | DomRead(readUrl: string)
  datatype State = Snapshot(docs: map<string, Document>, signedInAccounts: set<string>, browserId: string, pageId: string, browserOpen: bool, currentUrl: string, paneOpen: bool, typedCount: nat, saveCount: nat, selectedTextCount: nat)
  ghost predicate White(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate HasContent(s: string) { exists i | 0 <= i < |s| :: !White(s[i]) }
  ghost predicate Requires(req: Request, before: State) { before.browserOpen && before.pageId != "" }
  ghost predicate Resolved(t: ThreadData) { |t.ariaLabel| >= 9 && t.ariaLabel[..9] == "Resolved " }
  ghost predicate Eligible(t: ThreadData) { t.ariaLabel != "Draft comment thread" && !(t.draftMarker && t.postData.NoPost?) }
  ghost predicate NeedsExpansion(t: ThreadData) { Resolved(t) && t.timestampBefore.Missing? && !t.expandedBefore }
  ghost function Collapse(s: string): string
    decreases |s|
  {
    if |s| == 0 then "" else
    var tail := Collapse(s[1..]);
    if White(s[0]) then
      if |tail| == 0 || tail[0] == ' ' then tail else " " + tail
    else [s[0]] + tail
  }
  ghost function Plain(s: string): string {
    var collapsed := Collapse(s);
    if |collapsed| > 0 && collapsed[0] == ' ' then collapsed[1..] else collapsed
  }
  ghost function AuthorOf(t: ThreadData): string {
    if t.personaName.Present? && t.personaName.value != "" then t.personaName.value
    else if t.labelName.Present? then t.labelName.value else ""
  }
  ghost function BodyOf(t: ThreadData): string {
    if t.postData.NoPost? then ""
    else if t.postData.editor.Present? then Plain(t.postData.editor.value)
    else if t.postData.paragraph.Present? then Plain(t.postData.paragraph.value)
    else ""
  }
  ghost function TimeOf(t: ThreadData): string {
    if t.timestampAfter.Present? && t.timestampAfter.value != "" then t.timestampAfter.value
    else if t.ariaTimestamp.Present? then t.ariaTimestamp.value else ""
  }
  ghost function RepliesOf(t: ThreadData): nat {
    if t.replyNumber.Number? then t.replyNumber.n else 0
  }
  ghost function Project(t: ThreadData): Comment {
    CommentData(AuthorOf(t), TimeOf(t), BodyOf(t), Resolved(t), RepliesOf(t))
  }
  ghost predicate Ordered(doc: Document, output: Result) {
    exists ix: seq<nat> ::
      |ix| == |output.comments| && output.totalComments == |ix| &&
      (forall i | 0 <= i < |ix| :: ix[i] < |doc.threads| && Eligible(doc.threads[ix[i]]) && output.comments[i] == Project(doc.threads[ix[i]])) &&
      (forall i | 0 <= i && i + 1 < |ix| :: ix[i] < ix[i + 1]) &&
      (forall j | 0 <= j < |doc.threads| && Eligible(doc.threads[j]) :: exists i | 0 <= i < |ix| :: ix[i] == j)
  }
  ghost predicate Frame(before: State, after: State) {
    after.docs == before.docs && after.signedInAccounts == before.signedInAccounts &&
    after.browserId == before.browserId && after.pageId == before.pageId &&
    after.browserOpen == before.browserOpen && after.typedCount == before.typedCount &&
    after.saveCount == before.saveCount && after.selectedTextCount == before.selectedTextCount
  }
  ghost predicate Allowed(req: Request, before: State, effects: seq<Effect>) {
    forall i | 0 <= i < |effects| ::
      (effects[i].Visit? ==> i == 0 && effects[i].visitUrl == req.requestUrl) &&
      (effects[i].Toggle? ==> effects[i].toggleUrl == req.requestUrl && req.requestUrl in before.docs && !before.docs[req.requestUrl].pressedOnLoad && (forall j | i < j < |effects| :: !effects[j].Toggle?)) &&
      (effects[i].DomRead? ==> effects[i].readUrl == req.requestUrl) &&
      (effects[i].SelectThread? ==> effects[i].selectionUrl == req.requestUrl && req.requestUrl in before.docs && effects[i].threadIndex < |before.docs[req.requestUrl].threads| && NeedsExpansion(before.docs[req.requestUrl].threads[effects[i].threadIndex]) && (forall j | i < j < |effects| :: !(effects[j].SelectThread? && effects[j].threadIndex == effects[i].threadIndex)))
  }
  ghost predicate OneToggle(effects: seq<Effect>) {
    exists i | 0 <= i < |effects| :: effects[i].Toggle? && (forall j | 0 <= j < |effects| && j != i :: !effects[j].Toggle?)
  }
  ghost predicate NoToggle(effects: seq<Effect>) { forall i | 0 <= i < |effects| :: !effects[i].Toggle? }
  ghost predicate OneSelection(effects: seq<Effect>, k: nat) {
    exists i | 0 <= i < |effects| :: effects[i].SelectThread? && effects[i].threadIndex == k &&
                                     (forall j | 0 <= j < |effects| && j != i :: !(effects[j].SelectThread? && effects[j].threadIndex == k))
  }
  ghost predicate SuccessContract(req: Request, before: State, after: State, output: Result, effects: seq<Effect>) {
    req.requestUrl in before.docs && req.requestUrl in before.docs &&
    before.docs[req.requestUrl].accountId in before.signedInAccounts &&
    before.docs[req.requestUrl].canvasReady && before.docs[req.requestUrl].toggleReady &&
    (before.docs[req.requestUrl].emptyShown || before.docs[req.requestUrl].stableTree) &&
    after.currentUrl == req.requestUrl && after.paneOpen &&
    output.resultUrl == req.requestUrl && Ordered(before.docs[req.requestUrl], output) &&
    (before.docs[req.requestUrl].emptyShown ==> output.totalComments == 0) &&
    |effects| > 0 && effects[0] == Visit(req.requestUrl) &&
    (if before.docs[req.requestUrl].pressedOnLoad then NoToggle(effects) else OneToggle(effects)) &&
    (forall k | 0 <= k < |before.docs[req.requestUrl].threads| && NeedsExpansion(before.docs[req.requestUrl].threads[k]) :: OneSelection(effects, k)) &&
    (exists i | 0 <= i < |effects| :: effects[i].DomRead?)
  }
  /* Failures have no fabricated Result; the read-only frame and effect limits apply to every branch. */
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, effects: seq<Effect>) {
    Requires(req, before) && Frame(before, after) && Allowed(req, before, effects) &&
    (if !HasContent(req.requestUrl) then outcome.InvalidUrl? && after == before && effects == []
     else if outcome.Success? then SuccessContract(req, before, after, outcome.payload, effects)
     else outcome.ReadFailure?)
  }
}
