// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/teams_microsoft_com/teams_list_recent_chats/teams_list_recent_chats.py

module Contract_teams_list_recent_chats_1d7dcac1 {

  // Boundary: rail rows and message fields are observations extracted from Teams DOM.
  // UI actions and read-status mutations describe effects, not browser automation.
  datatype Request = Request(maxChats: int, msgsPerChat: int)
  datatype ChatKey = Copilot | Conversation(conversationId: string)
  datatype RailRow = ChatRow(rowKey: ChatKey, rowName: string) | OtherRow
  datatype Fallback = Attachment | Card | NoFallback
  datatype Message = Message(senderText: string, visibleTime: string, normalizedContent: string, fallback: Fallback)
  datatype ChatMessage = ChatMessage(sender: string, body: string, timestamp: string)
  datatype ChatSummary = ChatSummary(chatName: string, messages: seq<ChatMessage>)
  datatype Result = Result(maxChats: int, msgsPerChat: int, chats: seq<ChatSummary>, totalReturned: int, userDisplayName: string)
  datatype Outcome = Success(value: Result) | BadMaxChats | BadMsgsPerChat | RuntimeFailure
  datatype VisitOutcome = RowMissing | PaneTimedOut | PaneLoaded
  datatype Visit = Visit(visitKey: ChatKey, visitName: string, visitOutcome: VisitOutcome)
  datatype UIAction = NavigateTeams | ActivateChatTab | ClearListFilter | DismissBlockingDialog | ClickChatRow(clickedKey: ChatKey) | TypeComposer | Send | React | Reply | Forward | Edit | Delete | Pin | OpenMenu | OpenThread | OpenNewTab | Login | CloseBrowser
  datatype DataMutation = MarkChatRead(markedKey: ChatKey) | ChangeMessage
  datatype State = State(accountId: string, messageLog: map<ChatKey, seq<Message>>, readChats: set<ChatKey>)
  datatype Observation = Observation(rail: seq<RailRow>, avatarName: string, listReady: bool, startedOnTeams: bool)
  datatype Effect = Effect(visits: seq<Visit>, uiActions: seq<UIAction>, dataMutations: seq<DataMutation>)

