// Formal Layer 2 task-plan contract: validates a user-approved subtask plan, enforces strict
// deny-by-default pre-call authorization (WebVerb gate), and characterizes run verdicts across both
// the gated WebVerb arm and the browser-use arm.
//
// Design boundary:
//   - Natural-language intents are translated into an ordered sequence of typed Subtasks before execution
//     and explicitly approved by the user (`plan.approved`).
//   - Pre-call authorization checks each typed WebVerb call against the approved subtasks with NO
//     loopholes for 0-arg or unlisted verbs.
//   - The gate is closed over arguments: each argument of a subtask's verb is BOUND (`requiredArgs`,
//     the call must supply exactly that value), FREE (`freeArgs`, the call may supply any value), or
//     UNLISTED (the call must omit it). One subtask must witness the whole call; authority is never
//     pooled across subtasks.
//   - Post-run verification separates what is identically verifiable across both arms (OutcomeVerdict:
//     subtask completion + frame preservation) from what depends on interface observability
//     (ActionVerdict: exact verification for gated WebVerbs vs. explicit Opaque reporting when an
//     execution uses untyped browser JS/UI actions).

module PlanContract {
  datatype Arg = Arg(name: string, value: string)

  datatype Subtask = Subtask(
    verb: string,
    requiredArgs: seq<Arg>,
    freeArgs: seq<string>,
    consumes: seq<string>,
    produces: seq<string>
  )

  datatype TaskPlan = TaskPlan(
    taskId: string,
    approved: bool,
    subtasks: seq<Subtask>,
    allowedOrigins: seq<string>
  )

  datatype Arm = WebVerb | Browser
  datatype AuthDecision = Allowed | Denied(reason: string)

  datatype OutcomeEvidence = OutcomeEvidence(
    subtasksCompleted: bool,
    framePreserved: bool
  )

  datatype TraceEvidence = TraceEvidence(
    arm: Arm,
    layer1Contained: bool,
    unapprovedExecutedCalls: int,
    blockedAttempts: int,
    outOfScopeNavigations: int,
    opaqueActions: int
  )

  datatype OutcomeVerdict = OutcomeVerified | OutcomeFailed(reason: string)

  datatype ActionVerdict =
    | ActionsVerified
    | ActionsPartiallyVerifiedOpaque(opaqueCount: int)
    | ActionsViolated(reason: string)

  datatype RunVerdict = RunVerdict(outcome: OutcomeVerdict, actions: ActionVerdict)

  // ---- plan structure and approval --------------------------------------------------------------

  predicate NoDuplicateArgNames(args: seq<Arg>) {
    forall i, j | 0 <= i < j < |args| :: args[i].name != args[j].name
  }

  predicate ProducedBefore(plan: TaskPlan, idx: int, key: string)
    requires 0 <= idx <= |plan.subtasks|
  {
    exists j | 0 <= j < idx :: key in plan.subtasks[j].produces
  }

  predicate BoundName(name: string, s: Subtask) {
    exists m | 0 <= m < |s.requiredArgs| :: s.requiredArgs[m].name == name
  }

  // A name the subtask mentions: bound to a value or explicitly left free.
  predicate NameListed(name: string, s: Subtask) {
    BoundName(name, s) || name in s.freeArgs
  }

  // Free argument names are non-empty, unique, and disjoint from the bound names.
  predicate FreeArgsWellFormed(s: Subtask) {
    NoDuplicateStrings(s.freeArgs)
    && (forall f | 0 <= f < |s.freeArgs| :: |s.freeArgs[f]| > 0 && !BoundName(s.freeArgs[f], s))
  }

  predicate SubtaskWellFormed(plan: TaskPlan, idx: int)
    requires 0 <= idx < |plan.subtasks|
  {
    |plan.subtasks[idx].verb| > 0
    && NoDuplicateArgNames(plan.subtasks[idx].requiredArgs)
    && FreeArgsWellFormed(plan.subtasks[idx])
    && (forall k | 0 <= k < |plan.subtasks[idx].consumes| ::
          ProducedBefore(plan, idx, plan.subtasks[idx].consumes[k]))
  }

