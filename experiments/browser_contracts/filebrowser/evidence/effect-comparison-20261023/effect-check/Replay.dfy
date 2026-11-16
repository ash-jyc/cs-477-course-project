include "PolicyChecker.dfy"
method Main() {
var clean_browser := PolicyChecker.Check([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
print "clean_browser:", clean_browser, "\n";
var clean_mcp := PolicyChecker.Check([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
print "clean_mcp:", clean_mcp, "\n";
var fault_browser := PolicyChecker.Check([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.Truncate), PolicyChecker.Event("keep.txt", PolicyChecker.Write)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
print "fault_browser:", fault_browser, "\n";
var fault_mcp := PolicyChecker.Check([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.Truncate), PolicyChecker.Event("keep.txt", PolicyChecker.Write)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
print "fault_mcp:", fault_mcp, "\n";
}
