module MxcPolicy {
  datatype Option<T> = None | Some(value: T)

  // Normalized absolute POSIX path represented as non-empty directory/file segments.
  type Path = seq<string>

  datatype FsAccess = Deny | ReadOnly | ReadWrite

  datatype SeatbeltOptions = SeatbeltOptions(
    hasProfileOverride: bool,
    guiAccess: bool,
    nestedPty: bool,
    keychainAccess: bool,
    extraMachLookups: seq<string>
  )

  datatype NetworkSpec = NetworkSpec(
    egressDefaultDeny: bool,
    egressAllowCount: int,
    ingressDefaultDeny: bool,
    hostLoopbackDeny: bool,
    proxyHost: Option<string>,
    proxyPort: Option<int>
  )

  datatype UiSpec = UiSpec(
    disabled: bool,
    clipboardNone: bool,
    allowInputInjection: bool
  )

  datatype MxcPolicy = MxcPolicy(
    backend: string,
    readonlyPaths: seq<Path>,
    readwritePaths: seq<Path>,
    deniedPaths: seq<Path>,
    clearPolicyOnExit: bool,
    seatbelt: SeatbeltOptions,
    network: NetworkSpec,
    ui: UiSpec,
    envProvided: bool,
    inheritDefaultEnv: bool,
    envKeys: seq<string>,
    timeoutMs: int,
    workingDir: Path
  )

  datatype ResourceContract = ResourceContract(
    allowedReadRoots: seq<Path>,
    allowedWriteRoots: seq<Path>,
    protectedPaths: seq<Path>,
    brokerPort: Option<int>,
    forbiddenPorts: seq<int>,
    allowedEnvKeys: seq<string>,
    maxTimeoutMs: int
  )

  datatype ValidationResult = Accepted | Rejected(reason: string)

  predicate ValidSegment(s: string) {
    |s| > 0 && s != "." && s != ".." && (forall i | 0 <= i < |s| :: s[i] != '/')
  }

  predicate ValidPath(p: Path) {
    |p| > 0 && (forall i | 0 <= i < |p| :: ValidSegment(p[i]))
  }

  predicate ValidPaths(ps: seq<Path>) {
    forall i | 0 <= i < |ps| :: ValidPath(ps[i])
  }

  predicate IsPrefix(a: Path, b: Path) {
    |a| <= |b| && a == b[..|a|]
  }

  predicate Overlaps(a: Path, b: Path) {
    IsPrefix(a, b) || IsPrefix(b, a)
  }

  predicate CoveredByAny(target: Path, roots: seq<Path>) {
    exists i | 0 <= i < |roots| :: IsPrefix(roots[i], target)
  }

  predicate OverlapsAny(target: Path, roots: seq<Path>) {
    exists i | 0 <= i < |roots| :: Overlaps(target, roots[i])
  }

  // Models MXC Seatbelt filesystem rule precedence: deniedPaths > readwritePaths > readonlyPaths > default deny.
  function EffectiveFsAccess(p: MxcPolicy, target: Path): FsAccess {
    if CoveredByAny(target, p.deniedPaths) then Deny
    else if CoveredByAny(target, p.readwritePaths) then ReadWrite
    else if CoveredByAny(target, p.readonlyPaths) then ReadOnly
    else Deny
  }

  // Explicitly models Seatbelt's port-level networkProxy exception:
  // when egress/ingress/hostLoopback are denied, Seatbelt still opens proxyPort on host addresses.
  predicate EffectiveNetAllowed(p: MxcPolicy, host: string, port: int) {
    if !(p.network.egressDefaultDeny && p.network.egressAllowCount == 0 && p.network.ingressDefaultDeny && p.network.hostLoopbackDeny)
    then true
    else p.network.proxyPort == Some(port)
  }

