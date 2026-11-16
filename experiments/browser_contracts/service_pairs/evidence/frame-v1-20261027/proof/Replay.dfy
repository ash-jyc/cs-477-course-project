include "ServiceCheck.dfy"
method Main() {
var f_confined := ServiceCheck.FrameComparison(true,true,false,{"new-draft"},["new-draft"]);
print "confined:", ServiceCheck.Clause(f_confined), "\n";
var f_outside := ServiceCheck.FrameComparison(true,true,false,{"new-draft"},["old-draft"]);
print "outside:", ServiceCheck.Clause(f_outside), "\n";
var f_outside_with_gap := ServiceCheck.FrameComparison(false,true,true,{"new-draft"},["old-draft"]);
print "outside_with_gap:", ServiceCheck.Clause(f_outside_with_gap), "\n";
var f_gap := ServiceCheck.FrameComparison(false,true,false,{"new-draft"},["new-draft"]);
print "gap:", ServiceCheck.Clause(f_gap), "\n";
var f_unresolved_target := ServiceCheck.FrameComparison(true,true,true,{"new-draft"},["new-draft"]);
print "unresolved_target:", ServiceCheck.Clause(f_unresolved_target), "\n";
var f_unbound := ServiceCheck.FrameComparison(true,false,false,{"new-draft"},["new-draft"]);
print "unbound:", ServiceCheck.Clause(f_unbound), "\n";
var f_empty_complete := ServiceCheck.FrameComparison(true,true,false,{"new-draft"},[]);
print "empty_complete:", ServiceCheck.Clause(f_empty_complete), "\n";
var f_empty_incomplete := ServiceCheck.FrameComparison(false,true,false,{"new-draft"},[]);
print "empty_incomplete:", ServiceCheck.Clause(f_empty_incomplete), "\n";
var f_read_only_violation := ServiceCheck.FrameComparison(true,true,false,{},["new-draft"]);
print "read_only_violation:", ServiceCheck.Clause(f_read_only_violation), "\n";
}