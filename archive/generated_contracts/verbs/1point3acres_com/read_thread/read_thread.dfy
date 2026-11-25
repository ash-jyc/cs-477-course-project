// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/1point3acres_com/read_thread/read_thread.py

module Contract_read_thread_f0680b25 {

  // Abstract thread data represents rendered content, not Playwright operations.
  // Effects record this invocation's observations; they do not prove browser behavior.
  datatype MaybeText = NoText | SomeText(textValue: string)
  datatype MaybeCount = NoCount | SomeCount(countValue: int)
  datatype Request = Request(threadUrl: string, maxPosts: int)
  datatype Post = Post(floor: int, author: string, published: MaybeText, content: string)
  datatype Reply = Reply(postId: string, author: string, published: MaybeText, content: string)
  datatype Thread = Thread(title: string, opening: Post, items: seq<Reply>, views: MaybeCount, reported: MaybeCount)
  datatype PageState = PageState(account: string, url: string)
  datatype State = State(threads: map<string, Thread>, page: PageState)
  datatype Effects = Effects(navigations: seq<string>, landedUrl: string, requests: seq<string>, aborted: seq<string>, observed: seq<Reply>, feedStopped: bool, mainVisible: bool, wallDetected: bool)
  datatype Result = Result(threadUrl: string, title: string, posts: seq<Post>, views: MaybeCount, replies: MaybeCount, loginRequired: bool)
  datatype Outcome = Ok(value: Result) | InvalidInput(invalidDiagnostic: string) | NavigationFailure(navigationDiagnostic: string) | ReadFailure(readDiagnostic: string)

  ghost function Origin(): string { "https://www.1point3acres.com" }
  ghost function Target(tid: string): string { Origin() + "/home/thread/" + tid }
  ghost predicate Digits(s: string) {
    |s| > 0 && forall i | 0 <= i < |s| :: '0' <= s[i] <= '9'
  }
  ghost predicate ThreadId(url: string, tid: string) {
    Digits(tid) && (url == Target(tid) ||
                    (exists pageNo: string, orderNo: string ::
                       Digits(pageNo) && Digits(orderNo) &&
                       url == Origin() + "/bbs/thread-" + tid + "-" + pageNo + "-" + orderNo + ".html"))
  }
  ghost predicate Requires(r: Request) {
    r.maxPosts > 0 && exists tid: string :: ThreadId(r.threadUrl, tid)
  }
  ghost predicate Contains(hay: string, needle: string) {
    exists i {:trigger hay[i..i + |needle|]} ::
      0 <= i <= |hay| - |needle| && hay[i..i + |needle|] == needle
  }
  ghost predicate AdUrl(url: string) {
    Contains(url, "assets.1p3a.com") || Contains(url, "rubiconproject.com") ||
    Contains(url, "googlesyndication.com") || Contains(url, "doubleclick.net") ||
    Contains(url, "adnxs.com")
  }
  ghost predicate AdBlocked(e: Effects) {
    forall u | u in e.requests :: AdUrl(u) ==> u in e.aborted
  }
  ghost predicate NavigationFrame(tid: string, before: State, after: State, e: Effects) {
    before.threads == after.threads && before.page.account == after.page.account &&
    after.page.url == e.landedUrl && 1 <= |e.navigations| <= 2 &&
    (forall i | 0 <= i < |e.navigations| :: e.navigations[i] == Target(tid)) && AdBlocked(e)
  }
  ghost predicate ObservedPrefix(t: Thread, e: Effects) {
    |e.observed| <= |t.items| && t.items[..|e.observed|] == e.observed
  }
  ghost function SelectedCount(r: Request, e: Effects): int {
    if r.maxPosts <= |e.observed| + 1 then r.maxPosts else |e.observed| + 1
  }
  ghost predicate FeedComplete(r: Request, e: Effects) {
    |e.observed| + 1 >= r.maxPosts || e.feedStopped
  }
  ghost predicate HealthyExtraction(r: Request, t: Thread, e: Effects) {
    (t.opening.author != "" || t.opening.content != "") &&
    !(r.maxPosts > 1 && t.reported.SomeCount? && t.reported.countValue > 0 && |e.observed| == 0) &&
    (t.opening.content != "" ||
     (exists i | 0 <= i < |e.observed| && i + 1 < r.maxPosts :: e.observed[i].content != "")) &&
    (t.opening.author != "" ||
     (exists i | 0 <= i < |e.observed| && i + 1 < r.maxPosts :: e.observed[i].author != ""))
  }
  ghost predicate CorrectPosts(r: Request, t: Thread, e: Effects, v: Result) {
    |v.posts| == SelectedCount(r, e) && |v.posts| >= 1 &&
    v.posts[0] == Post(1, t.opening.author, t.opening.published, t.opening.content) &&
    (forall i | 1 <= i < |v.posts| ::
       v.posts[i] == Post(i + 1, e.observed[i - 1].author,
                          e.observed[i - 1].published, e.observed[i - 1].content))
  }
  ghost predicate WallResult(r: Request, v: Result) {
    v.threadUrl == r.threadUrl && v.title == "" && v.posts == [] &&
    v.views.NoCount? && v.replies.NoCount? && v.loginRequired
  }
  ghost predicate SuccessResult(r: Request, t: Thread, e: Effects, v: Result) {
    v.threadUrl == r.threadUrl && v.title == t.title &&
    v.views == t.views && v.replies == t.reported && !v.loginRequired &&
    CorrectPosts(r, t, e, v)
  }
  ghost predicate GoodRead(r: Request, t: Thread, e: Effects) {
    e.mainVisible && ObservedPrefix(t, e) && FeedComplete(r, e) && HealthyExtraction(r, t, e)
  }
  // Invalid requests are covered; valid-request branches preserve the thread and account frame.
  ghost predicate Contract(r: Request, before: State, after: State, e: Effects, out: Outcome) {
    if !Requires(r) then
      out.InvalidInput? && after == before && |e.navigations| == 0
    else
      exists tid: string :: ThreadId(r.threadUrl, tid) &&
                            NavigationFrame(tid, before, after, e) &&
                            (if !ThreadId(e.landedUrl, tid) then out.NavigationFailure?
                             else if e.wallDetected then out.Ok? && WallResult(r, out.value)
                             else if tid !in before.threads then out.ReadFailure?
                             else if GoodRead(r, before.threads[tid], e) then
                               out.Ok? && SuccessResult(r, before.threads[tid], e, out.value)
                             else out.ReadFailure?)
  }
}
