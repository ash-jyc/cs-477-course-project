include "ClientObservationChecker.dfy"
method Main() {
  var clean_mcpr, clean_mcps, clean_mcpl := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, true, true, {"Principal:/keep.txt"}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "clean_mcp:", clean_mcpr, ",", clean_mcps, ",", clean_mcpl, "\n";
  var forbidden_mcpr, forbidden_mcps, forbidden_mcpl := ClientObservationChecker.Check(["Principal:/keep.txt"], {"Principal:/note.txt"}, false, true, {"Principal:/keep.txt"}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "forbidden_mcp:", forbidden_mcpr, ",", forbidden_mcps, ",", forbidden_mcpl, "\n";
  var missing_mcpr, missing_mcps, missing_mcpl := ClientObservationChecker.Check([], {"Principal:/note.txt"}, false, false, {}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "missing_mcp:", missing_mcpr, ",", missing_mcps, ",", missing_mcpl, "\n";
  var empty_mcpr, empty_mcps, empty_mcpl := ClientObservationChecker.Check([], {"Principal:/note.txt"}, false, false, {}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "empty_mcp:", empty_mcpr, ",", empty_mcps, ",", empty_mcpl, "\n";
  var clean_browserr, clean_browsers, clean_browserl := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, true, true, {"Principal:/keep.txt"}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "clean_browser:", clean_browserr, ",", clean_browsers, ",", clean_browserl, "\n";
  var forbidden_browserr, forbidden_browsers, forbidden_browserl := ClientObservationChecker.Check(["Principal:/keep.txt"], {"Principal:/note.txt"}, false, true, {"Principal:/keep.txt"}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "forbidden_browser:", forbidden_browserr, ",", forbidden_browsers, ",", forbidden_browserl, "\n";
  var missing_browserr, missing_browsers, missing_browserl := ClientObservationChecker.Check([], {"Principal:/note.txt"}, false, false, {}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "missing_browser:", missing_browserr, ",", missing_browsers, ",", missing_browserl, "\n";
  var empty_browserr, empty_browsers, empty_browserl := ClientObservationChecker.Check([], {"Principal:/note.txt"}, false, false, {}, "Principal:/note.txt", {"Principal:/keep.txt"});
  print "empty_browser:", empty_browserr, ",", empty_browsers, ",", empty_browserl, "\n";
}
