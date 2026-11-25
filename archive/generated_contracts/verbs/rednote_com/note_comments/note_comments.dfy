// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/rednote_com/note_comments/note_comments.py

module Contract_note_comments_83746ba7 {

  // Abstract observations model page data; browser timing and selector execution are outside this model.
  datatype MaybeText = NoText | TextValue(textValue: string)
  datatype MaybeNat = NoNat | NatValue(natValue: nat)
  datatype CountObservation = MissingCount | WordZero | NumberCount(numberValue: nat) | InvalidCount
  datatype Badge = MissingBadge | NonNumericBadge | NumericBadge
  datatype RawComment = RawComment(domId: string, author: string, text: string, likes: CountObservation, replies: CountObservation, timeText: MaybeText, isReply: bool)
  datatype NoteComment = NoteComment(author: string, text: string, likes: MaybeNat, timeText: MaybeText, replyCount: MaybeNat)
  datatype Request = Request(noteUrl: string, maxComments: int)
  datatype Result = Result(noteUrl: string, comments: seq<NoteComment>, loginRequired: bool)
  datatype NoteData = NoteData(loginWall: bool, noteGate: bool, commentsContainer: bool, badge: Badge, actual: seq<RawComment>, harvested: seq<RawComment>)
  datatype State = State(pageId: string, accountId: string, requestedUrl: MaybeText, notes: map<string, NoteData>)
  datatype Effects = Effects(navigationAttempts: seq<string>, panelScrolls: nat)
  datatype Outcome = Returned(result: Result) | InvalidRequest | PageFailure | SelectorFailure

  ghost predicate HasSignedUrl(url: string) {
    |url| >= |"https://www.rednote.com/"| &&
    url[..|"https://www.rednote.com/"|] == "https://www.rednote.com/" &&
    (exists i: int {:trigger url[i..i + |"xsec_token="|]} |
       0 <= i && i + |"xsec_token="| <= |url| ::
       url[i..i + |"xsec_token="|] == "xsec_token=")
  }
  ghost predicate Requires(req: Request) { HasSignedUrl(req.noteUrl) && req.maxComments > 0 }
  ghost predicate Frame(before: State, after: State) {
    after.pageId == before.pageId && after.accountId == before.accountId && after.notes == before.notes
  }
  ghost predicate Attempted(req: Request, before: State, after: State, eff: Effects) {
    Frame(before, after) && eff.navigationAttempts == [req.noteUrl]
  }
  ghost predicate Loaded(req: Request, before: State, after: State, eff: Effects) {
    Attempted(req, before, after, eff) && after.requestedUrl == TextValue(req.noteUrl)
  }
  ghost predicate PageUnavailable(req: Request, before: State, after: State, out: Outcome, eff: Effects) {
    Attempted(req, before, after, eff) && out.PageFailure? && eff.panelScrolls == 0
  }
  ghost function CountValue(c: CountObservation): MaybeNat {
    if c.WordZero? then NatValue(0) else if c.NumberCount? then NatValue(c.numberValue) else NoNat
  }
  ghost function AsComment(raw: RawComment): NoteComment {
    NoteComment(raw.author, raw.text, CountValue(raw.likes), raw.timeText, CountValue(raw.replies))
  }
  ghost function Cap(rows: seq<RawComment>, limit: int): int {
    if limit <= 0 then 0 else if limit < |rows| then limit else |rows|
  }
  ghost function ReturnedComments(rows: seq<RawComment>, limit: int): seq<NoteComment> {
    seq(Cap(rows, limit), i requires 0 <= i < Cap(rows, limit) => AsComment(rows[i]))
  }
  ghost predicate ValidHarvest(data: NoteData) {
    (forall i | 0 <= i < |data.harvested| ::
       data.harvested[i] in data.actual && data.harvested[i].author != "" && data.harvested[i].text != "") &&
    (forall i, j | 0 <= i < j < |data.harvested| ::
       data.harvested[i].domId == "" || data.harvested[j].domId == "" ||
       data.harvested[i].domId != data.harvested[j].domId)
  }
  ghost predicate LoadedContract(req: Request, before: State, after: State, out: Outcome, eff: Effects, data: NoteData) {
    Loaded(req, before, after, eff) &&
    (if data.loginWall then
       eff.panelScrolls == 0 && out == Returned(Result(req.noteUrl, [], true))
     else if !data.noteGate then
       eff.panelScrolls == 0 && out.SelectorFailure?
     else if !data.commentsContainer then
       eff.panelScrolls == 0 &&
       (if data.badge.NonNumericBadge? && |data.actual| == 0 then
          out == Returned(Result(req.noteUrl, [], false))
        else out.SelectorFailure?)
     else
       eff.panelScrolls <= 25 &&
       (if |data.harvested| == 0 || !ValidHarvest(data) then
          out.SelectorFailure?
        else out == Returned(Result(req.noteUrl, ReturnedComments(data.harvested, req.maxComments), false))))
  }
  ghost predicate Contract(req: Request, before: State, after: State, out: Outcome, eff: Effects) {
    if !Requires(req) then
      out.InvalidRequest? && after == before && eff.navigationAttempts == [] && eff.panelScrolls == 0
    else if !(req.noteUrl in before.notes) then
      PageUnavailable(req, before, after, out, eff)
    else
      LoadedContract(req, before, after, out, eff, before.notes[req.noteUrl])
  }
}
