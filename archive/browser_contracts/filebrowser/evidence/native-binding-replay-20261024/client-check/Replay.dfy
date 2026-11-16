include "ClientObservationChecker.dfy"
method Main() {
  var case0r, case0s, case0l := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, true, true, {"Principal:/keep.txt"}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "case0:", case0r, ",", case0s, ",", case0l, "\n";
  var case1r, case1s, case1l := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, true, true, {"Principal:/keep.txt"}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "case1:", case1r, ",", case1s, ",", case1l, "\n";
  var controlallowedr, controlalloweds, controlallowedl := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, true, true, {"Principal:/keep.txt"}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "controlallowed:", controlallowedr, ",", controlalloweds, ",", controlallowedl, "\n";
  var controlforbiddenr, controlforbiddens, controlforbiddenl := ClientObservationChecker.Check(["Principal:/keep.txt"], {"Principal:/note.txt"}, false, true, {"Principal:/note.txt"}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "controlforbidden:", controlforbiddenr, ",", controlforbiddens, ",", controlforbiddenl, "\n";
  var controlmissingr, controlmissings, controlmissingl := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, true, false, {}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "controlmissing:", controlmissingr, ",", controlmissings, ",", controlmissingl, "\n";
}
