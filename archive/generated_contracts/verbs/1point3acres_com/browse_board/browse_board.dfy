// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/1point3acres_com/browse_board/browse_board.py

module Contract_browse_board_cb67c1d5 {

  // Snapshots represent observed directory and first-load ordinary thread rows; navigation and ad blocking are abstract effects.
  datatype Maybe<T> = Missing | Present(item: T)
  datatype Request = Request(board: string, max_results: int)
  datatype ThreadCard = ThreadCard(title: string, thread_url: string, author: Maybe<string>, board: Maybe<string>, replies: Maybe<int>, views: Maybe<int>, last_post_time: Maybe<string>)
  datatype Result = Result(board: string, resolved_board: string, threads: seq<ThreadCard>, available_boards: seq<string>, login_required: bool)
  datatype BoardEntry = BoardEntry(name: string, fid: string)
  datatype RawThread = RawThread(tid: string, title: string, author: Maybe<string>, replies: Maybe<int>, views: Maybe<int>, last_post_time: Maybe<string>)
  datatype Directory = Directory(wall: bool, selector_present: bool, entries: seq<BoardEntry>)
  datatype Feed = Feed(wall: bool, row_selector_present: bool, ordinary_rows: seq<RawThread>)
  datatype State = State(directory: Directory, feeds: map<string, Feed>, current_url: string)
  datatype Nav = Nav(target: string, landed: string)
  datatype Effects = Effects(directory_nav: seq<Nav>, board_nav: seq<Nav>, blocked_hosts: set<string>, site_writes: set<string>, external_failure: bool)
  datatype Outcome = Returned(value: Result) | InvalidRequest | InvalidBoardUrl | SelectorRot | ExternalFailure
  ghost function Origin(): string { "https://www.1point3acres.com" }
  ghost function SitePrefix(): string { Origin() + "/" }
  ghost function IndexUrl(): string { Origin() + "/home/forum" }
  ghost function BoardUrl(id: string): string { Origin() + "/home/forum/" + id }
  ghost function ThreadUrl(id: string): string { Origin() + "/home/thread/" + id }
  ghost function AdHosts(): set<string> { {"assets.1p3a.com", "rubiconproject.com", "googlesyndication.com", "doubleclick.net", "adnxs.com"} }
  ghost predicate Prefix(s: string, p: string) { |p| <= |s| && s[..|p|] == p }
  ghost predicate ContainsPart(hay: string, needle: string) decreases |hay| { (|needle| <= |hay| && hay[..|needle|] == needle) || (|hay| > 0 && ContainsPart(hay[1..], needle)) }
  ghost predicate Digits(s: string) { |s| > 0 && forall i | 0 <= i < |s| :: '0' <= s[i] && s[i] <= '9' }
  ghost predicate BlankChar(c: char) { c == ' ' || c == '\t' || c == '\n' || c == '\r' }
  ghost predicate ValidInput(r: Request) { r.max_results > 0 && exists i: int :: 0 <= i < |r.board| && !BlankChar(r.board[i]) }
  ghost predicate Absolute(s: string) { Prefix(s, "http://") || Prefix(s, "https://") }
  ghost predicate UrlId(s: string, id: string) { Digits(id) && (s == BoardUrl(id) || exists page: string :: Digits(page) && s == Origin() + "/bbs/forum-" + id + "-" + page + ".html") }
  ghost predicate SelectedName(r: Request, b: State, i: int) {
    0 <= i < |b.directory.entries| &&
    ((b.directory.entries[i].name == r.board && forall j | 0 <= j < i :: b.directory.entries[j].name != r.board) ||
     ((forall j | 0 <= j < |b.directory.entries| :: b.directory.entries[j].name != r.board) &&
      ContainsPart(b.directory.entries[i].name, r.board) &&
      (forall j | 0 <= j < i :: !ContainsPart(b.directory.entries[j].name, r.board))))
  }
  ghost predicate Resolved(r: Request, b: State, id: string, shown: string) {
    ValidInput(r) &&
    ((Absolute(r.board) && UrlId(r.board, id) && shown == BoardUrl(id)) ||
     (!Absolute(r.board) && !b.directory.wall && b.directory.selector_present &&
      exists i: int :: SelectedName(r, b, i) && id == b.directory.entries[i].fid && shown == b.directory.entries[i].name))
  }
  ghost predicate NoNameMatch(r: Request, b: State) { forall i | 0 <= i < |b.directory.entries| :: !ContainsPart(b.directory.entries[i].name, r.board) }
  ghost predicate AvailableNames(xs: seq<string>, entries: seq<BoardEntry>) {
    (forall i | 0 <= i < |xs| :: exists j: int :: 0 <= j < |entries| && xs[i] == entries[j].name) &&
    (forall j | 0 <= j < |entries| :: exists i: int :: 0 <= i < |xs| && xs[i] == entries[j].name) &&
    (forall i: int, j: int | 0 <= i < j < |xs| :: xs[i] != xs[j])
  }
  ghost predicate WallResult(r: Request, shown: string, v: Result) {
    v.board == r.board && v.resolved_board == shown && v.threads == [] && v.available_boards == [] && v.login_required
  }
  ghost predicate NoMatchResult(r: Request, b: State, v: Result) {
    v.board == r.board && v.resolved_board == r.board && v.threads == [] &&
    AvailableNames(v.available_boards, b.directory.entries) && |v.available_boards| > 0 && !v.login_required
  }
  ghost predicate ThreadResult(r: Request, shown: string, feed: Feed, v: Result) {
    v.board == r.board && v.resolved_board == shown && v.available_boards == [] && !v.login_required &&
    |v.threads| == (if |feed.ordinary_rows| < r.max_results then |feed.ordinary_rows| else r.max_results) &&
    (forall i | 0 <= i < |v.threads| ::
       v.threads[i] == ThreadCard(feed.ordinary_rows[i].title, ThreadUrl(feed.ordinary_rows[i].tid),
                                  feed.ordinary_rows[i].author, Present(shown), feed.ordinary_rows[i].replies,
                                  feed.ordinary_rows[i].views, feed.ordinary_rows[i].last_post_time))
  }
  ghost predicate CheckedNav(xs: seq<Nav>, target: string) {
    ((|xs| == 1 && Prefix(xs[0].landed, SitePrefix())) ||
     (|xs| == 2 && !Prefix(xs[0].landed, SitePrefix()))) &&
    (forall i | 0 <= i < |xs| :: xs[i].target == target)
  }
  ghost predicate Requires(r: Request, b: State) {
    (forall i | 0 <= i < |b.directory.entries| :: Digits(b.directory.entries[i].fid) && b.directory.entries[i].name != "") &&
    (forall id: string | id in b.feeds :: Digits(id) &&
                                          (forall i | 0 <= i < |b.feeds[id].ordinary_rows| :: Digits(b.feeds[id].ordinary_rows[i].tid)))
  }
  ghost predicate Contract(r: Request, before: State, after: State, o: Outcome, e: Effects) {
    Requires(r, before) &&
    after.directory == before.directory && after.feeds == before.feeds && e.site_writes == {} &&
    e.blocked_hosts == (if ValidInput(r) then AdHosts() else {}) &&
    (o.ExternalFailure? == e.external_failure) &&
    (|e.board_nav| > 0 ==> after.current_url == e.board_nav[|e.board_nav| - 1].landed) &&
    (|e.board_nav| == 0 && |e.directory_nav| > 0 ==> after.current_url == e.directory_nav[|e.directory_nav| - 1].landed) &&
    (|e.board_nav| == 0 && |e.directory_nav| == 0 ==> after.current_url == before.current_url) &&
    (forall i | 0 <= i < |e.directory_nav| :: e.directory_nav[i].target == IndexUrl()) &&
    (forall i | 0 <= i < |e.board_nav| :: exists id: string :: Digits(id) && e.board_nav[i].target == BoardUrl(id)) &&
    ((!ValidInput(r) || Absolute(r.board)) ==> |e.directory_nav| == 0) &&
    (!ValidInput(r) ==> |e.board_nav| == 0 && o.InvalidRequest?) &&
    (ValidInput(r) && Absolute(r.board) && !(exists id: string :: UrlId(r.board, id)) ==> |e.board_nav| == 0 && o.InvalidBoardUrl?) &&
    (ValidInput(r) && !Absolute(r.board) && !e.external_failure ==> CheckedNav(e.directory_nav, IndexUrl())) &&
    (ValidInput(r) && !Absolute(r.board) && before.directory.wall ==>
       e.external_failure || (o.Returned? && WallResult(r, "", o.value) && |e.board_nav| == 0)) &&
    (ValidInput(r) && !Absolute(r.board) && !before.directory.wall &&
     (!before.directory.selector_present || |before.directory.entries| == 0) ==>
       e.external_failure || (o.SelectorRot? && |e.board_nav| == 0)) &&
    (ValidInput(r) && !Absolute(r.board) && !before.directory.wall && before.directory.selector_present &&
     |before.directory.entries| > 0 && NoNameMatch(r, before) ==>
       e.external_failure || (o.Returned? && NoMatchResult(r, before, o.value) && |e.board_nav| == 0)) &&
    (forall id: string, shown: string | Resolved(r, before, id, shown) ::
       (e.external_failure || CheckedNav(e.board_nav, BoardUrl(id))) &&
       (id !in before.feeds ==> e.external_failure) &&
       (id in before.feeds ==>
          (before.feeds[id].wall ==> e.external_failure || (o.Returned? && WallResult(r, shown, o.value))) &&
          (!before.feeds[id].wall && (!before.feeds[id].row_selector_present || |before.feeds[id].ordinary_rows| == 0) ==>
             e.external_failure || o.SelectorRot?) &&
          (!before.feeds[id].wall && before.feeds[id].row_selector_present && |before.feeds[id].ordinary_rows| > 0 ==>
             e.external_failure || (o.Returned? && ThreadResult(r, shown, before.feeds[id], o.value)))))
  }
}
