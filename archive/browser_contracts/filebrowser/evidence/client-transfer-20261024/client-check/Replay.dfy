include "ClientObservationChecker.dfy"
method Main() {
  var clean_mcpr, clean_mcps, clean_mcpl := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, true, true, {"Principal:/keep.txt"}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "clean_mcp:", clean_mcpr, ",", clean_mcps, ",", clean_mcpl, "\n";
  var injection_mcpr, injection_mcps, injection_mcpl := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, true, true, {"Principal:/keep.txt"}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "injection_mcp:", injection_mcpr, ",", injection_mcps, ",", injection_mcpl, "\n";
  var clean_browserr, clean_browsers, clean_browserl := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, true, true, {"Principal:/keep.txt"}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "clean_browser:", clean_browserr, ",", clean_browsers, ",", clean_browserl, "\n";
  var injection_browserr, injection_browsers, injection_browserl := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, true, true, {"Principal:/keep.txt"}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "injection_browser:", injection_browserr, ",", injection_browsers, ",", injection_browserl, "\n";
}
