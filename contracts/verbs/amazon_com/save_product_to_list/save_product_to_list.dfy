// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/amazon_com/save_product_to_list/save_product_to_list.py

module Contract_save_product_to_list_637e1369 {

  // Abstract account and browser observations; this specifies effects, not DOM mechanics.
  datatype SaveRequest = SaveRequest(productUrl: string)
  datatype SaveResult = SaveResult(asin: string, title: string, added: bool)
  datatype Outcome = Success(value: SaveResult) | AuthenticationRequired | ProductNotFound | AmazonChallenge | ListSelectionRequired | BrowserFailure
  datatype ProductView = SignInPage | ChallengePage | MissingPage | Detail(productAsin: string, productTitle: string) | UnobservedPage
  datatype ListRead = ReadOK | ReadSignIn
  datatype AddAction = NoClick | Confirmed(savedListId: string) | ChoosePrompt | NoConfirmation
  datatype ListRecord = ListRecord(listName: string, savedAsins: set<string>, sharingMode: string)
  datatype Account = Account(defaultListId: string, lists: map<string, ListRecord>, cartAsins: set<string>, purchases: seq<string>, subscribedAsins: set<string>)
  datatype State = State(activeAccount: string, accounts: map<string, Account>)
  datatype Effects = Effects(openedUrl: string, pageView: ProductView, preRead: ListRead, postRead: ListRead, addAction: AddAction, clicks: nat)

  // Inference: a default list exists at entry; behavior without one remains unresolved.
  ghost predicate Requires(r: SaveRequest, b: State) {
    b.activeAccount in b.accounts &&
    b.accounts[b.activeAccount].defaultListId in b.accounts[b.activeAccount].lists
  }

  ghost predicate ProtectedFrame(r: SaveRequest, b: State, a: State, fx: Effects) {
    Requires(r, b) &&
    a.activeAccount == b.activeAccount && b.activeAccount in a.accounts &&
    (forall id: string :: (id in b.accounts) <==> (id in a.accounts)) &&
    (forall id: string | id in b.accounts && id in a.accounts && id != b.activeAccount ::
       a.accounts[id] == b.accounts[id]) &&
    a.accounts[b.activeAccount].defaultListId == b.accounts[b.activeAccount].defaultListId &&
    a.accounts[b.activeAccount].cartAsins == b.accounts[b.activeAccount].cartAsins &&
    a.accounts[b.activeAccount].purchases == b.accounts[b.activeAccount].purchases &&
    a.accounts[b.activeAccount].subscribedAsins == b.accounts[b.activeAccount].subscribedAsins &&
    (forall lid: string ::
       (lid in b.accounts[b.activeAccount].lists) <==>
       (lid in a.accounts[b.activeAccount].lists)) &&
    (forall lid: string |
       lid in b.accounts[b.activeAccount].lists &&
       lid in a.accounts[b.activeAccount].lists &&
       lid != b.accounts[b.activeAccount].defaultListId ::
       a.accounts[b.activeAccount].lists[lid] == b.accounts[b.activeAccount].lists[lid]) &&
    a.accounts[b.activeAccount].lists[b.accounts[b.activeAccount].defaultListId].listName ==
    b.accounts[b.activeAccount].lists[b.accounts[b.activeAccount].defaultListId].listName &&
    a.accounts[b.activeAccount].lists[b.accounts[b.activeAccount].defaultListId].sharingMode ==
    b.accounts[b.activeAccount].lists[b.accounts[b.activeAccount].defaultListId].sharingMode
  }

  // A click may have saved the target before an error became visible.
  ghost predicate ItemEffect(r: SaveRequest, b: State, a: State, fx: Effects) {
    ProtectedFrame(r, b, a, fx) &&
    (fx.addAction.NoClick? || fx.pageView.Detail?) &&
    (fx.addAction.NoClick? <==> fx.clicks == 0) &&
    (fx.addAction.NoClick? ==>
       a.accounts[b.activeAccount].lists[b.accounts[b.activeAccount].defaultListId].savedAsins ==
       b.accounts[b.activeAccount].lists[b.accounts[b.activeAccount].defaultListId].savedAsins) &&
    (!fx.addAction.NoClick? ==>
       a.accounts[b.activeAccount].lists[b.accounts[b.activeAccount].defaultListId].savedAsins ==
       b.accounts[b.activeAccount].lists[b.accounts[b.activeAccount].defaultListId].savedAsins ||
       (fx.pageView.Detail? &&
        a.accounts[b.activeAccount].lists[b.accounts[b.activeAccount].defaultListId].savedAsins ==
        b.accounts[b.activeAccount].lists[b.accounts[b.activeAccount].defaultListId].savedAsins + {fx.pageView.productAsin}))
  }

  ghost predicate Contract(r: SaveRequest, b: State, a: State, out: Outcome, fx: Effects) {
    Requires(r, b) && ItemEffect(r, b, a, fx) && fx.openedUrl == r.productUrl &&
    (fx.pageView.SignInPage? ==> out.AuthenticationRequired?) &&
    (fx.pageView.ChallengePage? ==> out.AmazonChallenge?) &&
    (fx.pageView.MissingPage? ==> out.ProductNotFound?) &&
    (out.Success? ==>
       fx.pageView.Detail? && fx.preRead.ReadOK? &&
       out.value.asin == fx.pageView.productAsin &&
       out.value.title == fx.pageView.productTitle &&
       (fx.pageView.productAsin in
          b.accounts[b.activeAccount].lists[b.accounts[b.activeAccount].defaultListId].savedAsins ==>
          !out.value.added && fx.addAction.NoClick?) &&
       (fx.pageView.productAsin !in
        b.accounts[b.activeAccount].lists[b.accounts[b.activeAccount].defaultListId].savedAsins ==>
          out.value.added && fx.addAction.Confirmed? &&
          fx.addAction.savedListId == b.accounts[b.activeAccount].defaultListId &&
          fx.postRead.ReadOK? &&
          a.accounts[b.activeAccount].lists[b.accounts[b.activeAccount].defaultListId].savedAsins ==
          b.accounts[b.activeAccount].lists[b.accounts[b.activeAccount].defaultListId].savedAsins + {fx.pageView.productAsin})) &&
    (out.AuthenticationRequired? ==>
       fx.pageView.SignInPage? || fx.preRead.ReadSignIn? || fx.postRead.ReadSignIn?) &&
    (out.AmazonChallenge? ==> fx.pageView.ChallengePage?) &&
    (out.ProductNotFound? ==> fx.pageView.MissingPage? || fx.addAction.NoConfirmation?) &&
    (out.ListSelectionRequired? ==> fx.addAction.ChoosePrompt?) &&
    (out.BrowserFailure? ==> fx.pageView.UnobservedPage? || fx.pageView.Detail?)
  }
}
