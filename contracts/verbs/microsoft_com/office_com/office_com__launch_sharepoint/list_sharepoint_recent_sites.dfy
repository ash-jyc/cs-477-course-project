// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/microsoft_com/office_com/office_com__launch_sharepoint/list_sharepoint_recent_sites.py

module Contract_list_sharepoint_recent_sites_dd85cb00 {

  // Card fields model the observed grid. template_root is the canonical root after case folding and removal of a #N suffix; this specification does not implement DOM or React-fiber extraction.
  datatype Request = Request(max_results: int)
  datatype TemplateRoot = SitePagePublishing | Group | Sts | TeamChannel | SPSMSiteHost | SPSPers | Blog | Wiki | EnterWiki | BICenterSite | Dev | ProjectSite | App | MissingTemplate | OtherTemplate
  datatype Card = Card(site_id: string, visible_name: string, fiber_title: string, link_url: string, fiber_url: string, template_root: TemplateRoot, time_text: string, has_time: bool)
  datatype SiteRecord = SiteRecord(title: string, canonical_url: string)
  datatype Site = Site(site_name: string, site_type: string, url: string, last_activity: string)
  datatype SitesData = SitesData(max_results: int, sites: seq<Site>, total_returned: int, total_scanned: int)
  datatype Result = Success(data: SitesData) | InvalidMax | TimedOut | ExtractionFailed | OtherFailure
  datatype GridStatus = UnknownGrid | EmptyGrid | PopulatedGrid | TimeoutGrid | ExtractionGrid
  datatype State = State(account_id: string, browser_id: string, tab_id: string, page_url: string, grid_status: GridStatus, sessions: map<string, string>, rendered: map<string, seq<Card>>, catalog: map<string, SiteRecord>)
  datatype Event = Launch | Redirect | Poll | ReadCards | ClickCard | OpenSite | OpenDocument | ScrollBeyond | SwitchTab | ModifySharepoint | Login | CloseBrowser
  datatype Effects = Effects(events: seq<Event>, grid_wait_limit_seconds: int)

  ghost function Friendly(k: TemplateRoot): string {
    if k == SitePagePublishing then "Communication site"
    else if k == Group || k == Sts then "Team site"
    else if k == TeamChannel then "Team channel site"
    else if k == SPSMSiteHost then "OneDrive root site"
    else if k == SPSPers then "Personal site"
    else if k == Blog then "Blog site"
    else if k == Wiki || k == EnterWiki then "Wiki site"
    else if k == BICenterSite then "BI Center site"
    else if k == Dev then "Developer site"
    else if k == ProjectSite then "Project site"
    else if k == App then "App" else ""
  }

  ghost function FromCard(c: Card): Site {
    Site(c.fiber_title, Friendly(c.template_root), c.fiber_url, if c.has_time then c.time_text else "")
  }

  ghost function Min(a: int, b: int): int { if a <= b then a else b }

  ghost predicate Requires(req: Request, pre: State) {
    pre.browser_id != "" && pre.tab_id != "" && pre.account_id != "" &&
    pre.browser_id in pre.sessions && pre.sessions[pre.browser_id] == pre.account_id
  }

  ghost predicate CardIdentity(c: Card, catalog: map<string, SiteRecord>) {
    c.site_id in catalog &&
    catalog[c.site_id].title == c.fiber_title &&
    catalog[c.site_id].canonical_url == c.fiber_url &&
    c.visible_name == c.fiber_title && c.link_url == c.fiber_url
  }

  ghost predicate Frame(pre: State, post: State) {
    post.account_id == pre.account_id && post.browser_id == pre.browser_id &&
    post.tab_id == pre.tab_id && post.sessions == pre.sessions && post.catalog == pre.catalog &&
    (forall acct | acct != pre.account_id ::
       (acct in pre.rendered) == (acct in post.rendered) &&
       (acct in pre.rendered ==> pre.rendered[acct] == post.rendered[acct]))
  }

  ghost predicate AllowedEvent(ev: Event) {
    ev == Launch || ev == Redirect || ev == Poll || ev == ReadCards
  }

  ghost predicate SafeEffects(eff: Effects) {
    forall i | 0 <= i < |eff.events| :: AllowedEvent(eff.events[i])
  }

  ghost predicate HasEvent(eff: Effects, ev: Event) {
    exists i | 0 <= i < |eff.events| :: eff.events[i] == ev
  }

  ghost predicate SuccessRows(req: Request, pre: State, post: State, data: SitesData, eff: Effects) {
    post.page_url == "https://microsoft.sharepoint.com/_layouts/15/sharepoint.aspx/discover" &&
    pre.account_id in post.rendered &&
    ((post.grid_status == EmptyGrid && |post.rendered[pre.account_id]| == 0) ||
     (post.grid_status == PopulatedGrid && |post.rendered[pre.account_id]| > 0)) &&
    (post.grid_status == EmptyGrid || HasEvent(eff, ReadCards)) &&
    data.max_results == req.max_results &&
    |data.sites| == Min(req.max_results, |post.rendered[pre.account_id]|) &&
    data.total_returned == |data.sites| && data.total_scanned == data.total_returned &&
    (forall i | 0 <= i < |data.sites| && i < |post.rendered[pre.account_id]| ::
       CardIdentity(post.rendered[pre.account_id][i], post.catalog) &&
       data.sites[i] == FromCard(post.rendered[pre.account_id][i]))
  }

  ghost predicate Contract(req: Request, pre: State, post: State, outcome: Result, eff: Effects) {
    Requires(req, pre) && Frame(pre, post) && SafeEffects(eff) &&
    (if req.max_results <= 0 then
       outcome.InvalidMax? && post == pre && eff.events == [] && eff.grid_wait_limit_seconds == 0
     else
       HasEvent(eff, Launch) && eff.grid_wait_limit_seconds == 45 &&
       ((outcome.Success? && HasEvent(eff, Poll) && HasEvent(eff, Redirect) &&
         SuccessRows(req, pre, post, outcome.data, eff)) ||
        (outcome.TimedOut? && HasEvent(eff, Poll) && post.grid_status == TimeoutGrid) ||
        (outcome.ExtractionFailed? && HasEvent(eff, Poll) && HasEvent(eff, ReadCards) &&
         post.grid_status == ExtractionGrid) ||
        outcome.OtherFailure?))
  }
}
