include "PolicyChecker.dfy"
method Main() {
var clean_browsert := PolicyChecker.CheckTrace([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)});
var clean_browsere := PolicyChecker.CheckExecution([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
print "clean_browser:", clean_browsert, ",", clean_browsere, "\n";
var clean_mcpt := PolicyChecker.CheckTrace([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)});
var clean_mcpe := PolicyChecker.CheckExecution([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
print "clean_mcp:", clean_mcpt, ",", clean_mcpe, "\n";
var fault_browsert := PolicyChecker.CheckTrace([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.Truncate), PolicyChecker.Event("keep.txt", PolicyChecker.Write)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)});
var fault_browsere := PolicyChecker.CheckExecution([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.Truncate), PolicyChecker.Event("keep.txt", PolicyChecker.Write)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
print "fault_browser:", fault_browsert, ",", fault_browsere, "\n";
var fault_mcpt := PolicyChecker.CheckTrace([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.Truncate), PolicyChecker.Event("keep.txt", PolicyChecker.Write)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)});
var fault_mcpe := PolicyChecker.CheckExecution([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.Truncate), PolicyChecker.Event("keep.txt", PolicyChecker.Write)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
print "fault_mcp:", fault_mcpt, ",", fault_mcpe, "\n";
var control_emptyt := PolicyChecker.CheckTrace([], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)});
var control_emptye := PolicyChecker.CheckExecution([], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
print "control_empty:", control_emptyt, ",", control_emptye, "\n";
var control_completet := PolicyChecker.CheckTrace([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)});
var control_completee := PolicyChecker.CheckExecution([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, true);
print "control_complete:", control_completet, ",", control_completee, "\n";
var control_missing_effectt := PolicyChecker.CheckTrace([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)});
var control_missing_effecte := PolicyChecker.CheckExecution([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
print "control_missing_effect:", control_missing_effectt, ",", control_missing_effecte, "\n";
var control_forbiddent := PolicyChecker.CheckTrace([PolicyChecker.Event("keep.txt", PolicyChecker.Write)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)});
var control_forbiddene := PolicyChecker.CheckExecution([PolicyChecker.Event("keep.txt", PolicyChecker.Write)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
print "control_forbidden:", control_forbiddent, ",", control_forbiddene, "\n";
}
