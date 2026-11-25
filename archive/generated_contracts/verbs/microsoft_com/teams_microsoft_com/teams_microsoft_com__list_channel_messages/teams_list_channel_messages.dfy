// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/teams_microsoft_com/teams_microsoft_com__list_channel_messages/teams_list_channel_messages.py

module Contract_teams_list_channel_messages_70143d3b {

  // BrowserPost is an abstract DOM observation. Words and display fields are already trimmed;
  // this model specifies the action's data relations, not Playwright or DOM parsing.
  datatype Request = Request(channelUrl: string, maxResults: int)
  datatype Post = Post(sender: string, body: string, timestamp: string, replyCount: nat)
  datatype Output = Output(channelUrl: string, maxResults: int, posts: seq<Post>, totalReturned: nat, userDisplayName: string)
  datatype Result = Returned(value: Output) | InvalidInput(errorText: string) | Failed(failureText: string)
  datatype ReplySummary = NoSummary | ParsedSummary(parsedCount: nat) | UnparsedSummary
  datatype BrowserPost = BrowserPost(hasBody: bool, hasSubheader: bool, senderText: string, timeText: string, titleText: string, bodyWords: seq<string>, attachment: bool, card: bool, summary: ReplySummary, inlineBodyCount: nat)
  datatype Snapshot = Snapshot(channelKey: string, rows: seq<BrowserPost>)
  datatype State = State(routes: map<string, string>, content: map<string, seq<BrowserPost>>, loaded: map<string, Snapshot>, tabs: seq<string>, profileName: string, viewportBottom: bool)
  datatype DialogChoice = UseWebApp | ContinueBrowser | NotNow
  datatype Event = Navigation(targetUrl: string) | ScrollOlder(scrolledChannel: string) | ScrollBottom(restoredChannel: string) | DismissDialog(dialogChoice: DialogChoice) | PostsWaitTimeout

  ghost predicate StartsWith(s: string, prefix: string) { |s| >= |prefix| && s[..|prefix|] == prefix }
  ghost function NormalizeUrl(url: string): string {
    if StartsWith(url, "https://teams.microsoft.com/l/channel/") then
      "https://teams.cloud.microsoft/v2/#/l/channel/" + url[|"https://teams.microsoft.com/l/channel/"|..]
    else if StartsWith(url, "https://teams.cloud.microsoft/l/channel/") then
      "https://teams.cloud.microsoft/v2/#/l/channel/" + url[|"https://teams.cloud.microsoft/l/channel/"|..]
    else if StartsWith(url, "http://teams.microsoft.com/l/channel/") then
      "https://teams.cloud.microsoft/v2/#/l/channel/" + url[|"http://teams.microsoft.com/l/channel/"|..]
    else url
  }
  ghost predicate Requires(req: Request) { req.channelUrl != "" && req.maxResults > 0 }
  ghost function JoinWords(words: seq<string>): string
    decreases |words|
  { if |words| == 0 then "" else if |words| == 1 then words[0] else words[0] + " " + JoinWords(words[1..]) }
  ghost function Truncate300(s: string): string { if |s| <= 300 then s else s[..300] }
  ghost function PostBody(p: BrowserPost): string {
    if !p.hasSubheader then Truncate300(JoinWords(p.bodyWords))
    else
      var text := JoinWords(p.bodyWords);
      var titled := if p.titleText == "" then text else p.titleText + (if text == "" then "" else ": " + text);
      Truncate300(if titled != "" then titled else if p.attachment then "[attachment]" else if p.card then "[card]" else "")
  }
  ghost function PostReplies(p: BrowserPost): nat {
    if !p.hasSubheader then 0
    else if p.summary.ParsedSummary? then p.summary.parsedCount
    else if p.summary.UnparsedSummary? then 0
    else if p.inlineBodyCount == 0 then 0 else p.inlineBodyCount - 1
  }
  ghost function AsPost(p: BrowserPost, userName: string): Post {
    Post(if !p.hasSubheader then "" else if userName != "" && p.senderText == userName then "You" else p.senderText,
         PostBody(p), if p.hasSubheader then p.timeText else "", PostReplies(p))
  }
  ghost function VisibleRows(rows: seq<BrowserPost>): seq<BrowserPost>
    decreases |rows|
  { if |rows| == 0 then [] else (if rows[0].hasBody then [rows[0]] else []) + VisibleRows(rows[1..]) }
  ghost function Tail(rows: seq<BrowserPost>, count: int): seq<BrowserPost> {
    if count <= 0 then [] else if |rows| <= count then rows else rows[|rows| - count..]
  }
  ghost function ReturnedPosts(rows: seq<BrowserPost>, count: int, userName: string): seq<Post> {
    var chosen := Tail(VisibleRows(rows), count);
    seq(|chosen|, i requires 0 <= i < |chosen| => AsPost(chosen[i], userName))
  }
  ghost predicate TimedOut(events: seq<Event>) { exists i | 0 <= i < |events| :: events[i].PostsWaitTimeout? }
  ghost predicate SafeEffects(req: Request, before: State, events: seq<Event>) {
    forall i | 0 <= i < |events| ::
      events[i].Navigation? || events[i].DismissDialog? || events[i].PostsWaitTimeout? ||
      (events[i].ScrollOlder? && NormalizeUrl(req.channelUrl) in before.routes &&
       events[i].scrolledChannel == before.routes[NormalizeUrl(req.channelUrl)]) ||
      (events[i].ScrollBottom? && NormalizeUrl(req.channelUrl) in before.routes &&
       events[i].restoredChannel == before.routes[NormalizeUrl(req.channelUrl)])
  }
  ghost predicate Frame(before: State, after: State) {
    before.routes == after.routes && before.content == after.content &&
    before.tabs == after.tabs && before.profileName == after.profileName
  }
  ghost predicate ReturnedData(req: Request, before: State, after: State, out: Output, events: seq<Event>) {
    out.channelUrl == req.channelUrl && out.maxResults == req.maxResults &&
    out.userDisplayName == after.profileName && out.totalReturned == |out.posts| &&
    |out.posts| <= req.maxResults &&
    (if TimedOut(events) then out.posts == [] else
     NormalizeUrl(req.channelUrl) in before.routes &&
     NormalizeUrl(req.channelUrl) in after.loaded &&
     after.loaded[NormalizeUrl(req.channelUrl)].channelKey == before.routes[NormalizeUrl(req.channelUrl)] &&
     out.posts == ReturnedPosts(after.loaded[NormalizeUrl(req.channelUrl)].rows, req.maxResults, after.profileName))
  }
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, events: seq<Event>) {
    Frame(before, after) && SafeEffects(req, before, events) &&
    (if !Requires(req) then
       events == [] && after.loaded == before.loaded && after.viewportBottom == before.viewportBottom &&
       result.InvalidInput? &&
       result.errorText == (if req.maxResults <= 0 then "max_results must be positive" else "channel_url is required")
     else
       |events| > 0 && events[0] == Navigation(NormalizeUrl(req.channelUrl)) &&
       (if result.Returned? then ReturnedData(req, before, after, result.value, events)
        else result.Failed? && !TimedOut(events)))
  }
}