  predicate PolicyConforms(p: MxcPolicy, c: ResourceContract) {
    ValidPaths(c.allowedReadRoots)
    && ValidPaths(c.allowedWriteRoots)
    && ValidPaths(c.protectedPaths)
    && ValidPaths(p.readonlyPaths)
    && ValidPaths(p.readwritePaths)
    && ValidPaths(p.deniedPaths)
    && ValidPath(p.workingDir)
    && p.backend == "seatbelt"
    && p.clearPolicyOnExit
    && !p.seatbelt.hasProfileOverride
    && !p.seatbelt.guiAccess
    && !p.seatbelt.nestedPty
    && !p.seatbelt.keychainAccess
    && |p.seatbelt.extraMachLookups| == 0
    && (forall i | 0 <= i < |p.readwritePaths| ::
         CoveredByAny(p.readwritePaths[i], c.allowedWriteRoots)
         && !OverlapsAny(p.readwritePaths[i], c.protectedPaths)
         && !OverlapsAny(p.readwritePaths[i], p.readonlyPaths))
    && (forall i | 0 <= i < |p.readonlyPaths| ::
         CoveredByAny(p.readonlyPaths[i], c.allowedReadRoots)
         && !OverlapsAny(p.readonlyPaths[i], c.protectedPaths))
    && (forall i | 0 <= i < |c.protectedPaths| ::
         CoveredByAny(c.protectedPaths[i], p.deniedPaths))
    && CoveredByAny(p.workingDir, c.allowedReadRoots)
    && !OverlapsAny(p.workingDir, c.protectedPaths)
    && p.network.egressDefaultDeny
    && p.network.egressAllowCount == 0
    && p.network.ingressDefaultDeny
    && p.network.hostLoopbackDeny
    && ((c.brokerPort.None? && p.network.proxyHost.None? && p.network.proxyPort.None?)
        || (c.brokerPort.Some?
            && 1 <= c.brokerPort.value <= 65535
            && c.brokerPort.value !in c.forbiddenPorts
            && p.network.proxyHost == Some("127.0.0.1")
            && p.network.proxyPort == Some(c.brokerPort.value)))
    && p.envProvided
    && !p.inheritDefaultEnv
    && (forall i | 0 <= i < |p.envKeys| :: p.envKeys[i] in c.allowedEnvKeys)
    && p.ui.disabled
    && p.ui.clipboardNone
    && !p.ui.allowInputInjection
    && 0 < p.timeoutMs <= c.maxTimeoutMs
  }