  ghost predicate Requires(req: Request, before: State) { before.accountId != "" }
  ghost predicate Eligible(row: RailRow) {
    row.ChatRow? && row.rowName != "" &&
    (row.rowKey.Copilot? || row.rowKey.conversationId != "")
  }
  ghost function Pick(rows: seq<RailRow>, limit: int): seq<RailRow>
    decreases |rows|
  {
    if limit <= 0 || |rows| == 0 then []
    else if Eligible(rows[0]) then [rows[0]] + Pick(rows[1..], limit - 1)
    else Pick(rows[1..], limit)
  }
  ghost function Tail(xs: seq<Message>, n: int): seq<Message> {
    if n <= 0 then [] else if |xs| <= n then xs else xs[|xs| - n..]
  }
  ghost function Clip300(s: string): string { if |s| > 300 then s[..300] else s }
  ghost function Body(m: Message): string {
    if m.normalizedContent != "" then Clip300(m.normalizedContent)
    else if m.fallback.Attachment? then "[attachment]"
    else if m.fallback.Card? then "[card]" else ""
  }
  ghost function Render(m: Message, user: string): ChatMessage {
    ChatMessage(if user != "" && m.senderText == user then "You" else m.senderText,
                Body(m), m.visibleTime)
  }
  ghost function RenderedMessages(xs: seq<Message>, n: int, user: string): seq<ChatMessage> {
    var recent := Tail(xs, n);
    seq(|recent|, i requires 0 <= i < |recent| => Render(recent[i], user))
  }
  ghost function CountLoaded(vs: seq<Visit>): nat
    decreases |vs|
  {
    if |vs| == 0 then 0
    else (if vs[0].visitOutcome.PaneLoaded? then 1 else 0) + CountLoaded(vs[1..])
  }
  ghost function MarkedKeys(ms: seq<DataMutation>): set<ChatKey>
    decreases |ms|
  {
    if |ms| == 0 then {}
    else (if ms[0].MarkChatRead? then {ms[0].markedKey} else {}) + MarkedKeys(ms[1..])
  }
  ghost predicate VisitsMatch(eff: Effect, picked: seq<RailRow>, complete: bool) {
    |eff.visits| <= |picked| && (complete ==> |eff.visits| == |picked|) &&
    (forall i | 0 <= i < |eff.visits| ::
       picked[i].ChatRow? && eff.visits[i].visitKey == picked[i].rowKey &&
       eff.visits[i].visitName == picked[i].rowName)
  }
  ghost predicate EffectFrame(before: State, after: State, eff: Effect) {
    after.accountId == before.accountId && after.messageLog == before.messageLog &&
    (forall i | 0 <= i < |eff.uiActions| ::
       eff.uiActions[i].NavigateTeams? || eff.uiActions[i].ActivateChatTab? ||
       eff.uiActions[i].ClearListFilter? || eff.uiActions[i].DismissBlockingDialog? ||
       eff.uiActions[i].ClickChatRow?) &&
    (forall i | 0 <= i < |eff.dataMutations| :: eff.dataMutations[i].MarkChatRead?) &&
    (forall i | 0 <= i < |eff.uiActions| && eff.uiActions[i].ClickChatRow? ::
       exists j | 0 <= j < |eff.visits| ::
         eff.visits[j].visitKey == eff.uiActions[i].clickedKey &&
         !eff.visits[j].visitOutcome.RowMissing?) &&
    (forall j | 0 <= j < |eff.visits| && !eff.visits[j].visitOutcome.RowMissing? ::
       (exists i | 0 <= i < |eff.uiActions| ::
          eff.uiActions[i].ClickChatRow? && eff.uiActions[i].clickedKey == eff.visits[j].visitKey) &&
       (exists i | 0 <= i < |eff.dataMutations| ::
          eff.dataMutations[i].MarkChatRead? && eff.dataMutations[i].markedKey == eff.visits[j].visitKey)) &&
    (forall i | 0 <= i < |eff.dataMutations| ::
       exists j | 0 <= j < |eff.visits| ::
         !eff.visits[j].visitOutcome.RowMissing? &&
         eff.visits[j].visitKey == eff.dataMutations[i].markedKey) &&
    after.readChats == before.readChats + MarkedKeys(eff.dataMutations)
  }
  ghost predicate Returned(req: Request, before: State, obs: Observation, eff: Effect, r: Result) {
    obs.listReady && (!obs.startedOnTeams ==> NavigateTeams in eff.uiActions) &&
    VisitsMatch(eff, Pick(obs.rail, req.maxChats), true) &&
    r.maxChats == req.maxChats && r.msgsPerChat == req.msgsPerChat &&
    r.userDisplayName == obs.avatarName &&
    r.totalReturned == |r.chats| && |r.chats| == CountLoaded(eff.visits) &&
    (forall i | 0 <= i < |eff.visits| && eff.visits[i].visitOutcome.PaneLoaded? ::
       eff.visits[i].visitKey in before.messageLog &&
       CountLoaded(eff.visits[..i]) < |r.chats| &&
       r.chats[CountLoaded(eff.visits[..i])] ==
       ChatSummary(eff.visits[i].visitName,
                   RenderedMessages(before.messageLog[eff.visits[i].visitKey],
                                    req.msgsPerChat, obs.avatarName)))
  }
  ghost predicate Contract(req: Request, before: State, after: State, obs: Observation, eff: Effect, outcome: Outcome) {
    Requires(req, before) && EffectFrame(before, after, eff) &&
    (if req.maxChats <= 0 then
       outcome.BadMaxChats? && |eff.visits| == 0 && |eff.uiActions| == 0 && |eff.dataMutations| == 0
     else if req.msgsPerChat <= 0 then
       outcome.BadMsgsPerChat? && |eff.visits| == 0 && |eff.uiActions| == 0 && |eff.dataMutations| == 0
     else if outcome.Success? then Returned(req, before, obs, eff, outcome.value)
     else outcome.RuntimeFailure? && VisitsMatch(eff, Pick(obs.rail, req.maxChats), false))
  }
}
