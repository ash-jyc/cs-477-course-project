// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/discord_com/create_event/discord_create_event.py

module Contract_discord_create_event_0248efec {

  // Request times are normalized at the input boundary; wallOffsets abstracts IANA zone data.
  // published records server creations caused by the UI; it does not model browser clicks.
  datatype Recurrence = Once | Weekly
  datatype RepeatRule = NoRule | WeeklyUtc(anchorMinute: int, weekday: int)
  datatype LocalTime = LocalTime(localMinute: int, utcMinute: int)
  datatype Request = MakeRequest(guildId: string, expectedServerName: string, title: string, location: string, start: LocalTime, timezoneName: string, durationMinutes: int, recurrence: Recurrence, description: string)
  datatype Event = Event(eventId: string, guildId: string, title: string, location: string, description: string, startUtcMinute: int, endUtcMinute: int, startMicrosecond: int, endMicrosecond: int, timezoneName: string, repeatRule: RepeatRule, entityType: int, privacyLevel: int, status: int)
  datatype State = Snapshot(events: map<string, Event>, serverNames: map<string, string>, displayedTitles: map<string, set<string>>, wallOffsets: map<(string, int), set<int>>, knownZones: set<string>, browserZone: string, nowSecond: int, sessionValid: bool, dialogOpen: bool, online: bool, englishUi: bool)
  datatype Effects = Effects(published: seq<Event>, channelMessages: seq<string>, directApiCalls: int, credentialsRead: bool)
  datatype Result = Created(saved: Event, eventUrl: string) | LoginRequired | PreflightError | OutcomeUncertain
  ghost predicate NumericId(s: string) {
    17 <= |s| <= 20 && (forall i | 0 <= i < |s| :: '0' <= s[i] <= '9')
  }
  ghost predicate PlainText(s: string, maximum: int, allowEmpty: bool, multiline: bool) {
    |s| <= maximum &&
    (allowEmpty || (|s| > 0 && s[0] != ' ' && s[|s|-1] != ' ')) &&
    (forall i | 0 <= i < |s| :: s[i] >= ' ' || (multiline && (s[i] == '\n' || s[i] == '\t')))
  }
  ghost predicate UniqueOffset(s: State, zone: string, localMinute: int) {
    (zone, localMinute) in s.wallOffsets && |s.wallOffsets[(zone, localMinute)]| == 1
  }
  ghost predicate Requires(r: Request, s: State) {
    NumericId(r.guildId) && PlainText(r.expectedServerName, 100, false, false) &&
    PlainText(r.title, 100, false, false) && PlainText(r.location, 100, false, false) &&
    PlainText(r.description, 1000, true, true) && 1 <= r.durationMinutes <= 1440 &&
    r.timezoneName in s.knownZones &&
    UniqueOffset(s, r.timezoneName, r.start.localMinute) &&
    UniqueOffset(s, r.timezoneName, r.start.localMinute + r.durationMinutes) &&
    (exists offset: int :: offset in s.wallOffsets[(r.timezoneName, r.start.localMinute)] &&
                           offset in s.wallOffsets[(r.timezoneName, r.start.localMinute + r.durationMinutes)] &&
                           r.start.utcMinute == r.start.localMinute - offset)
  }
  ghost function UtcWeekday(utcMinute: int): int { ((utcMinute / 1440 + 3) % 7 + 7) % 7 }
  ghost predicate CanSubmit(r: Request, s: State) {
    !s.dialogOpen && s.sessionValid && s.englishUi && s.online &&
    r.guildId in s.serverNames && s.serverNames[r.guildId] == r.expectedServerName &&
    r.guildId in s.displayedTitles && r.title !in s.displayedTitles[r.guildId] &&
    s.browserZone == r.timezoneName &&
    s.nowSecond < 60 * r.start.utcMinute <= s.nowSecond + 365 * 86400
  }
  ghost predicate SavedMatches(r: Request, ev: Event) {
    NumericId(ev.eventId) && ev.guildId == r.guildId && ev.title == r.title &&
    ev.location == r.location && ev.description == r.description &&
    ev.startUtcMinute == r.start.utcMinute &&
    ev.endUtcMinute == r.start.utcMinute + r.durationMinutes &&
    0 <= ev.startMicrosecond < 1000000 && 0 <= ev.endMicrosecond < 1000000 &&
    ev.timezoneName == r.timezoneName && ev.entityType == 3 &&
    ev.privacyLevel == 2 && ev.status == 1 &&
    ev.repeatRule == (if r.recurrence == Once then NoRule
                      else WeeklyUtc(r.start.utcMinute, UtcWeekday(r.start.utcMinute)))
  }
  ghost predicate Apply(b: State, a: State, fx: Effects) {
    fx.channelMessages == [] && fx.directApiCalls == 0 && !fx.credentialsRead &&
    ((|fx.published| == 0 && a.events == b.events) ||
     (|fx.published| == 1 && fx.published[0].eventId !in b.events &&
      a.events == b.events[fx.published[0].eventId := fx.published[0]]))
  }
  ghost predicate Contract(r: Request, b: State, a: State, out: Result, fx: Effects) {
    Requires(r, b) && Apply(b, a, fx) &&
    ((out.LoginRequired? && !b.dialogOpen && !b.sessionValid && |fx.published| == 0) ||
     (out.PreflightError? && |fx.published| == 0) ||
     (out.OutcomeUncertain? && CanSubmit(r, b)) ||
     (out.Created? && CanSubmit(r, b) && |fx.published| == 1 &&
      out.saved == fx.published[0] && SavedMatches(r, out.saved) &&
      out.eventUrl == "https://discord.com/events/" + r.guildId + "/" + out.saved.eventId))
  }
}