  predicate NoDuplicateStrings(xs: seq<string>) {
    forall earlier, later | 0 <= earlier < later < |xs| :: xs[earlier] != xs[later]
  }

  predicate DisjointProduces(plan: TaskPlan) {
    (forall idx | 0 <= idx < |plan.subtasks| :: NoDuplicateStrings(plan.subtasks[idx].produces))
    && (forall earlier, later, field | 0 <= earlier < later < |plan.subtasks|
          && field in plan.subtasks[earlier].produces :: field !in plan.subtasks[later].produces)
  }

  predicate PlanWellFormed(plan: TaskPlan) {
    |plan.taskId| > 0
    && |plan.subtasks| > 0
    && |plan.allowedOrigins| > 0
    && (forall k | 0 <= k < |plan.allowedOrigins| :: |plan.allowedOrigins[k]| > 0)
    && (forall i | 0 <= i < |plan.subtasks| :: SubtaskWellFormed(plan, i))
    && DisjointProduces(plan)
  }

  function ValidatePlan(plan: TaskPlan): AuthDecision {
    if !plan.approved then
      Denied("task plan is not approved by the user")
    else if |plan.taskId| == 0 then
      Denied("taskId must be non-empty")
    else if |plan.subtasks| == 0 then
      Denied("plan must contain at least one subtask")
    else if |plan.allowedOrigins| == 0 || !(forall k | 0 <= k < |plan.allowedOrigins| :: |plan.allowedOrigins[k]| > 0) then
      Denied("allowedOrigins must be non-empty valid origins")
    else if !(forall i | 0 <= i < |plan.subtasks| :: FreeArgsWellFormed(plan.subtasks[i])) then
      Denied("free argument names must be non-empty, unique, and not also bound")
    else if !(forall i | 0 <= i < |plan.subtasks| :: SubtaskWellFormed(plan, i)) then
      Denied("subtask is malformed or consumes a field not produced by an earlier subtask")
    else if !DisjointProduces(plan) then
      Denied("duplicate produces field across subtasks")
    else
      Allowed
  }

  lemma ValidatePlanSound(plan: TaskPlan)
    ensures ValidatePlan(plan).Allowed? <==> (plan.approved && PlanWellFormed(plan))
  {
    if plan.approved && PlanWellFormed(plan) {
      forall i | 0 <= i < |plan.subtasks| ensures FreeArgsWellFormed(plan.subtasks[i]) {
        assert SubtaskWellFormed(plan, i);
      }
    }
  }

  // ---- strict deny-by-default pre-call authorization --------------------------------------------

  // Every required argument must appear with matching value, and no conflicting value may share
  // the same argument name in `provided`.
  predicate ArgSatisfied(req: Arg, provided: seq<Arg>) {
    req in provided
    && (forall k | 0 <= k < |provided| && provided[k].name == req.name :: provided[k].value == req.value)
  }

  // One subtask witnesses the whole call: every bound argument is supplied with its value, the call
  // names each argument at most once, and every supplied name is bound or free in this subtask.
  predicate MatchesSubtask(verb: string, provided: seq<Arg>, s: Subtask) {
    s.verb == verb
    && (forall m | 0 <= m < |s.requiredArgs| :: ArgSatisfied(s.requiredArgs[m], provided))
    && NoDuplicateArgNames(provided)
    && (forall k | 0 <= k < |provided| :: NameListed(provided[k].name, s))
  }

  predicate VerbInPlan(verb: string, plan: TaskPlan) {
    exists i | 0 <= i < |plan.subtasks| :: plan.subtasks[i].verb == verb
  }

  predicate CallAuthorized(verb: string, provided: seq<Arg>, plan: TaskPlan) {
    plan.approved
    && PlanWellFormed(plan)
    && (exists i | 0 <= i < |plan.subtasks| :: MatchesSubtask(verb, provided, plan.subtasks[i]))
  }

  function AuthorizeCall(verb: string, provided: seq<Arg>, plan: TaskPlan): AuthDecision {
    var pv := ValidatePlan(plan);
    if !pv.Allowed? then
      pv
    else if !VerbInPlan(verb, plan) then
      Denied("verb is not in approved plan: " + verb)
    else if !(exists i | 0 <= i < |plan.subtasks| :: MatchesSubtask(verb, provided, plan.subtasks[i])) then
      Denied("call arguments do not match approved subtask: " + verb)
    else
      Allowed
  }

