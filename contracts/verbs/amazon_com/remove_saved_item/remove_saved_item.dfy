// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/amazon_com/remove_saved_item/remove_saved_item.py

module Contract_remove_saved_item_3ace67d2 {

  // Saved rows model complete visible product rows; browser loading and dialog detection are observational boundaries.
  datatype Request = Request(productTitle: string)
  datatype RemoveResult = RemoveResult(returnedTitle: string, removed: bool)
  datatype Outcome = Returned(result: RemoveResult) | AuthenticationRequired | SavedItemAmbiguous | OperationalFailure
  datatype AuthView = Ready | SignInShown
  datatype ItemRef = ItemRef(accountId: string, listId: string, itemId: string)
  datatype State = State(accountId: string, authView: AuthView, listOrder: seq<string>, defaultListId: string, lists: map<string, map<string, string>>, cart: set<string>, purchases: seq<string>, settings: map<string, string>)
  datatype Effects = Effects(deleted: set<ItemRef>, cartAdds: set<string>, placedOrders: set<string>, settingEdits: set<string>, presentedDialogs: set<string>, confirmedDialogs: set<string>, visitedUrls: seq<string>)

  ghost predicate Requires(req: Request, before: State) { before.accountId != "" }
  ghost predicate HasList(s: State) { |s.listOrder| > 0 && s.listOrder[0] in s.lists }
  ghost function ChosenList(s: State): string
    requires HasList(s)
  { if s.defaultListId in s.lists then s.defaultListId else s.listOrder[0] }
  ghost function Matches(s: State, title: string): set<string>
    requires HasList(s)
  { set itemId | itemId in s.lists[ChosenList(s)].Keys && s.lists[ChosenList(s)][itemId] == title :: itemId }
  ghost function Refs(s: State, ids: set<string>): set<ItemRef>
    requires HasList(s)
  { set itemId | itemId in ids :: ItemRef(s.accountId, ChosenList(s), itemId) }
  ghost predicate OpenedIntro(e: Effects) { |e.visitedUrls| > 0 && e.visitedUrls[0] == "https://www.amazon.com/hz/wishlist/intro" }
  ghost predicate NoMutation(e: Effects) { e.deleted == {} && e.cartAdds == {} && e.placedOrders == {} && e.settingEdits == {} && e.confirmedDialogs == {} }
  ghost predicate SameData(a: State, b: State) {
    a.accountId == b.accountId && a.listOrder == b.listOrder && a.defaultListId == b.defaultListId &&
    a.lists == b.lists && a.cart == b.cart && a.purchases == b.purchases && a.settings == b.settings
  }

  // Only the unique matching row may disappear, and every recorded deletion identifies that row's account and list.
  ghost predicate SafeFrame(req: Request, before: State, after: State, e: Effects)
    requires HasList(before)
  {
    var chosen := ChosenList(before);
    var hits := Matches(before, req.productTitle);
    after.accountId == before.accountId && after.listOrder == before.listOrder &&
    after.defaultListId == before.defaultListId && after.lists.Keys == before.lists.Keys &&
    after.cart == before.cart && after.purchases == before.purchases && after.settings == before.settings &&
    e.cartAdds == {} && e.placedOrders == {} && e.settingEdits == {} &&
    e.confirmedDialogs <= e.presentedDialogs && e.confirmedDialogs <= {req.productTitle} &&
    (forall listId | listId in before.lists.Keys && listId != chosen :: after.lists[listId] == before.lists[listId]) &&
    (forall itemId | itemId in after.lists[chosen].Keys ::
       itemId in before.lists[chosen].Keys && after.lists[chosen][itemId] == before.lists[chosen][itemId]) &&
    (forall itemId | itemId in before.lists[chosen].Keys && itemId !in hits ::
       itemId in after.lists[chosen].Keys) &&
    e.deleted == (set itemId | itemId in before.lists[chosen].Keys && itemId !in after.lists[chosen].Keys ::
                    ItemRef(before.accountId, chosen, itemId)) &&
    e.deleted <= (if |hits| == 1 then Refs(before, hits) else {})
  }

  // Contract is conditional on Requires. Operational failures may follow a permitted deletion but retain the safety frame.
  ghost predicate Contract(req: Request, before: State, after: State, out: Outcome, e: Effects)
    requires Requires(req, before)
  {
    Requires(req, before) &&
    (if before.authView.SignInShown? then
       out.AuthenticationRequired? && OpenedIntro(e) && SameData(before, after) && NoMutation(e)
     else if !HasList(before) then
       out.OperationalFailure? && SameData(before, after) && NoMutation(e)
     else
       SafeFrame(req, before, after, e) &&
       (if out.OperationalFailure? then true
        else if |Matches(before, req.productTitle)| == 0 then
          out.Returned? && !out.result.removed && out.result.returnedTitle == req.productTitle &&
          OpenedIntro(e) && SameData(before, after) && NoMutation(e)
        else if |Matches(before, req.productTitle)| > 1 then
          out.SavedItemAmbiguous? && OpenedIntro(e) && SameData(before, after) && NoMutation(e)
        else
          out.Returned? && out.result.removed && out.result.returnedTitle == req.productTitle &&
          OpenedIntro(e) && e.deleted == Refs(before, Matches(before, req.productTitle)) &&
          (forall itemId | itemId in after.lists[ChosenList(before)].Keys ::
             after.lists[ChosenList(before)][itemId] != req.productTitle)))
  }
}