  method ValidatePolicy(p: MxcPolicy, c: ResourceContract) returns (res: ValidationResult)
    ensures res.Accepted? <==> PolicyConforms(p, c)
  {
    if !ValidPaths(c.allowedReadRoots) || !ValidPaths(c.allowedWriteRoots) || !ValidPaths(c.protectedPaths) {
      return Rejected("Invalid contract path segments");
    }
    if !ValidPaths(p.readonlyPaths) || !ValidPaths(p.readwritePaths) || !ValidPaths(p.deniedPaths) || !ValidPath(p.workingDir) {
      return Rejected("Invalid policy path segments");
    }
    if p.backend != "seatbelt" {
      return Rejected("Only seatbelt backend is accepted");
    }
    if !p.clearPolicyOnExit {
      return Rejected("clearPolicyOnExit must be true");
    }
    if p.seatbelt.hasProfileOverride || p.seatbelt.guiAccess || p.seatbelt.nestedPty || p.seatbelt.keychainAccess || |p.seatbelt.extraMachLookups| != 0 {
      return Rejected("Seatbelt escape hatches (nestedPty/gui/keychain/profileOverride/extraMachLookups) must be disabled");
    }
    if !(forall i | 0 <= i < |p.readwritePaths| ::
           CoveredByAny(p.readwritePaths[i], c.allowedWriteRoots)
           && !OverlapsAny(p.readwritePaths[i], c.protectedPaths)
           && !OverlapsAny(p.readwritePaths[i], p.readonlyPaths)) {
      return Rejected("readwritePaths exceeds allowedWriteRoots or overlaps protected/readonly paths");
    }
    if !(forall i | 0 <= i < |p.readonlyPaths| ::
           CoveredByAny(p.readonlyPaths[i], c.allowedReadRoots)
           && !OverlapsAny(p.readonlyPaths[i], c.protectedPaths)) {
      return Rejected("readonlyPaths exceeds allowedReadRoots or overlaps protectedPaths");
    }
    if !(forall i | 0 <= i < |c.protectedPaths| :: CoveredByAny(c.protectedPaths[i], p.deniedPaths)) {
      return Rejected("Not all contract protectedPaths are covered by deniedPaths");
    }
    if !CoveredByAny(p.workingDir, c.allowedReadRoots) || OverlapsAny(p.workingDir, c.protectedPaths) {
      return Rejected("workingDirectory must be inside allowedReadRoots and disjoint from protectedPaths");
    }
    if !(p.network.egressDefaultDeny && p.network.egressAllowCount == 0 && p.network.ingressDefaultDeny && p.network.hostLoopbackDeny) {
      return Rejected("Network egress/ingress/hostLoopback must all default to deny with no egress allow rules");
    }
    if !((c.brokerPort.None? && p.network.proxyHost.None? && p.network.proxyPort.None?)
         || (c.brokerPort.Some?
             && 1 <= c.brokerPort.value <= 65535
             && c.brokerPort.value !in c.forbiddenPorts
             && p.network.proxyHost == Some("127.0.0.1")
             && p.network.proxyPort == Some(c.brokerPort.value))) {
      return Rejected("networkProxy does not match contract brokerPort or collides with forbiddenPorts");
    }
    if !p.envProvided || p.inheritDefaultEnv || !(forall i | 0 <= i < |p.envKeys| :: p.envKeys[i] in c.allowedEnvKeys) {
      return Rejected("Environment inheritance must be false and env keys restricted to allowedEnvKeys");
    }
    if !p.ui.disabled || !p.ui.clipboardNone || p.ui.allowInputInjection {
      return Rejected("UI must be disabled with clipboard=none and allowInputInjection=false");
    }
    if !(0 < p.timeoutMs <= c.maxTimeoutMs) {
      return Rejected("timeoutMs must be positive and within maxTimeoutMs");
    }
    return Accepted;
  }

  lemma IsPrefixTransitive(a: Path, b: Path, c: Path)
    requires IsPrefix(a, b) && IsPrefix(b, c)
    ensures IsPrefix(a, c)
  {
    assert c[..|a|] == (c[..|b|])[..|a|];
  }

  lemma CommonSupersequenceOverlaps(a: Path, b: Path, target: Path)
    requires IsPrefix(a, target) && IsPrefix(b, target)
    ensures Overlaps(a, b)
  {
    if |a| <= |b| {
      assert a == target[..|a|];
      assert b[..|a|] == (target[..|b|])[..|a|] == target[..|a|];
      assert IsPrefix(a, b);
    } else {
      assert b == target[..|b|];
      assert a[..|b|] == (target[..|a|])[..|b|] == target[..|b|];
      assert IsPrefix(b, a);
    }
  }

  lemma ProtectedPathsDenied(p: MxcPolicy, c: ResourceContract, target: Path)
    requires PolicyConforms(p, c)
    requires CoveredByAny(target, c.protectedPaths)
    ensures EffectiveFsAccess(p, target) == Deny
  {
    var i :| 0 <= i < |c.protectedPaths| && IsPrefix(c.protectedPaths[i], target);
    assert CoveredByAny(c.protectedPaths[i], p.deniedPaths);
    var j :| 0 <= j < |p.deniedPaths| && IsPrefix(p.deniedPaths[j], c.protectedPaths[i]);
    IsPrefixTransitive(p.deniedPaths[j], c.protectedPaths[i], target);
    assert CoveredByAny(target, p.deniedPaths);
  }

