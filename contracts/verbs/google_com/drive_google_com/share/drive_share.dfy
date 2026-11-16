// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/google_com/drive_google_com/share/drive_share.py

module Contract_drive_share_d36ef38f {

  /* Abstract Drive state: item IDs identify resources in the current account's My Drive. Effects record UI confirmations and notification requests, not delivery or a browser trace. */
  datatype Request = Request(itemName: string, email: string, role: string, notify: bool)
  datatype ShareError = InvalidRoleError | AuthenticationRequiredError | ItemNotFoundError | ItemNameAmbiguousError | InvalidRecipientError
  datatype Result = Succeeded(outputName: string, outputEmail: string, outputRole: string, shared: bool) | Failed(error: ShareError)
  datatype DriveItem = DriveItem(visibleName: string, parentId: string, ownerAccount: string, generalAccess: string, collaborators: map<string, string>)
  datatype State = State(accountId: string, myDriveRoot: string, signedIn: bool, items: map<string, DriveItem>)
  datatype Confirmation = SentInvite(confirmItemId: string, confirmEmail: string) | SharedInvite(shareItemId: string, shareEmail: string) | SavedRole(saveItemId: string, saveEmail: string)
  datatype Notification = Notification(notifyItemId: string, notifyEmail: string)
  datatype RoleObservation = RoleObservation(observedItemId: string, observedEmail: string, observedRole: string)
  datatype Effects = Effects(changedItems: set<string>, confirmations: set<Confirmation>, notificationRequests: set<Notification>, observedRoles: set<RoleObservation>)
  /* Every request is admissible; invalid role, authentication and lookup have explicit error branches. */
  ghost predicate Requires(req: Request, before: State) { true }
  ghost predicate ValidRole(role: string) { role == "Viewer" || role == "Commenter" || role == "Editor" }
  ghost predicate Match(s: State, id: string, name: string) { id in s.items && s.items[id].parentId == s.myDriveRoot && s.items[id].visibleName == name }
  ghost predicate NoMatch(s: State, name: string) { forall id | id in s.items :: !Match(s, id, name) }
  ghost predicate Ambiguous(s: State, name: string) { exists a, b | a in s.items && b in s.items && a != b :: Match(s, a, name) && Match(s, b, name) }
  ghost predicate UniqueMatch(s: State, id: string, name: string) { Match(s, id, name) && (forall other | other in s.items && Match(s, other, name) :: other == id) }
  ghost predicate HasCollaborator(s: State, id: string, email: string) { id in s.items && email in s.items[id].collaborators }
  ghost predicate HasRole(s: State, id: string, email: string, role: string) { id in s.items && email in s.items[id].collaborators && s.items[id].collaborators[email] == role }
  ghost predicate SameKeys(before: State, after: State) { forall id: string :: id in before.items <==> id in after.items }
  ghost predicate EffectsAgree(before: State, after: State, fx: Effects) { forall id: string :: id in fx.changedItems <==> (id in before.items && id in after.items && before.items[id] != after.items[id]) }
  ghost predicate SameMetadata(a: DriveItem, b: DriveItem) { a.visibleName == b.visibleName && a.parentId == b.parentId && a.ownerAccount == b.ownerAccount && a.generalAccess == b.generalAccess }
  ghost predicate SameOthers(a: map<string, string>, b: map<string, string>, email: string) { forall person | person != email :: (person in a <==> person in b) && (person in a && person in b ==> a[person] == b[person]) }
  ghost predicate TargetFrame(req: Request, before: State, after: State, id: string) { id in before.items && id in after.items && SameKeys(before, after) && before.accountId == after.accountId && before.myDriveRoot == after.myDriveRoot && before.signedIn == after.signedIn && (forall other | other in before.items && other in after.items && other != id :: before.items[other] == after.items[other]) && SameMetadata(before.items[id], after.items[id]) && SameOthers(before.items[id].collaborators, after.items[id].collaborators, req.email) && (req.email in before.items[id].collaborators ==> req.email in after.items[id].collaborators) }
  ghost function ConfirmFor(req: Request, id: string, prior: bool): Confirmation { if prior then SavedRole(id, req.email) else if req.notify then SentInvite(id, req.email) else SharedInvite(id, req.email) }
  ghost predicate NotifyEffects(req: Request, before: State, id: string, fx: Effects) { id in before.items && fx.notificationRequests == (if req.notify && !HasCollaborator(before, id, req.email) && SentInvite(id, req.email) in fx.confirmations then {Notification(id, req.email)} else {}) }
  ghost predicate Early(before: State, after: State, result: Result, fx: Effects, error: ShareError) { after == before && result == Failed(error) && fx == Effects({}, {}, {}, {}) }
  ghost predicate UnchangedSuccess(req: Request, before: State, after: State, result: Result, fx: Effects, id: string) { after == before && result == Succeeded(req.itemName, req.email, req.role, false) && fx.confirmations == {} && fx.notificationRequests == {} && RoleObservation(id, req.email, req.role) in fx.observedRoles }
  ghost predicate SameRoleFailure(before: State, after: State, result: Result, fx: Effects) { after == before && result == Failed(InvalidRecipientError) && fx.confirmations == {} && fx.notificationRequests == {} }
  ghost predicate ChangedSuccess(req: Request, before: State, after: State, result: Result, fx: Effects, id: string) { result == Succeeded(req.itemName, req.email, req.role, true) && HasRole(after, id, req.email, req.role) && fx.changedItems == {id} && fx.confirmations == {ConfirmFor(req, id, HasCollaborator(before, id, req.email))} && NotifyEffects(req, before, id, fx) && RoleObservation(id, req.email, req.role) in fx.observedRoles }
  ghost predicate RecipientFailure(req: Request, before: State, result: Result, fx: Effects, id: string) { result == Failed(InvalidRecipientError) && fx.confirmations <= {ConfirmFor(req, id, HasCollaborator(before, id, req.email))} && NotifyEffects(req, before, id, fx) }
  ghost predicate Contract(req: Request, before: State, after: State, result: Result, fx: Effects) { Requires(req, before) && SameKeys(before, after) && EffectsAgree(before, after, fx) && (if !ValidRole(req.role) then Early(before, after, result, fx, InvalidRoleError) else if !before.signedIn then Early(before, after, result, fx, AuthenticationRequiredError) else if NoMatch(before, req.itemName) then Early(before, after, result, fx, ItemNotFoundError) else if Ambiguous(before, req.itemName) then Early(before, after, result, fx, ItemNameAmbiguousError) else exists id | id in before.items && id in after.items && UniqueMatch(before, id, req.itemName) :: TargetFrame(req, before, after, id) && (if HasRole(before, id, req.email, req.role) then UnchangedSuccess(req, before, after, result, fx, id) || SameRoleFailure(before, after, result, fx) else ChangedSuccess(req, before, after, result, fx, id) || RecipientFailure(req, before, result, fx, id))) }
}