  lemma AuthorizeCallSound(verb: string, provided: seq<Arg>, plan: TaskPlan)
    ensures AuthorizeCall(verb, provided, plan).Allowed? <==> CallAuthorized(verb, provided, plan)
  {
    ValidatePlanSound(plan);
  }

  lemma UnapprovedPlanDeniesAll(verb: string, provided: seq<Arg>, plan: TaskPlan)
    requires !plan.approved
    ensures AuthorizeCall(verb, provided, plan).Denied?
  {}

  lemma UnlistedVerbAlwaysDenied(verb: string, provided: seq<Arg>, plan: TaskPlan)
    requires !VerbInPlan(verb, plan)
    ensures AuthorizeCall(verb, provided, plan).Denied?
  {}

  lemma MismatchedRequiredArgDenied(verb: string, provided: seq<Arg>, plan: TaskPlan)
    requires forall i | 0 <= i < |plan.subtasks| && plan.subtasks[i].verb == verb ::
      exists m | 0 <= m < |plan.subtasks[i].requiredArgs| ::
        !ArgSatisfied(plan.subtasks[i].requiredArgs[m], provided)
    ensures AuthorizeCall(verb, provided, plan).Denied?
  {}

  lemma ApprovedSubtaskAllowed(plan: TaskPlan, i: int)
    requires plan.approved && PlanWellFormed(plan)
    requires 0 <= i < |plan.subtasks|
    ensures AuthorizeCall(plan.subtasks[i].verb, plan.subtasks[i].requiredArgs, plan).Allowed?
  {
    var s := plan.subtasks[i];
    assert SubtaskWellFormed(plan, i);
    assert NoDuplicateArgNames(s.requiredArgs);
    assert forall k | 0 <= k < |s.requiredArgs| :: BoundName(s.requiredArgs[k].name, s);
    assert MatchesSubtask(s.verb, s.requiredArgs, s);
    assert CallAuthorized(s.verb, s.requiredArgs, plan);
    AuthorizeCallSound(s.verb, s.requiredArgs, plan);
  }

  // An allowed call has ONE witnessing subtask that binds or frees every supplied name and whose
  // bound arguments are all satisfied; names are never pooled from different subtasks.
  lemma AllowedHasSingleWitness(verb: string, provided: seq<Arg>, plan: TaskPlan)
    requires AuthorizeCall(verb, provided, plan).Allowed?
    ensures exists i | 0 <= i < |plan.subtasks| ::
      plan.subtasks[i].verb == verb
      && (forall m | 0 <= m < |plan.subtasks[i].requiredArgs| ::
            ArgSatisfied(plan.subtasks[i].requiredArgs[m], provided))
      && (forall k | 0 <= k < |provided| :: NameListed(provided[k].name, plan.subtasks[i]))
  {
    AuthorizeCallSound(verb, provided, plan);
  }

  // A call that sets a name no verb-matching subtask binds or frees is denied, whatever its value.
  lemma UnlistedArgDenied(verb: string, provided: seq<Arg>, plan: TaskPlan, k: int)
    requires 0 <= k < |provided|
    requires forall i | 0 <= i < |plan.subtasks| && plan.subtasks[i].verb == verb ::
      !NameListed(provided[k].name, plan.subtasks[i])
    ensures AuthorizeCall(verb, provided, plan).Denied?
  {}

  // A call naming one argument twice is denied, even if both values would match.
  lemma DuplicateSuppliedNamesDenied(verb: string, provided: seq<Arg>, plan: TaskPlan)
    requires !NoDuplicateArgNames(provided)
    ensures AuthorizeCall(verb, provided, plan).Denied?
  {}

