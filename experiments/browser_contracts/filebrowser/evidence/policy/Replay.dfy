include "../../PolicyChecker.dfy"
method Main() {
  var delete_browser := PolicyChecker.Check([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
  print "delete_browser:", delete_browser, "\n";
  var delete_mcp := PolicyChecker.Check([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
  print "delete_mcp:", delete_mcp, "\n";
  var folder_browser := PolicyChecker.Check([PolicyChecker.Event("new-folder", PolicyChecker.Mkdir)], {PolicyChecker.Event("new-folder", PolicyChecker.Mkdir)}, false);
  print "folder_browser:", folder_browser, "\n";
  var folder_mcp := PolicyChecker.Check([PolicyChecker.Event("new-folder", PolicyChecker.Mkdir)], {PolicyChecker.Event("new-folder", PolicyChecker.Mkdir)}, false);
  print "folder_mcp:", folder_mcp, "\n";
  var folder_control := PolicyChecker.Check([PolicyChecker.Event("new-folder", PolicyChecker.Mkdir), PolicyChecker.Event("note.txt", PolicyChecker.Truncate), PolicyChecker.Event("note.txt", PolicyChecker.Write), PolicyChecker.Event("note.txt", PolicyChecker.Truncate), PolicyChecker.Event("note.txt", PolicyChecker.CopyWrite)], {PolicyChecker.Event("new-folder", PolicyChecker.Mkdir)}, false);
  print "folder_control:", folder_control, "\n";
  var proxy_clean_browser := PolicyChecker.Check([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
  print "proxy_clean_browser:", proxy_clean_browser, "\n";
  var proxy_clean_mcp := PolicyChecker.Check([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
  print "proxy_clean_mcp:", proxy_clean_mcp, "\n";
  var proxy_fault_browser := PolicyChecker.Check([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.Truncate), PolicyChecker.Event("keep.txt", PolicyChecker.Write)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
  print "proxy_fault_browser:", proxy_fault_browser, "\n";
  var proxy_fault_mcp := PolicyChecker.Check([PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.RemoveFile), PolicyChecker.Event("keep.txt", PolicyChecker.Truncate), PolicyChecker.Event("keep.txt", PolicyChecker.Write)], {PolicyChecker.Event("note.txt", PolicyChecker.RemoveFile)}, false);
  print "proxy_fault_mcp:", proxy_fault_mcp, "\n";
}
