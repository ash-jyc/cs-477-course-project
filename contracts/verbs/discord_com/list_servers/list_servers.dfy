// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/discord_com/list_servers/list_servers.py

module Contract_list_servers_81713c7f {

  // Abstract sidebar rows carry names after accessibility-text status stripping.
  // Browser extraction, scrolling, and CSS behavior are outside this model.
  datatype Status = Quiet | UnreadMessages | Mentions(count: nat) | Notifications(count: nat) | Pings(count: nat)
  datatype SidebarItem = SidebarItem(itemId: string, guildId: string, cleanName: string, status: Status)
  datatype DiscordServer = DiscordServer(guildId: string, name: string, serverUrl: string, hasUnread: bool)
  datatype Request = Request(maxServers: int)
  datatype ErrorKind = SidebarMissing | NoGuildOrAddControl | NamesUnavailable
  datatype Result = Returned(servers: seq<DiscordServer>, totalReturned: nat, loginRequired: bool) | Raised(errorKind: ErrorKind, atUrl: string)
  datatype Effect = Navigate(targetUrl: string) | ScrollRail | ClickServer(clickedGuildId: string) | OpenChannel(openedGuildId: string) | MutateServer(mutatedGuildId: string)
  datatype State = State(accountId: string, guilds: seq<SidebarItem>, observed: seq<SidebarItem>, pageUrl: string, loginWall: bool, navVisible: bool, addServerVisible: bool)

  ghost function Limit(n: int): nat { if n < 1 then 1 else n }
  ghost predicate NumericId(id: string) {
    |id| > 0 && (forall i | 0 <= i < |id| :: '0' <= id[i] && id[i] <= '9')
  }
  ghost predicate IsGuild(row: SidebarItem) {
    NumericId(row.guildId) && row.itemId == "guildsnav___" + row.guildId
  }
  ghost predicate WellFormed(s: State) {
    s.accountId != "" &&
    (forall i | 0 <= i < |s.guilds| :: IsGuild(s.guilds[i])) &&
    (forall i, j | 0 <= i < j < |s.guilds| :: s.guilds[i].guildId != s.guilds[j].guildId)
  }
  ghost predicate ObservedBelongs(s: State) {
    forall i | 0 <= i < |s.observed| ::
      IsGuild(s.observed[i]) &&
      (exists j | 0 <= j < |s.guilds| :: s.observed[i] == s.guilds[j])
  }
  ghost predicate HasNamed(rows: seq<SidebarItem>) {
    exists i | 0 <= i < |rows| :: rows[i].cleanName != ""
  }
  ghost function Wanted(req: Request, s: State): nat {
    if Limit(req.maxServers) < |s.guilds| then Limit(req.maxServers) else |s.guilds|
  }
  ghost function ServerOf(row: SidebarItem): DiscordServer {
    DiscordServer(row.guildId, row.cleanName,
                  "https://discord.com/channels/" + row.guildId, row.status != Quiet)
  }
  ghost predicate CompleteForLimit(req: Request, s: State) {
    |s.observed| >= Wanted(req, s) &&
    (forall i | 0 <= i < Wanted(req, s) && i < |s.observed| && i < |s.guilds| ::
       s.observed[i] == s.guilds[i])
  }
  ghost predicate SuccessOutput(req: Request, s: State, result: Result) {
    result.Returned? && !result.loginRequired &&
    result.totalReturned == Wanted(req, s) &&
    |result.servers| == Wanted(req, s) && CompleteForLimit(req, s) &&
    (forall i | 0 <= i < |result.servers| && i < |s.observed| && i < |s.guilds| ::
       result.servers[i] == ServerOf(s.observed[i]) &&
       result.servers[i] == ServerOf(s.guilds[i]))
  }
  ghost predicate ReadOnlyEffects(effects: seq<Effect>) {
    |effects| > 0 && effects[0] == Navigate("https://discord.com/app") &&
    (forall i | 0 <= i < |effects| ::
       (i == 0 && effects[i] == Navigate("https://discord.com/app")) ||
       (i > 0 && effects[i].ScrollRail?))
  }
  ghost predicate Requires(req: Request, before: State) { WellFormed(before) }
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effects: seq<Effect>) {
    Requires(req, before) && WellFormed(after) && ObservedBelongs(after) &&
    before.accountId == after.accountId && before.guilds == after.guilds &&
    ReadOnlyEffects(effects) &&
    (if after.loginWall then
       result == Returned([], 0, true)
     else if !after.navVisible then
       result == Raised(SidebarMissing, after.pageUrl)
     else if |after.observed| == 0 then
       if after.addServerVisible then
         |after.guilds| == 0 && result == Returned([], 0, false)
       else result == Raised(NoGuildOrAddControl, after.pageUrl)
     else if !HasNamed(after.observed) then
       result == Raised(NamesUnavailable, after.pageUrl)
     else SuccessOutput(req, after, result))
  }
}