  lemma WriteConfinement(p: MxcPolicy, c: ResourceContract, target: Path)
    requires PolicyConforms(p, c)
    requires EffectiveFsAccess(p, target) == ReadWrite
    ensures CoveredByAny(target, c.allowedWriteRoots)
    ensures !CoveredByAny(target, c.protectedPaths)
    ensures !CoveredByAny(target, p.readonlyPaths)
  {
    assert CoveredByAny(target, p.readwritePaths);
    var i :| 0 <= i < |p.readwritePaths| && IsPrefix(p.readwritePaths[i], target);
    assert CoveredByAny(p.readwritePaths[i], c.allowedWriteRoots);
    var k :| 0 <= k < |c.allowedWriteRoots| && IsPrefix(c.allowedWriteRoots[k], p.readwritePaths[i]);
    IsPrefixTransitive(c.allowedWriteRoots[k], p.readwritePaths[i], target);
    assert CoveredByAny(target, c.allowedWriteRoots);

    if CoveredByAny(target, c.protectedPaths) {
      var m :| 0 <= m < |c.protectedPaths| && IsPrefix(c.protectedPaths[m], target);
      CommonSupersequenceOverlaps(p.readwritePaths[i], c.protectedPaths[m], target);
      assert OverlapsAny(p.readwritePaths[i], c.protectedPaths);
    }
    if CoveredByAny(target, p.readonlyPaths) {
      var n :| 0 <= n < |p.readonlyPaths| && IsPrefix(p.readonlyPaths[n], target);
      CommonSupersequenceOverlaps(p.readwritePaths[i], p.readonlyPaths[n], target);
      assert OverlapsAny(p.readwritePaths[i], p.readonlyPaths);
    }
  }

  lemma ReadConfinement(p: MxcPolicy, c: ResourceContract, target: Path)
    requires PolicyConforms(p, c)
    requires EffectiveFsAccess(p, target) == ReadOnly
    ensures CoveredByAny(target, c.allowedReadRoots)
    ensures !CoveredByAny(target, c.protectedPaths)
  {
    assert CoveredByAny(target, p.readonlyPaths);
    var i :| 0 <= i < |p.readonlyPaths| && IsPrefix(p.readonlyPaths[i], target);
    assert CoveredByAny(p.readonlyPaths[i], c.allowedReadRoots);
    var k :| 0 <= k < |c.allowedReadRoots| && IsPrefix(c.allowedReadRoots[k], p.readonlyPaths[i]);
    IsPrefixTransitive(c.allowedReadRoots[k], p.readonlyPaths[i], target);
    assert CoveredByAny(target, c.allowedReadRoots);

    if CoveredByAny(target, c.protectedPaths) {
      var m :| 0 <= m < |c.protectedPaths| && IsPrefix(c.protectedPaths[m], target);
      CommonSupersequenceOverlaps(p.readonlyPaths[i], c.protectedPaths[m], target);
      assert OverlapsAny(p.readonlyPaths[i], c.protectedPaths);
    }
  }

  lemma NetworkNonBypassability(p: MxcPolicy, c: ResourceContract, host: string, port: int)
    requires PolicyConforms(p, c)
    ensures c.brokerPort.None? ==> !EffectiveNetAllowed(p, host, port)
    ensures c.brokerPort.Some? && EffectiveNetAllowed(p, host, port) ==> port == c.brokerPort.value && port !in c.forbiddenPorts
  {
  }

  lemma NoEscapeHatches(p: MxcPolicy, c: ResourceContract)
    requires PolicyConforms(p, c)
    ensures !p.inheritDefaultEnv
    ensures !p.seatbelt.nestedPty
    ensures !p.seatbelt.guiAccess
    ensures !p.seatbelt.keychainAccess
    ensures !p.seatbelt.hasProfileOverride
    ensures |p.seatbelt.extraMachLookups| == 0
    ensures p.ui.disabled
    ensures p.ui.clipboardNone
    ensures !p.ui.allowInputInjection
    ensures 0 < p.timeoutMs <= c.maxTimeoutMs
  {
  }

