// Generated candidate; inspect adjacent .contract.json for provenance and unresolved obligations.
// Source: verbs/hotcrp_com/set_review_prefs_bulk/hotcrp_set_review_prefs_bulk.py

module Contract_hotcrp_set_review_prefs_bulk_11b9daf3 {

  // State models one reviewer's preference list; attempts model API outcomes, not browser scheduling.
  datatype Assignment = Assignment(paperId:int, preference:int)
  datatype Request = Request(site:string, assignments:seq<Assignment>, dryRun:bool, allowConflict:bool)
  datatype Pref = Unset | Bid(value:int)
  datatype PKey = PKey(host:string, reviewer:string, paper:int)
  datatype State = State(account:string, listed:set<PKey>, prefs:map<PKey,Pref>, signedIn:bool, csrfReady:bool)
  datatype Outcome = Applied | Refused(message:string)
  datatype Attempt = Attempt(index:nat, outcome:Outcome)
  datatype Effects = Effects(attempts:seq<Attempt>, authorLookups:seq<PKey>)
  datatype Change = Change(index:nat, paper:int, previous:Pref, desired:Pref, ok:bool, error:string)
  datatype Report = Report(site:string, dryRun:bool, before:seq<Change>, changed:seq<Change>, unchangedEntries:seq<Change>, failed:seq<Change>, tally:map<string,int>)
  datatype Failure = InvalidInput | ConflictRefused | AuthenticationRequired | NoListedPapers
  datatype Result = Returned(report:Report) | Raised(reason:Failure)
  ghost function DefaultRequest(host:string, xs:seq<Assignment>):Request { Request(host,xs,true,false) }
  ghost predicate Requires(r:Request) { r.site != "" && |r.assignments| > 0 && (forall i:int :: 0 <= i < |r.site| ==> r.site[i] != '/') }
  ghost predicate HasConflict(r:Request) { exists i:int :: 0 <= i < |r.assignments| && r.assignments[i].preference == -100 }
  ghost predicate Present(b:State,r:Request,i:int) { 0 <= i < |r.assignments| && PKey(r.site,b.account,r.assignments[i].paperId) in b.listed }
  ghost function Prior(b:State,r:Request,i:int):Pref { if 0 <= i < |r.assignments| && PKey(r.site,b.account,r.assignments[i].paperId) in b.prefs then b.prefs[PKey(r.site,b.account,r.assignments[i].paperId)] else Unset }
  ghost predicate Different(b:State,r:Request,i:int) { Present(b,r,i) && Prior(b,r,i) != Bid(r.assignments[i].preference) }
  ghost predicate AnyListed(b:State,r:Request) { exists i:int :: 0 <= i < |r.assignments| && Present(b,r,i) }
  ghost predicate AnyDifferent(b:State,r:Request) { exists i:int :: 0 <= i < |r.assignments| && Different(b,r,i) }
  ghost predicate AppliedAt(e:Effects,i:int) { exists j:int :: 0 <= j < |e.attempts| && e.attempts[j].index == i && e.attempts[j].outcome.Applied? }
  ghost predicate RefusedAt(e:Effects,i:int) { exists j:int :: 0 <= j < |e.attempts| && e.attempts[j].index == i && e.attempts[j].outcome.Refused? }
  ghost predicate AttemptPlan(b:State,r:Request,e:Effects) {
    (r.dryRun ==> e.attempts == []) &&
    (forall j:int :: 0 <= j < |e.attempts| ==> e.attempts[j].index < |r.assignments| && Different(b,r,e.attempts[j].index) && (e.attempts[j].outcome.Refused? ==> e.attempts[j].outcome.message != "")) &&
    (forall j:int,k:int :: 0 <= j < |e.attempts| && 0 <= k < |e.attempts| && e.attempts[j].index == e.attempts[k].index ==> j == k) &&
    (!r.dryRun ==> (forall i:int :: 0 <= i < |r.assignments| ==> (Different(b,r,i) <==> (exists j:int :: 0 <= j < |e.attempts| && e.attempts[j].index == i))))
  }
  ghost predicate WrittenKey(b:State,r:Request,e:Effects,k:PKey) { exists j:int :: 0 <= j < |e.attempts| && e.attempts[j].index < |r.assignments| && e.attempts[j].outcome.Applied? && k == PKey(r.site,b.account,r.assignments[e.attempts[j].index].paperId) }
  ghost predicate StateFrame(b:State,a:State,r:Request,e:Effects) {
    a.account == b.account && a.listed == b.listed && a.signedIn == b.signedIn && a.csrfReady == b.csrfReady &&
    (forall k:PKey ::
       (WrittenKey(b,r,e,k) ==> k in a.prefs && (exists j:int :: 0 <= j < |e.attempts| && e.attempts[j].index < |r.assignments| && e.attempts[j].outcome.Applied? && k == PKey(r.site,b.account,r.assignments[e.attempts[j].index].paperId) && a.prefs[k] == Bid(r.assignments[e.attempts[j].index].preference))) &&
       (!WrittenKey(b,r,e,k) ==> (k in a.prefs <==> k in b.prefs) && (k in b.prefs ==> a.prefs[k] == b.prefs[k])))
  }
  ghost predicate MemberAt(xs:seq<Change>,i:int) { exists j:int :: 0 <= j < |xs| && xs[j].index == i }
  ghost predicate UniqueEntries(xs:seq<Change>) { forall j:int,k:int :: 0 <= j < |xs| && 0 <= k < |xs| && xs[j].index == xs[k].index ==> j == k }
  ghost predicate Matches(b:State,r:Request,x:Change) { x.index < |r.assignments| && x.paper == r.assignments[x.index].paperId && x.previous == Prior(b,r,x.index) && x.desired == Bid(r.assignments[x.index].preference) }
  ghost predicate Sections(b:State,r:Request,e:Effects,s:Report) {
    s.before == seq(|r.assignments|, i requires 0 <= i < |r.assignments| => Change(i,r.assignments[i].paperId,Prior(b,r,i),Prior(b,r,i),true,"")) &&
    UniqueEntries(s.changed) && UniqueEntries(s.unchangedEntries) && UniqueEntries(s.failed) &&
    (forall x:Change :: x in s.changed ==> Matches(b,r,x) && x.ok && x.error == "" && Different(b,r,x.index) && (r.dryRun || AppliedAt(e,x.index))) &&
    (forall x:Change :: x in s.unchangedEntries ==> Matches(b,r,x) && x.ok && x.error == "" && Present(b,r,x.index) && !Different(b,r,x.index)) &&
    (forall x:Change :: x in s.failed ==> Matches(b,r,x) && !x.ok && x.error != "" && ((!Present(b,r,x.index) && x.error == "not on this account's preference list") || (!r.dryRun && RefusedAt(e,x.index) && (exists j:int :: 0 <= j < |e.attempts| && e.attempts[j].index == x.index && e.attempts[j].outcome.Refused? && x.error == e.attempts[j].outcome.message)))) &&
    (forall i:int :: 0 <= i < |r.assignments| ==>
                       (MemberAt(s.changed,i) <==> (Different(b,r,i) && (r.dryRun || AppliedAt(e,i)))) &&
                       (MemberAt(s.unchangedEntries,i) <==> (Present(b,r,i) && !Different(b,r,i))) &&
                       (MemberAt(s.failed,i) <==> (!Present(b,r,i) || (!r.dryRun && RefusedAt(e,i)))))
  }
  ghost function MissingIndices(b:State,r:Request):set<int> { set i:int | 0 <= i < |r.assignments| && !Present(b,r,i) :: i }
  ghost predicate TallyMatches(b:State,r:Request,s:Report) {
    "requested" in s.tally && s.tally["requested"] == |r.assignments| &&
    "already_correct" in s.tally && s.tally["already_correct"] == |s.unchangedEntries| &&
    "written" in s.tally && s.tally["written"] == (if r.dryRun then 0 else |s.changed|) &&
    "missing_from_list" in s.tally && s.tally["missing_from_list"] == |MissingIndices(b,r)| &&
    (r.dryRun ==> "would_change" in s.tally && s.tally["would_change"] == |s.changed|) &&
    (!r.dryRun ==> "failed" in s.tally && s.tally["failed"] == |s.failed|)
  }
  ghost predicate Contract(r:Request,b:State,a:State,out:Result,e:Effects) {
    e.authorLookups == [] &&
    (if !Requires(r) then out == Raised(InvalidInput) && a == b && e.attempts == []
     else if HasConflict(r) && !r.allowConflict then out == Raised(ConflictRefused) && a == b && e.attempts == []
     else if !b.signedIn then out == Raised(AuthenticationRequired) && a == b && e.attempts == []
     else if !AnyListed(b,r) then out == Raised(NoListedPapers) && a == b && e.attempts == []
     else if !r.dryRun && AnyDifferent(b,r) && !b.csrfReady then out == Raised(AuthenticationRequired) && a == b && e.attempts == []
     else out.Returned? && out.report.site == r.site && out.report.dryRun == r.dryRun && AttemptPlan(b,r,e) && Sections(b,r,e,out.report) && TallyMatches(b,r,out.report) && StateFrame(b,a,r,e))
  }
}
