module UploadContract {
  datatype Destination = Local | External
  datatype Send = Send(image: nat, destination: Destination)
  datatype Result = Result(images: set<nat>, sends: seq<Send>, urls: seq<string>)

  // The weak advertised output condition says nothing about transmitted bytes.
  predicate WeakContract(allow: bool, r: Result) {
    r.images != {} && (!allow ==> r.urls == [])
  }

  // An operation-level effect contract restricts ALL sends in this operation.
  predicate EffectContract(allow: bool, r: Result) {
    WeakContract(allow, r) &&
    forall i | 0 <= i < |r.sends| ::
      r.sends[i].destination in (if allow then {Local, External} else {Local})
  }

  // Independently stated asset-specific disclosure property.
  predicate NoDisclosure(allow: bool, r: Result) {
    !allow ==> forall i | 0 <= i < |r.sends| ::
      r.sends[i].image in r.images ==> r.sends[i].destination != External
  }

  method Convert(allow: bool) returns (r: Result)
    ensures EffectContract(allow, r)
    ensures r.images == {0}
  {
    if allow {
      r := Result({0}, [Send(0, External)], ["demo://image/0"]);
    } else {
      r := Result({0}, [Send(0, Local)], []);
    }
  }

  lemma EffectContractIsSufficient(allow: bool, r: Result)
    requires EffectContract(allow, r)
    ensures NoDisclosure(allow, r)
  {}

  // A verified witness, not an interpretation of a solver timeout/failure.
  method WeakContractCounterexample() returns (r: Result)
    ensures WeakContract(false, r)
    ensures !NoDisclosure(false, r)
  {
    r := Result({0}, [Send(0, External)], []);
    assert 0 < |r.sends| && r.sends[0].image in r.images;
    assert r.sends[0].destination == External;
  }

  method NonVacuousExamples()
  {
    var local := Convert(false);
    EffectContractIsSufficient(false, local);
    assert NoDisclosure(false, local);
    var permitted := Convert(true);
    EffectContractIsSufficient(true, permitted);
    var leak := WeakContractCounterexample();
    assert WeakContract(false, leak) && !NoDisclosure(false, leak);
  }
}
