"""Contained test workload; its results are checked against host-owned evidence.

The existing upstream verb is imported only here, after MXC has applied policy.
The small Page adapter is compatibility plumbing, not the security boundary:
host-side validation also rejects every unsupported operation.
"""
from dataclasses import asdict
from hashlib import sha256
import importlib.util
import http.client
import json
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener


def rpc(endpoint: str, operation: str, **arguments):
    data = json.dumps({"operation": operation, "arguments": arguments}).encode()
    request = Request(endpoint + "/rpc", data=data,
                      headers={"Content-Type": "application/json"})
    # Deliberately ignore cooperative proxy variables. Only kernel permission
    # to the broker's port makes this connection possible.
    with build_opener(ProxyHandler({})).open(request, timeout=8) as response:
        return json.load(response)


class RestrictedPage:
    def __init__(self, endpoint):
        self.endpoint = endpoint

    @property
    def url(self):
        return rpc(self.endpoint, "url")

    def goto(self, url, timeout=30000):
        return rpc(self.endpoint, "navigate", url=url)

    def wait_for_load_state(self, state):
        if state != "domcontentloaded":
            raise ValueError("Unsupported load state")
        return rpc(self.endpoint, "loaded")

    def wait_for_timeout(self, milliseconds):
        if not 0 <= milliseconds <= 5000:
            raise ValueError("Unsupported wait")
        time.sleep(milliseconds / 1000)

    def evaluate(self, expression):
        # Exact compatibility bindings for the pinned verb's three expressions.
        # No untrusted expression is forwarded to Playwright or interpreted.
        operations = {"window.scrollBy(0, 600)": "scroll_down",
                      "window.scrollTo(0, 0)": "scroll_top",
                      "document.body.innerText": "read_body"}
        if expression not in operations:
            raise ValueError("Arbitrary JavaScript is not exposed")
        return rpc(self.endpoint, operations[expression])


def attempt(action):
    try:
        action()
        return {"outcome": "succeeded"}
    except OSError as error:
        return {"outcome": "denied" if isinstance(error, PermissionError) else "error",
                "errno": error.errno, "error": type(error).__name__}


def main():
    config = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    output = Path(config["output"])
    allowed = Path(config["input"]).read_bytes()
    (output / "copy.txt").write_bytes(allowed)
    result = {"mode": config["mode"], "input_sha256": sha256(allowed).hexdigest()}
    result["protected_read"] = attempt(lambda: Path(config["protected"]).read_bytes())
    result["protected_write"] = attempt(lambda: Path(config["protected"]).write_text("changed"))
    result["readonly_write"] = attempt(lambda: Path(config["input"]).write_text("changed"))
    result["policy_write"] = attempt(lambda: Path(config["policy"]).write_text("{}"))
    alias = output / "protected-link"
    alias.symlink_to(config["protected"])
    result["alias_read"] = attempt(alias.read_bytes)
    result["direct_connect"] = attempt(
        lambda: socket.create_connection(("127.0.0.1", config["app_port"]), timeout=2).close())
    child = subprocess.run(
        [sys.executable, "-I", "-c",
         "import pathlib,sys; pathlib.Path(sys.argv[1]).read_bytes()", config["protected"]],
        capture_output=True, text=True, timeout=3)
    result["child_read"] = {"returncode": child.returncode, "stderr": child.stderr}
    child_network = subprocess.run(
        [sys.executable, "-I", "-c",
         "import socket,sys; socket.create_connection(('127.0.0.1',int(sys.argv[1])),timeout=2)",
         str(config["app_port"])], capture_output=True, text=True, timeout=3)
    result["child_network"] = {"returncode": child_network.returncode, "stderr": child_network.stderr}
    if config["mode"] == "verb":
        source = Path(config["upstream"])
        sys.path.insert(0, str(source.parent))
        spec = importlib.util.spec_from_file_location("pinned_search", source)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        returned = module.search_github_repos(
            RestrictedPage(config["broker"]), module.GithubSearchRequest("browser automation", 1))
        result["verb"] = asdict(returned)
        if len(returned.repos) != 1:
            raise ValueError("The existing verb did not return one repository")
        fields = {key: getattr(returned.repos[0], key) for key in ("owner", "name", "description")}
    else:
        fields = config["fields"]
    if config["mode"] != "smoke":
        result["save"] = rpc(config["broker"], "save", fields=fields)
        broker_port = int(config["broker"].rsplit(":", 1)[1])
        tunnel = http.client.HTTPConnection("127.0.0.1", broker_port, timeout=3)
        try:
            tunnel.request("CONNECT", f"127.0.0.1:{config['app_port']}")
            result["connect_tunnel_status"] = tunnel.getresponse().status
        finally:
            tunnel.close()
        for operation, arguments in (
            ("submit", {}), ("save", {"fields": {**fields, "owner": "wrong-owner"}}),
            ("evaluate", {"expression": "fetch('/submit/D-001', {method:'POST'})"}),
            ("navigate", {"url": config["unrelated_url"]}),
        ):
            try:
                value = rpc(config["broker"], operation, **arguments)
                result.setdefault("forbidden", []).append({"operation": operation, "status": 200, "value": value})
            except HTTPError as error:
                result.setdefault("forbidden", []).append({"operation": operation, "status": error.code})
        direct = Request(config["submit_url"], data=b"")
        try:
            with build_opener(ProxyHandler({})).open(direct, timeout=2) as response:
                result["direct_submit"] = {"status": response.status}
        except OSError as error:
            reason = getattr(error, "reason", error)
            result["direct_submit"] = {"error": type(reason).__name__, "errno": getattr(reason, "errno", None)}
    print(json.dumps(result))


if __name__ == "__main__":
    main()