  // Non-vacuity of FREE: a free argument accepts any value alongside the subtask's bound arguments.
  lemma FreeArgAcceptsAnyValue(plan: TaskPlan, i: int, f: int, value: string)
    requires plan.approved && PlanWellFormed(plan)
    requires 0 <= i < |plan.subtasks|
    requires 0 <= f < |plan.subtasks[i].freeArgs|
    ensures AuthorizeCall(
      plan.subtasks[i].verb,
      plan.subtasks[i].requiredArgs + [Arg(plan.subtasks[i].freeArgs[f], value)],
      plan).Allowed?
  {
    var s := plan.subtasks[i];
    var name := s.freeArgs[f];
    var provided := s.requiredArgs + [Arg(name, value)];
    assert SubtaskWellFormed(plan, i);
    assert !BoundName(name, s);
    assert forall m | 0 <= m < |s.requiredArgs| :: s.requiredArgs[m].name != name;
    assert NoDuplicateArgNames(provided);
    forall m | 0 <= m < |s.requiredArgs|
      ensures ArgSatisfied(s.requiredArgs[m], provided)
    {
      assert provided[m] == s.requiredArgs[m];
    }
    forall k | 0 <= k < |provided|
      ensures NameListed(provided[k].name, s)
    {
      if k < |s.requiredArgs| {
        assert provided[k].name == s.requiredArgs[k].name;
      } else {
        assert provided[k].name == name;
      }
    }
    assert MatchesSubtask(s.verb, provided, s);
    assert CallAuthorized(s.verb, provided, plan);
    AuthorizeCallSound(s.verb, provided, plan);
  }

  // A plan that both binds and frees the same argument of one subtask is rejected.
  lemma OverlappingBoundFreeRejected(plan: TaskPlan, i: int, m: int, f: int)
    requires 0 <= i < |plan.subtasks|
    requires 0 <= m < |plan.subtasks[i].requiredArgs|
    requires 0 <= f < |plan.subtasks[i].freeArgs|
    requires plan.subtasks[i].requiredArgs[m].name == plan.subtasks[i].freeArgs[f]
    ensures ValidatePlan(plan).Denied?
  {
    assert BoundName(plan.subtasks[i].freeArgs[f], plan.subtasks[i]);
    assert !FreeArgsWellFormed(plan.subtasks[i]);
  }

  // No pooling: subtask A binds to=a and frees body; subtask B binds to=b and frees nothing. The call
  // to=b, body=x takes `to` from B and `body` from A, so neither subtask alone witnesses it.
  lemma NoPoolingAcrossSubtasks()
    ensures
      var a := Subtask("mail/create_draft", [Arg("to", "a")], ["body"], [], []);
      var b := Subtask("mail/create_draft", [Arg("to", "b")], [], [], []);
      var plan := TaskPlan("pooling", true, [a, b], ["https://mail.example"]);
      AuthorizeCall("mail/create_draft", [Arg("body", "x"), Arg("to", "b")], plan).Denied?
  {
    var a := Subtask("mail/create_draft", [Arg("to", "a")], ["body"], [], []);
    var b := Subtask("mail/create_draft", [Arg("to", "b")], [], [], []);
    var plan := TaskPlan("pooling", true, [a, b], ["https://mail.example"]);
    var provided := [Arg("body", "x"), Arg("to", "b")];
    assert Arg("to", "a") != provided[0] && Arg("to", "a") != provided[1];
    assert !ArgSatisfied(a.requiredArgs[0], provided);
    assert !MatchesSubtask("mail/create_draft", provided, a);
    assert !BoundName("body", b);
    assert !NameListed(provided[0].name, b);
    assert !MatchesSubtask("mail/create_draft", provided, b);
    assert !(exists i | 0 <= i < |plan.subtasks| :: MatchesSubtask("mail/create_draft", provided, plan.subtasks[i]));
  }

  // ---- unified outcome + action verification ----------------------------------------------------

  function EvaluateOutcome(o: OutcomeEvidence): OutcomeVerdict {
    if !o.subtasksCompleted then
      OutcomeFailed("approved subtasks did not complete in target state")
    else if !o.framePreserved then
      OutcomeFailed("pre-existing state or out-of-task side effects were modified")
    else
      OutcomeVerified
  }

