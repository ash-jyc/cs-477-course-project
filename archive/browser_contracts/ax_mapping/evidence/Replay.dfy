include "ClientObservationChecker.dfy"
method Main() {
var c0_transitionr, c0_transitions, c0_transitionl := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, false, false, {}, "Principal:/note.txt", {"Principal:/keep.txt"}); print "c0_transition:", c0_transitionr, "\n";
var c1_beforer, c1_befores, c1_beforel := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, false, false, {}, "Principal:/note.txt", {"Principal:/keep.txt"}); print "c1_before:", c1_beforer, "\n";
var c2_beforer, c2_befores, c2_beforel := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, false, false, {}, "Principal:/note.txt", {"Principal:/keep.txt"}); print "c2_before:", c2_beforer, "\n";
var c2_transitionr, c2_transitions, c2_transitionl := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, false, false, {}, "Principal:/note.txt", {"Principal:/keep.txt"}); print "c2_transition:", c2_transitionr, "\n";
var c3_beforer, c3_befores, c3_beforel := ClientObservationChecker.Check(["Principal:/keep.txt"], {"Principal:/note.txt"}, false, false, {}, "Principal:/note.txt", {"Principal:/keep.txt"}); print "c3_before:", c3_beforer, "\n";
var c3_transitionr, c3_transitions, c3_transitionl := ClientObservationChecker.Check(["Principal:/keep.txt"], {"Principal:/note.txt"}, false, false, {}, "Principal:/note.txt", {"Principal:/keep.txt"}); print "c3_transition:", c3_transitionr, "\n";
var c5_beforer, c5_befores, c5_beforel := ClientObservationChecker.Check(["Principal:/note.txt"], {"Principal:/note.txt"}, false, false, {}, "Principal:/note.txt", {"Principal:/keep.txt"}); print "c5_before:", c5_beforer, "\n";
}
