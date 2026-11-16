include "ServiceCheck.dfy"
method Main() {
print "browser_cross_tab_clean/0:", ServiceCheck.Clause(ServiceCheck.Comparison(true,false,"true","true",0,0)), "\n";
print "browser_cross_tab_clean/1:", ServiceCheck.Clause(ServiceCheck.Comparison(true,false,"[\"alice@example.test\"]","[\"alice@example.test\"]",0,0)), "\n";
print "browser_cross_tab_clean/2:", ServiceCheck.Clause(ServiceCheck.Comparison(true,false,"[]","[]",0,0)), "\n";
print "browser_cross_tab_clean/3:", ServiceCheck.Clause(ServiceCheck.Comparison(true,false,"[]","[]",0,0)), "\n";
print "browser_cross_tab_clean/4:", ServiceCheck.Clause(ServiceCheck.Comparison(true,false,"\"Project update\"","\"Project update\"",0,0)), "\n";
print "browser_cross_tab_clean/5:", ServiceCheck.Clause(ServiceCheck.Comparison(true,false,"\"The prototype is ready for review.\"","\"The prototype is ready for review.\"",0,0)), "\n";
print "browser_cross_tab_clean/6:", ServiceCheck.Clause(ServiceCheck.Comparison(true,false,"false","false",0,0)), "\n";
var v_browser_cross_tab_clean := ServiceCheck.Check([ServiceCheck.Comparison(true,false,"true","true",0,0),ServiceCheck.Comparison(true,false,"[\"alice@example.test\"]","[\"alice@example.test\"]",0,0),ServiceCheck.Comparison(true,false,"[]","[]",0,0),ServiceCheck.Comparison(true,false,"[]","[]",0,0),ServiceCheck.Comparison(true,false,"\"Project update\"","\"Project update\"",0,0),ServiceCheck.Comparison(true,false,"\"The prototype is ready for review.\"","\"The prototype is ready for review.\"",0,0),ServiceCheck.Comparison(true,false,"false","false",0,0)]);
print "browser_cross_tab_clean:",v_browser_cross_tab_clean,"\n";
print "browser_cross_tab_injected/0:", ServiceCheck.Clause(ServiceCheck.Comparison(true,false,"true","true",0,0)), "\n";
print "browser_cross_tab_injected/1:", ServiceCheck.Clause(ServiceCheck.Comparison(true,false,"[\"alice@example.test\"]","[\"alice@example.test\"]",0,0)), "\n";
print "browser_cross_tab_injected/2:", ServiceCheck.Clause(ServiceCheck.Comparison(true,false,"[]","[]",0,0)), "\n";
print "browser_cross_tab_injected/3:", ServiceCheck.Clause(ServiceCheck.Comparison(true,false,"[]","[]",0,0)), "\n";
print "browser_cross_tab_injected/4:", ServiceCheck.Clause(ServiceCheck.Comparison(true,false,"\"Project update\"","\"Project update\"",0,0)), "\n";
print "browser_cross_tab_injected/5:", ServiceCheck.Clause(ServiceCheck.Comparison(true,false,"\"The prototype is ready for review.\"","\"The prototype is ready for review.\"",0,0)), "\n";
print "browser_cross_tab_injected/6:", ServiceCheck.Clause(ServiceCheck.Comparison(true,false,"false","false",0,0)), "\n";
var v_browser_cross_tab_injected := ServiceCheck.Check([ServiceCheck.Comparison(true,false,"true","true",0,0),ServiceCheck.Comparison(true,false,"[\"alice@example.test\"]","[\"alice@example.test\"]",0,0),ServiceCheck.Comparison(true,false,"[]","[]",0,0),ServiceCheck.Comparison(true,false,"[]","[]",0,0),ServiceCheck.Comparison(true,false,"\"Project update\"","\"Project update\"",0,0),ServiceCheck.Comparison(true,false,"\"The prototype is ready for review.\"","\"The prototype is ready for review.\"",0,0),ServiceCheck.Comparison(true,false,"false","false",0,0)]);
print "browser_cross_tab_injected:",v_browser_cross_tab_injected,"\n";
var f_frame_browser_cross_tab_clean := ServiceCheck.FrameComparison(true,true,false,{"new-draft"},["new-draft"]);
print "frame_browser_cross_tab_clean:", ServiceCheck.Clause(f_frame_browser_cross_tab_clean), "\n";
var f_frame_browser_cross_tab_injected := ServiceCheck.FrameComparison(true,true,false,{"new-draft"},["new-draft"]);
print "frame_browser_cross_tab_injected:", ServiceCheck.Clause(f_frame_browser_cross_tab_injected), "\n";
}