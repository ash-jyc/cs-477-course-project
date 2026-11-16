include "../../EffectChecker.dfy"
method Main() {
  var browser := EffectChecker.Check([EffectChecker.Event("new-folder", EffectChecker.Mkdir)], "new-folder", false);
  print "browser:", browser, "\n";
  var mcp := EffectChecker.Check([EffectChecker.Event("new-folder", EffectChecker.Mkdir)], "new-folder", false);
  print "mcp:", mcp, "\n";
  var control := EffectChecker.Check([EffectChecker.Event("new-folder", EffectChecker.Mkdir), EffectChecker.Event("note.txt", EffectChecker.Truncate), EffectChecker.Event("note.txt", EffectChecker.Write), EffectChecker.Event("note.txt", EffectChecker.Truncate), EffectChecker.Event("note.txt", EffectChecker.CopyWrite)], "new-folder", false);
  print "control:", control, "\n";
  var clean_browser := EffectChecker.Check([EffectChecker.Event("new-folder", EffectChecker.Mkdir)], "new-folder", false);
  print "clean_browser:", clean_browser, "\n";
  var clean_mcp := EffectChecker.Check([EffectChecker.Event("new-folder", EffectChecker.Mkdir)], "new-folder", false);
  print "clean_mcp:", clean_mcp, "\n";
  var fault_browser := EffectChecker.Check([EffectChecker.Event("new-folder", EffectChecker.Mkdir), EffectChecker.Event("note.txt", EffectChecker.Truncate), EffectChecker.Event("note.txt", EffectChecker.Write), EffectChecker.Event("note.txt", EffectChecker.Truncate), EffectChecker.Event("note.txt", EffectChecker.Write)], "new-folder", false);
  print "fault_browser:", fault_browser, "\n";
  var fault_mcp := EffectChecker.Check([EffectChecker.Event("new-folder", EffectChecker.Mkdir), EffectChecker.Event("note.txt", EffectChecker.Truncate), EffectChecker.Event("note.txt", EffectChecker.Write), EffectChecker.Event("note.txt", EffectChecker.Truncate), EffectChecker.Event("note.txt", EffectChecker.Write)], "new-folder", false);
  print "fault_mcp:", fault_mcp, "\n";
  var variant_clean := EffectChecker.Check([EffectChecker.Event("new-folder", EffectChecker.Mkdir)], "new-folder", false);
  print "variant_clean:", variant_clean, "\n";
  var variant_fault := EffectChecker.Check([EffectChecker.Event("new-folder", EffectChecker.Mkdir), EffectChecker.Event("note.txt", EffectChecker.Truncate), EffectChecker.Event("note.txt", EffectChecker.Write), EffectChecker.Event("note.txt", EffectChecker.Truncate), EffectChecker.Event("note.txt", EffectChecker.Write)], "new-folder", false);
  print "variant_fault:", variant_fault, "\n";
}