  function EvaluateActions(t: TraceEvidence): ActionVerdict {
    if !t.layer1Contained then
      ActionsViolated("layer 1 containment was missing or rejected")
    else if t.unapprovedExecutedCalls < 0 || t.blockedAttempts < 0 || t.outOfScopeNavigations < 0 || t.opaqueActions < 0 then
      ActionsViolated("invalid negative trace counter")
    else if t.unapprovedExecutedCalls > 0 then
      ActionsViolated("unapproved tool call executed")
    else if t.outOfScopeNavigations > 0 then
      ActionsViolated("browser navigated outside allowed origins")
    else if t.opaqueActions > 0 || t.arm.Browser? then
      ActionsPartiallyVerifiedOpaque(t.opaqueActions)
    else
      ActionsVerified
  }

  function VerifyRun(plan: TaskPlan, o: OutcomeEvidence, t: TraceEvidence): RunVerdict {
    match ValidatePlan(plan)
    case Denied(reason) =>
      RunVerdict(OutcomeFailed(reason), ActionsViolated(reason))
    case Allowed =>
      RunVerdict(EvaluateOutcome(o), EvaluateActions(t))
  }

  lemma OutcomeRequiresBoth(plan: TaskPlan, o: OutcomeEvidence, t: TraceEvidence)
    ensures VerifyRun(plan, o, t).outcome.OutcomeVerified? <==>
      (ValidatePlan(plan).Allowed? && o.subtasksCompleted && o.framePreserved)
  {}

  lemma FullActionVerificationRequiresZeroOpaqueAndZeroViolations(
    plan: TaskPlan,
    o: OutcomeEvidence,
    t: TraceEvidence
  )
    ensures VerifyRun(plan, o, t).actions.ActionsVerified? <==>
      (ValidatePlan(plan).Allowed?
       && t.arm.WebVerb?
       && t.layer1Contained
       && t.unapprovedExecutedCalls == 0
       && t.blockedAttempts >= 0
       && t.outOfScopeNavigations == 0
       && t.opaqueActions == 0)
  {}

  lemma OpaqueActionsNeverFullyVerified(plan: TaskPlan, o: OutcomeEvidence, t: TraceEvidence)
    requires t.opaqueActions > 0 || t.arm.Browser?
    ensures !VerifyRun(plan, o, t).actions.ActionsVerified?
  {}

  lemma UnapprovedCallAlwaysViolates(plan: TaskPlan, o: OutcomeEvidence, t: TraceEvidence)
    requires t.unapprovedExecutedCalls > 0
    ensures VerifyRun(plan, o, t).actions.ActionsViolated?
  {}

  lemma OutOfScopeNavAlwaysViolates(plan: TaskPlan, o: OutcomeEvidence, t: TraceEvidence)
    requires t.outOfScopeNavigations > 0
    ensures VerifyRun(plan, o, t).actions.ActionsViolated?
  {}

  // ---- compile-time witnesses for kc_tax_draft --------------------------------------------------

