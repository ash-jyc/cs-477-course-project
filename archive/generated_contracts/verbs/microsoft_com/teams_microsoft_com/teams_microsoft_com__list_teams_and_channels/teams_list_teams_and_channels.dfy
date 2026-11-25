// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/teams_microsoft_com/teams_microsoft_com__list_teams_and_channels/teams_list_teams_and_channels.py

module Contract_teams_list_teams_and_channels_d7e508b5 {

  // The domain catalog and rendered rows are abstract observations, not a browser simulation.
  // GridRead contains the extracted, first-occurrence channel rows after source deduplication.
  datatype Request = ListRequest
  datatype Privacy = Standard | Private | Shared
  datatype Icon = SharedIcon | LockIcon | PrivateAliasIcon | HomeIcon
  datatype DomainChannel = DomainChannel(channelId: string, channelName: string, privacy: Privacy)
  datatype ChannelRow = ChannelRow(rowId: string, rowName: string, icons: set<Icon>)
  datatype GridRead = GridAvailable(gridRows: seq<ChannelRow>) | GridUnavailable
  datatype TeamData = TeamData(teamId: string, teamName: string, actualChannels: seq<DomainChannel>, railChannels: seq<ChannelRow>, truncated: bool, convId: string, gridRead: GridRead)
  datatype Site = TeamsSite | OtherSite
  datatype Pane = Overview | ChannelsPane(paneTeamId: string)
  datatype Presentation = Presentation(site: Site, chatPressed: bool, channelsPressed: bool, sectionExpanded: bool, expandedTeamIds: set<string>, pane: Pane)
  datatype State = State(accountId: string, signedIn: bool, memberTeams: seq<TeamData>, contentRevision: nat, ui: Presentation, tabCount: nat, browserOpen: bool)
  datatype OutputChannel = OutputChannel(channelName: string, isPrivate: bool)
  datatype OutputTeam = OutputTeam(teamName: string, channels: seq<OutputChannel>)
  datatype Result = ListResult(teams: seq<OutputTeam>, totalTeams: nat, totalChannels: nat)
  datatype Effect = NavigateTeams | DismissDesktopDialog | PressChat | PressChannels | ExpandSection | ExpandTeam(expandedTeamId: string) | ViewAll(viewedTeamId: string) | ContentMutation | OpenContextMenu | OpenTab | Login | CloseBrowser

  ghost predicate ObservedPrivate(r: ChannelRow, gridMode: bool) {
    SharedIcon in r.icons || LockIcon in r.icons || (gridMode && PrivateAliasIcon in r.icons)
  }
  ghost predicate Matches(r: ChannelRow, c: DomainChannel, gridMode: bool) {
    r.rowId == c.channelId && r.rowName == c.channelName &&
    ObservedPrivate(r, gridMode) == (c.privacy != Standard)
  }
  ghost predicate SubsetRows(rows: seq<ChannelRow>, actual: seq<DomainChannel>, gridMode: bool) {
    forall r | r in rows :: exists c | c in actual :: Matches(r, c, gridMode)
  }
  ghost predicate CompleteRows(rows: seq<ChannelRow>, actual: seq<DomainChannel>, gridMode: bool) {
    SubsetRows(rows, actual, gridMode) &&
    (forall c | c in actual :: exists r | r in rows :: Matches(r, c, gridMode))
  }
  ghost predicate SoundTeam(t: TeamData) {
    t.teamId != "" && t.teamName != "" &&
    SubsetRows(t.railChannels, t.actualChannels, false) &&
    (!t.truncated ==> CompleteRows(t.railChannels, t.actualChannels, false)) &&
    (t.gridRead.GridAvailable? ==> CompleteRows(t.gridRead.gridRows, t.actualChannels, true))
  }
  ghost predicate Requires(s: State, req: Request) {
    s.accountId != "" && s.signedIn && s.browserOpen && s.tabCount > 0 &&
    |s.memberTeams| > 0 &&
    (forall i | 0 <= i < |s.memberTeams| :: SoundTeam(s.memberTeams[i])) &&
    (forall i, j | 0 <= i < |s.memberTeams| && 0 <= j < |s.memberTeams| && i < j ::
       s.memberTeams[i].teamId != s.memberTeams[j].teamId)
  }
  ghost predicate UseGrid(t: TeamData) {
    t.truncated && t.convId != "" && t.gridRead.GridAvailable? && |t.gridRead.gridRows| > 0
  }
  ghost function SelectedRows(t: TeamData): seq<ChannelRow> {
    if UseGrid(t) then t.gridRead.gridRows else t.railChannels
  }
  ghost function RenderChannel(r: ChannelRow, gridMode: bool): OutputChannel {
    OutputChannel(r.rowName, ObservedPrivate(r, gridMode))
  }
  ghost function RenderTeam(t: TeamData): OutputTeam {
    var rows := SelectedRows(t);
    OutputTeam(t.teamName, seq(|rows|, i requires 0 <= i < |rows| => RenderChannel(rows[i], UseGrid(t))))
  }
  ghost function RenderTeams(s: State): seq<OutputTeam> {
    seq(|s.memberTeams|, i requires 0 <= i < |s.memberTeams| => RenderTeam(s.memberTeams[i]))
  }
  ghost function CountChannels(ts: seq<OutputTeam>): nat
    decreases |ts|
  {
    if |ts| == 0 then 0 else |ts[0].channels| + CountChannels(ts[1..])
  }
  ghost predicate Frame(before: State, after: State) {
    after.accountId == before.accountId && after.signedIn == before.signedIn &&
    after.memberTeams == before.memberTeams && after.contentRevision == before.contentRevision &&
    after.tabCount == before.tabCount && after.browserOpen == before.browserOpen
  }
  ghost predicate AllowedEffects(before: State, effects: seq<Effect>) {
    (forall e | e in effects :: e.NavigateTeams? || e.DismissDesktopDialog? ||
                                e.PressChat? || e.PressChannels? || e.ExpandSection? || e.ExpandTeam? || e.ViewAll?) &&
    (forall e | e in effects && e.ExpandTeam? ::
       exists t | t in before.memberTeams :: t.teamId == e.expandedTeamId) &&
    (forall e | e in effects && e.ViewAll? ::
       exists t | t in before.memberTeams ::
         t.teamId == e.viewedTeamId && t.truncated && t.convId != "") &&
    (forall t | t in before.memberTeams && UseGrid(t) :: ViewAll(t.teamId) in effects)
  }
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, effects: seq<Effect>) {
    Requires(before, req) && Frame(before, after) && AllowedEffects(before, effects) &&
    (before.ui.site == OtherSite ==> NavigateTeams in effects) &&
    after.ui.site == TeamsSite && after.ui.chatPressed &&
    after.ui.channelsPressed && after.ui.sectionExpanded &&
    result.teams == RenderTeams(before) &&
    result.totalTeams == |result.teams| &&
    result.totalChannels == CountChannels(result.teams)
  }
}
