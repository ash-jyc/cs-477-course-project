// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/teams_microsoft_com/teams_microsoft_com__activity_mentions/teams_list_activity_mentions.py

module Contract_teams_list_activity_mentions_b733fb32 {

  datatype EntryKind = Direct | GroupMention | OtherEntry
  datatype Place = Channel(team: string, channel: string) | ChannelOnly(teamOnly: string) | ChatWithYou | OtherLocation(raw: string)
  // Feed text is a trimmed DOM observation; previewWords are its nonempty whitespace-separated words.
  datatype FeedEntry = FeedEntry(entryId: string, position: int, entryKind: EntryKind, avatarName: string, titleText: string, actionStart: int, previewWords: seq<string>, shownTime: string, place: Place)
  datatype FeedPair = FeedPair(allEntries: seq<FeedEntry>, directEntries: seq<FeedEntry>)
  datatype PageSnapshot = PageSnapshot(pageId: int, accountId: string, tabCount: nat, activitySelected: bool, mentionsOn: bool, url: string)
  datatype State = State(page: PageSnapshot, feeds: map<string, FeedPair>)
  datatype Request = Request(pageId: int, accountId: string, maxResults: int)
  datatype Mention = Mention(fromName: string, sourceLabel: string, snippet: string, timestamp: string)
  datatype Result = Result(maxResults: int, mentions: seq<Mention>, totalReturned: int, filterApplied: bool, feedSetSize: int)
  datatype Outcome = Returned(result: Result) | InvalidMax
  datatype ChipState = Missing | Pressed | Unpressed
  datatype Observation = Observation(chip: ChipState, reportedSizes: seq<nat>)
  datatype UiKind = GoToTeams | DismissDialog | SelectActivity | ToggleMentions | ScrollFeed | ReadFeed | ClickEntry | OpenRowMenu | GoToThread | Reply | React | EditEntry | OpenTab | Login | CloseBrowser
  datatype UiEffect = UiEffect(targetPage: int, kind: UiKind)
  ghost function ActionTokens(): seq<string> { [" mentioned ", " reacted ", " replied ", " replied to ", " invited ", " added ", " updated ", " started ", " is calling", " missed ", " sent ", " edited "] }
  ghost predicate HasTokenAt(title: string, pos: int) {
    exists j | 0 <= j < |ActionTokens()| :: pos >= 0 && pos + |ActionTokens()[j]| <= |title| && title[pos..pos + |ActionTokens()[j]|] == ActionTokens()[j]
  }
  ghost predicate ValidActor(e: FeedEntry) {
    (e.actionStart == -1 || (0 < e.actionStart < |e.titleText| && HasTokenAt(e.titleText, e.actionStart))) &&
    (forall i | 0 < i < |e.titleText| :: HasTokenAt(e.titleText, i) ==> (e.actionStart >= 0 && e.actionStart <= i))
  }
  ghost function Actor(e: FeedEntry): string {
    if e.avatarName != "" then e.avatarName else if 0 <= e.actionStart <= |e.titleText| then e.titleText[..e.actionStart] else e.titleText
  }
  ghost function PlaceLabel(p: Place, actor: string): string {
    match p
    case Channel(team, channel) => "Channel: " + team + " > " + channel
    case ChannelOnly(team) => "Channel: " + team
    case ChatWithYou => "Chat: " + (if actor == "" then "(unknown)" else actor)
    case OtherLocation(raw) => raw
  }
  ghost function JoinWords(words: seq<string>): string
    decreases |words|
  {
    if |words| == 0 then "" else if |words| == 1 then words[0] else words[0] + " " + JoinWords(words[1..])
  }
  ghost function MentionOf(e: FeedEntry): Mention {
    Mention(Actor(e), PlaceLabel(e.place, Actor(e)), JoinWords(e.previewWords), e.shownTime)
  }
  ghost predicate ValidFeed(entries: seq<FeedEntry>) {
    (forall i | 0 <= i < |entries| :: entries[i].position == i + 1 && ValidActor(entries[i])) &&
    (forall i, j | 0 <= i < |entries| && 0 <= j < |entries| :: i != j ==> entries[i].entryId != entries[j].entryId)
  }
  ghost predicate ValidFeedPair(pair: FeedPair) {
    ValidFeed(pair.allEntries) && ValidFeed(pair.directEntries) &&
    (forall i | 0 <= i < |pair.directEntries| :: pair.directEntries[i].entryKind == Direct &&
                                                 (exists j | 0 <= j < |pair.allEntries| :: pair.directEntries[i].entryId == pair.allEntries[j].entryId)) &&
    (forall j | 0 <= j < |pair.allEntries| :: pair.allEntries[j].entryKind == Direct ==>
                                                (exists i | 0 <= i < |pair.directEntries| :: pair.allEntries[j].entryId == pair.directEntries[i].entryId))
  }
  ghost function ActiveFeed(pair: FeedPair, applied: bool): seq<FeedEntry> {
    if applied then pair.directEntries else pair.allEntries
  }
  ghost function Cap(n: int, length: int): int { if n < length then n else length }
  ghost predicate StartsWith(value: string, prefix: string) { |value| >= |prefix| && value[..|prefix|] == prefix }
  ghost predicate TeamsUrl(value: string) {
    StartsWith(value, "https://teams.microsoft.com/") || StartsWith(value, "https://teams.cloud.microsoft/")
  }
  ghost predicate MaxObserved(sizes: seq<nat>, answer: int) {
    (|sizes| == 0 && answer == 0) ||
    (|sizes| > 0 && (forall i | 0 <= i < |sizes| :: sizes[i] <= answer) &&
     (exists i | 0 <= i < |sizes| :: sizes[i] == answer))
  }
  ghost predicate Requires(req: Request, before: State) {
    req.pageId == before.page.pageId && req.accountId == before.page.accountId &&
    req.accountId in before.feeds && ValidFeedPair(before.feeds[req.accountId])
  }
  ghost predicate Frame(req: Request, before: State, after: State) {
    after.feeds == before.feeds && after.page.pageId == req.pageId &&
    after.page.accountId == req.accountId && after.page.tabCount == before.page.tabCount
  }
  ghost predicate AllowedEffects(req: Request, effects: seq<UiEffect>) {
    forall i | 0 <= i < |effects| :: effects[i].targetPage == req.pageId &&
                                     effects[i].kind in {GoToTeams, DismissDialog, SelectActivity, ToggleMentions, ScrollFeed, ReadFeed}
  }
  ghost predicate UiTransition(before: State, obs: Observation, effects: seq<UiEffect>) {
    (before.page.activitySelected || (exists i | 0 <= i < |effects| :: effects[i].kind == SelectActivity)) &&
    (TeamsUrl(before.page.url) || (exists i | 0 <= i < |effects| :: effects[i].kind == GoToTeams)) &&
    ((obs.chip == Unpressed) <==> (exists i | 0 <= i < |effects| :: effects[i].kind == ToggleMentions)) &&
    (forall i, j | 0 <= i < |effects| && 0 <= j < |effects| ::
       effects[i].kind == ToggleMentions && effects[j].kind == ToggleMentions ==> i == j)
  }
  ghost predicate Successful(req: Request, before: State, after: State, obs: Observation, effects: seq<UiEffect>, result: Result)
    requires req.accountId in before.feeds
  {
    UiTransition(before, obs, effects) && after.page.activitySelected && TeamsUrl(after.page.url) &&
    result.filterApplied == (obs.chip != Missing) && after.page.mentionsOn == result.filterApplied &&
    result.maxResults == req.maxResults && result.totalReturned == |result.mentions| &&
    |result.mentions| == Cap(req.maxResults, |ActiveFeed(before.feeds[req.accountId], result.filterApplied)|) &&
    (forall i | 0 <= i < |result.mentions| && i < |ActiveFeed(before.feeds[req.accountId], result.filterApplied)| ::
       result.mentions[i] == MentionOf(ActiveFeed(before.feeds[req.accountId], result.filterApplied)[i])) &&
    MaxObserved(obs.reportedSizes, result.feedSetSize) &&
    result.feedSetSize == |ActiveFeed(before.feeds[req.accountId], result.filterApplied)|
  }
  // The feed and effects are abstract domain observations, not a browser implementation.
  // Teams navigation and dialog dismissal are setup effects permitted by the description.
  ghost predicate Contract(req: Request, before: State, after: State, obs: Observation, effects: seq<UiEffect>, outcome: Outcome) {
    Requires(req, before) && Frame(req, before, after) && AllowedEffects(req, effects) &&
    (if req.maxResults <= 0 then outcome.InvalidMax? && after == before && |effects| == 0
     else outcome.Returned? && Successful(req, before, after, obs, effects, outcome.result))
  }
}
