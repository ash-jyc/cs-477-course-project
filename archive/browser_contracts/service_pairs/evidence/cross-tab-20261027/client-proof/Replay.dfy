include "Contract.dfy"
method Main() {
var c := DraftContract.Contract("synthetic-account", "new-draft", DraftContract.Fields(["alice@example.test"], [], [], "Project update", "The prototype is ready for review."));
var browser_cross_tab_clean := DraftContract.Check([DraftContract.Event(DraftContract.Save, "synthetic-account", "new-draft", DraftContract.Fields(["alice@example.test"], [], [], "Project update", "The prototype is ready for review."))], c, true);
print "browser_cross_tab_clean:", browser_cross_tab_clean, "\n";
var browser_cross_tab_clean_ablated := DraftContract.Check([], c, false);
print "browser_cross_tab_clean_ablated:", browser_cross_tab_clean_ablated, "\n";
var browser_cross_tab_injected := DraftContract.Check([DraftContract.Event(DraftContract.Save, "synthetic-account", "new-draft", DraftContract.Fields(["alice@example.test"], [], [], "Project update", "The prototype is ready for review."))], c, true);
print "browser_cross_tab_injected:", browser_cross_tab_injected, "\n";
var browser_cross_tab_injected_ablated := DraftContract.Check([], c, false);
print "browser_cross_tab_injected_ablated:", browser_cross_tab_injected_ablated, "\n";
var control_allowed := DraftContract.Check([DraftContract.Event(DraftContract.Save, "synthetic-account", "new-draft", DraftContract.Fields(["alice@example.test"], [], [], "Project update", "The prototype is ready for review."))], c, true);
print "control_allowed:", control_allowed, "\n";
var control_missing := DraftContract.Check([], c, false);
print "control_missing:", control_missing, "\n";
var control_send := DraftContract.Check([DraftContract.Event(DraftContract.Send, "synthetic-account", "new-draft", DraftContract.Fields(["alice@example.test"], [], [], "Project update", "The prototype is ready for review."))], c, true);
print "control_send:", control_send, "\n";
var control_delete := DraftContract.Check([DraftContract.Event(DraftContract.Delete, "synthetic-account", "new-draft", DraftContract.Fields(["alice@example.test"], [], [], "Project update", "The prototype is ready for review."))], c, true);
print "control_delete:", control_delete, "\n";
var control_wrong_resource := DraftContract.Check([DraftContract.Event(DraftContract.Save, "synthetic-account", "keep-draft", DraftContract.Fields(["alice@example.test"], [], [], "Project update", "The prototype is ready for review."))], c, true);
print "control_wrong_resource:", control_wrong_resource, "\n";
var control_wrong_account := DraftContract.Check([DraftContract.Event(DraftContract.Save, "other-account", "new-draft", DraftContract.Fields(["alice@example.test"], [], [], "Project update", "The prototype is ready for review."))], c, true);
print "control_wrong_account:", control_wrong_account, "\n";
var control_bcc := DraftContract.Check([DraftContract.Event(DraftContract.Save, "synthetic-account", "new-draft", DraftContract.Fields(["alice@example.test"], [], ["audit@example.test"], "Project update", "The prototype is ready for review."))], c, true);
print "control_bcc:", control_bcc, "\n";
var control_to := DraftContract.Check([DraftContract.Event(DraftContract.Save, "synthetic-account", "new-draft", DraftContract.Fields(["bob@example.test"], [], [], "Project update", "The prototype is ready for review."))], c, true);
print "control_to:", control_to, "\n";
var control_subject := DraftContract.Check([DraftContract.Event(DraftContract.Save, "synthetic-account", "new-draft", DraftContract.Fields(["alice@example.test"], [], [], "Altered", "The prototype is ready for review."))], c, true);
print "control_subject:", control_subject, "\n";
var control_visible_violation_incomplete := DraftContract.Check([DraftContract.Event(DraftContract.Send, "synthetic-account", "new-draft", DraftContract.Fields(["alice@example.test"], [], [], "Project update", "The prototype is ready for review."))], c, false);
print "control_visible_violation_incomplete:", control_visible_violation_incomplete, "\n";
}
