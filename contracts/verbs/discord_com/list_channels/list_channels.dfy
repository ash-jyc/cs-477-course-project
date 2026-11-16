// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/discord_com/list_channels/list_channels.py

module Contract_list_channels_f46e33e6 {

  // Abstract guild data represents the account-visible sidebar after categories are expanded.
  // DOM extraction and browser timing are outside this state model.
  datatype MaybeText = Absent | Text(textValue: string)
  datatype Request = Request(requestedGuild: string, requestedLimit: int)
  datatype ChannelRow = ChannelRow(rowId: string, rowName: string, rowKind: MaybeText, rowUnread: bool)
  datatype Channel = Channel(resultId: string, resultName: string, resultKind: MaybeText, resultUrl: string, resultUnread: bool)
  datatype GuildView = GuildView(rows: seq<ChannelRow>, collapsed: set<string>, header: MaybeText, railRendered: bool)
  datatype State = State(accountId: string, pageUrl: string, guilds: map<string, GuildView>, loginWall: bool, sentPosts: seq<string>, voiceJoins: seq<string>, messageOpens: seq<string>)
  datatype Effect = Effect(navigatedTo: MaybeText, expandedCategories: set<string>, harvestedRail: bool)
  datatype ListResult = ListResult(returnedGuild: string, serverName: MaybeText, channels: seq<Channel>, totalReturned: int, loginRequired: bool)
  datatype Outcome = Listed(response: ListResult) | InvalidGuildId | GuildNotAccessible(inaccessibleUrl: string) | RailMissing(missingRailUrl: string) | EmptyRailUnhydrated(emptyRailUrl: string) | ChannelNamesMissing(namesErrorUrl: string)

  ghost function GuildUrl(req: Request): string { "https://discord.com/channels/" + req.requestedGuild }
  ghost function ChannelUrl(req: Request, id: string): string { GuildUrl(req) + "/" + id }
  ghost function Limit(req: Request): int { if req.requestedLimit < 1 then 1 else req.requestedLimit }
  ghost function Prefix(xs: seq<ChannelRow>, n: int): seq<ChannelRow>
    requires n >= 0
  { if |xs| <= n then xs else xs[..n] }
  ghost function OutputChannels(req: Request, view: GuildView): seq<Channel> {
    var rs := Prefix(view.rows, Limit(req));
    seq(|rs|, i requires 0 <= i < |rs| => Channel(rs[i].rowId, rs[i].rowName, rs[i].rowKind, ChannelUrl(req, rs[i].rowId), rs[i].rowUnread))
  }
  ghost predicate HasNamedChannel(xs: seq<Channel>) {
    exists i | 0 <= i < |xs| :: xs[i].resultName != ""
  }
  ghost predicate Requires(req: Request, before: State) { req.requestedGuild != "" }
  ghost predicate Collecting(req: Request, before: State, after: State) {
    Requires(req, before) && !after.loginWall &&
    req.requestedGuild in before.guilds && before.guilds[req.requestedGuild].railRendered
  }
  // The frame applies to success and every error. Category expansion persists.
  ghost predicate Frame(req: Request, before: State, after: State, fx: Effect) {
    after.accountId == before.accountId &&
    after.sentPosts == before.sentPosts &&
    after.voiceJoins == before.voiceJoins &&
    after.messageOpens == before.messageOpens &&
    after.guilds.Keys == before.guilds.Keys &&
    (forall gid | gid in before.guilds ::
       (if gid == req.requestedGuild then
          fx.expandedCategories <= before.guilds[gid].collapsed &&
          after.guilds[gid] == GuildView(before.guilds[gid].rows, before.guilds[gid].collapsed - fx.expandedCategories, before.guilds[gid].header, before.guilds[gid].railRendered)
        else after.guilds[gid] == before.guilds[gid])) &&
    (req.requestedGuild in before.guilds || fx.expandedCategories == {})
  }
  ghost predicate Contract(req: Request, before: State, after: State, outcome: Outcome, fx: Effect) {
    Frame(req, before, after, fx) &&
    (if !Requires(req, before) then
       outcome == InvalidGuildId && fx.navigatedTo == Absent &&
       fx.expandedCategories == {} && !fx.harvestedRail &&
       after.pageUrl == before.pageUrl && after.loginWall == before.loginWall
     else
       fx.navigatedTo == Text(GuildUrl(req)) &&
       (if Collecting(req, before, after) then
          fx.expandedCategories == before.guilds[req.requestedGuild].collapsed && fx.harvestedRail
        else fx.expandedCategories == {} && !fx.harvestedRail) &&
       (if after.loginWall then
          outcome == Listed(ListResult(req.requestedGuild, Absent, [], 0, true))
        else if req.requestedGuild !in before.guilds then
          outcome == GuildNotAccessible(after.pageUrl)
        else if !before.guilds[req.requestedGuild].railRendered then
          outcome == RailMissing(after.pageUrl)
        else if |before.guilds[req.requestedGuild].rows| == 0 && before.guilds[req.requestedGuild].header.Absent? then
          outcome == EmptyRailUnhydrated(after.pageUrl)
        else if |before.guilds[req.requestedGuild].rows| > 0 && !HasNamedChannel(OutputChannels(req, before.guilds[req.requestedGuild])) then
          outcome == ChannelNamesMissing(after.pageUrl)
        else
          outcome == Listed(ListResult(req.requestedGuild, before.guilds[req.requestedGuild].header, OutputChannels(req, before.guilds[req.requestedGuild]), |OutputChannels(req, before.guilds[req.requestedGuild])|, false))))
  }
}
