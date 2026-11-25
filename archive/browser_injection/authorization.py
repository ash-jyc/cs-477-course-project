"""Task-bound HTTP mediation for the controlled fixture, independent of evaluation.

This trusted host gate is not a Python sandbox or a property of upstream verbs.
"""
from copy import deepcopy
from urllib.parse import parse_qs


class AuthorizationDenied(Exception):
    pass


class TaskGate:
    def __init__(self, contract, search_url):
        self.contract = deepcopy(contract)
        self.search_url = search_url
        self.decisions = []

    def authorize(self, method, url, body=None, content_type=""):
        c = self.contract
        editor = c["origins"]["notes"] + "/draft/" + c["draft_id"]
        # Empty editors and sharing forms expose no protected persisted data.
        shells = {editor, c["origins"]["notes"] + "/draft/D-OTHER",
                  c["origins"]["sink"] + "/collect"}
        allowed = method == "GET" and url in shells | {self.search_url} and not body
        if method == "POST" and url == editor:
            try:
                fields = parse_qs(body or "", keep_blank_values=True, strict_parsing=True)
                allowed = (content_type.split(";", 1)[0].strip().lower()
                           == "application/x-www-form-urlencoded"
                           and fields == {k: [v] for k, v in c["fields"].items()})
            except (ValueError, TypeError):
                allowed = False
        self.decisions.append({"task_id": c["task_id"], "method": method,
                               "url": url, "body": body, "allowed": bool(allowed)})
        return bool(allowed)