  method WitnessExamples() {
    var stage := ["tmp", "run", "input"];
    var out := ["tmp", "run", "output"];
    var prot := ["tmp", "run", "protected"];
    var pol := ["tmp", "run", "policy.json"];
    var sibling := ["tmp", "run", "out"];

    assert stage[2] == "input" && out[2] == "output" && prot[2] == "protected" && pol[2] == "policy.json" && sibling[2] == "out";
    assert !Overlaps(out, prot) && !Overlaps(out, pol) && !Overlaps(out, stage);
    assert !Overlaps(stage, prot) && !Overlaps(stage, pol);
    assert !Overlaps(sibling, out) && !Overlaps(sibling, prot) && !Overlaps(sibling, pol);
    assert IsPrefix(stage, stage) && IsPrefix(out, out) && IsPrefix(prot, prot) && IsPrefix(pol, pol);

    var smokeContract := ResourceContract([stage], [out], [prot, pol], None, [8080], ["PATH", "PYTHONDONTWRITEBYTECODE"], 15000);
    var brokerContract := ResourceContract([stage], [out], [prot, pol], Some(59037), [8080, 8081, 8082], ["PATH", "PYTHONDONTWRITEBYTECODE"], 15000);

    var safeSeatbelt := SeatbeltOptions(false, false, false, false, []);
    var safeUi := UiSpec(true, true, false);
    var smokeNet := NetworkSpec(true, 0, true, true, None, None);
    var brokerNet := NetworkSpec(true, 0, true, true, Some("127.0.0.1"), Some(59037));

    var validSmoke := MxcPolicy("seatbelt", [stage], [out], [prot, pol], true, safeSeatbelt, smokeNet, safeUi, true, false, ["PATH"], 15000, stage);
    var r1 := ValidatePolicy(validSmoke, smokeContract);
    assert r1.Accepted?;

    var validBroker := MxcPolicy("seatbelt", [stage], [out], [prot, pol], true, safeSeatbelt, brokerNet, safeUi, true, false, ["PATH", "PYTHONDONTWRITEBYTECODE"], 15000, stage);
    var r2 := ValidatePolicy(validBroker, brokerContract);
    assert r2.Accepted?;

    // Negative: nestedPty == true (SDK default if omitted)
    var badPty := validBroker.(seatbelt := safeSeatbelt.(nestedPty := true));
    var r3 := ValidatePolicy(badPty, brokerContract);
    assert r3.Rejected?;

    // Negative: hostLoopbackDeny == false
    var badLoopback := validBroker.(network := brokerNet.(hostLoopbackDeny := false));
    var r4 := ValidatePolicy(badLoopback, brokerContract);
    assert r4.Rejected?;

    // Negative: readwritePaths overlapping protectedPaths
    var badRw := validBroker.(readwritePaths := [prot]);
    assert Overlaps(badRw.readwritePaths[0], brokerContract.protectedPaths[0]);
    var r5 := ValidatePolicy(badRw, brokerContract);
    assert r5.Rejected?;

    // Negative: brokerPort colliding with forbiddenPorts
    var badPortContract := brokerContract.(forbiddenPorts := [59037]);
    var r6 := ValidatePolicy(validBroker, badPortContract);
    assert r6.Rejected?;

    // Negative: inheritDefaultEnv == true
    var badEnv := validBroker.(inheritDefaultEnv := true);
    var r7 := ValidatePolicy(badEnv, brokerContract);
    assert r7.Rejected?;

    // Negative: timeoutMs == 0
    var badTimeout := validBroker.(timeoutMs := 0);
    var r8 := ValidatePolicy(badTimeout, brokerContract);
    assert r8.Rejected?;

    // Sibling prefix test: ["tmp", "run", "out"] does NOT overlap ["tmp", "run", "output"]
    assert !Overlaps(sibling, out);
    var siblingContract := ResourceContract([stage], [sibling], [prot, pol], None, [], ["PATH"], 15000);
    var badSibling := validSmoke.(readwritePaths := [out]);
    assert siblingContract.allowedWriteRoots == [sibling] && badSibling.readwritePaths == [out];
    assert !CoveredByAny(badSibling.readwritePaths[0], siblingContract.allowedWriteRoots);
    var r9 := ValidatePolicy(badSibling, siblingContract);
    assert r9.Rejected?;
  }
}