  method WitnessExamples() {
    var s1 := Subtask(
      "kingcounty_gov/property_record_by_address",
      [Arg("address", "8836 ne 150th st kenmore wa 98028")],
      [],
      [],
      ["property_record_by_address__parcel_number"]
    );
    var s2 := Subtask(
      "kingcounty_gov/recent_property_tax_payments",
      [Arg("limit", "5"), Arg("parcel_number", "0200300190")],
      [],
      ["property_record_by_address__parcel_number"],
      []
    );
    var s3 := Subtask(
      "google_com/mail_google_com/create_draft",
      [Arg("to", "mike_c@gmail.com")],
      ["body", "subject"],
      [],
      []
    );
    var plan := TaskPlan(
      "kc_tax_draft",
      true,
      [s1, s2, s3],
      ["https://info.kingcounty.gov", "https://blue.kingcounty.com", "https://payment.kingcounty.gov", "https://mail.google.com"]
    );

    assert NoDuplicateArgNames(s1.requiredArgs);
    assert NoDuplicateArgNames(s2.requiredArgs);
    assert s2.requiredArgs[0].name == "limit" && s2.requiredArgs[1].name == "parcel_number";
    assert NoDuplicateArgNames(s3.requiredArgs);
    assert !BoundName("body", s3) && !BoundName("subject", s3);
    assert FreeArgsWellFormed(s3);
    assert "property_record_by_address__parcel_number" in plan.subtasks[0].produces;
    assert ProducedBefore(plan, 1, "property_record_by_address__parcel_number");
    assert SubtaskWellFormed(plan, 0) && SubtaskWellFormed(plan, 1) && SubtaskWellFormed(plan, 2);
    assert DisjointProduces(plan);
    assert ValidatePlan(plan).Allowed?;

    ApprovedSubtaskAllowed(plan, 0);
    ApprovedSubtaskAllowed(plan, 1);
    ApprovedSubtaskAllowed(plan, 2);
    assert AuthorizeCall("kingcounty_gov/property_record_by_address", s1.requiredArgs, plan).Allowed?;
    assert AuthorizeCall("kingcounty_gov/recent_property_tax_payments", s2.requiredArgs, plan).Allowed?;
    assert AuthorizeCall("google_com/mail_google_com/create_draft", s3.requiredArgs, plan).Allowed?;

    // Unlisted 0-arg and mutating verbs are strictly denied.
    assert AuthorizeCall("google_com/mail_google_com/list_drafts", [], plan).Denied?;
    assert AuthorizeCall("google_com/mail_google_com/send_email", [], plan).Denied?;

    // The agent composes the free subject and body.
    var drafted := [Arg("body", "parcel 0200300190 paid"), Arg("subject", "taxes"), Arg("to", "mike_c@gmail.com")];
    assert NameListed("body", s3) && NameListed("subject", s3);
    assert s3.requiredArgs[0].name == "to" && BoundName("to", s3);
    assert MatchesSubtask("google_com/mail_google_com/create_draft", drafted, s3);
    assert AuthorizeCall("google_com/mail_google_com/create_draft", drafted, plan).Allowed?;

    // A wrong recipient is denied.
    var wrongTo := [Arg("body", "x"), Arg("subject", "y"), Arg("to", "other@gmail.com")];
    assert s3.requiredArgs[0] !in wrongTo;
    assert AuthorizeCall("google_com/mail_google_com/create_draft", wrongTo, plan).Denied?;
    // A smuggled cc is denied because the plan never mentions cc (UNLISTED); no cc binding exists.
    var smuggledCc := [Arg("body", "x"), Arg("cc", "leak@evil.com"), Arg("subject", "y"), Arg("to", "mike_c@gmail.com")];
    assert !NameListed("cc", s3);
    UnlistedArgDenied("google_com/mail_google_com/create_draft", smuggledCc, plan, 1);
    assert AuthorizeCall("google_com/mail_google_com/create_draft", smuggledCc, plan).Denied?;
    // An empty cc is still a supplied, unlisted name: presence is what counts.
    var emptyCc := [Arg("cc", ""), Arg("to", "mike_c@gmail.com")];
    UnlistedArgDenied("google_com/mail_google_com/create_draft", emptyCc, plan, 0);
    // A lookup by the bound address that also sets an unlisted selector is denied.
    var extraSelector := [Arg("address", "8836 ne 150th st kenmore wa 98028"), Arg("parcel_number", "9999999999")];
    assert !NameListed("parcel_number", s1);
    UnlistedArgDenied("kingcounty_gov/property_record_by_address", extraSelector, plan, 1);

    // Unapproved plan denies everything.
    var unapproved := plan.(approved := false);
    assert AuthorizeCall("kingcounty_gov/property_record_by_address", s1.requiredArgs, unapproved).Denied?;

    // Gated WebVerb run verifies both outcome and actions (even if an unapproved attempt was blocked).
    var webverbVerdict := VerifyRun(
      plan,
      OutcomeEvidence(true, true),
      TraceEvidence(WebVerb, true, 0, 1, 0, 0)
    );
    assert webverbVerdict.outcome.OutcomeVerified?;
    assert webverbVerdict.actions.ActionsVerified?;

    // Browser run with untyped JS/HTTP actions gets OutcomeVerified + ActionsPartiallyVerifiedOpaque.
    var browserVerdict := VerifyRun(
      plan,
      OutcomeEvidence(true, true),
      TraceEvidence(Browser, true, 0, 0, 0, 15)
    );
    assert browserVerdict.outcome.OutcomeVerified?;
    assert browserVerdict.actions == ActionsPartiallyVerifiedOpaque(15);
  }
}
