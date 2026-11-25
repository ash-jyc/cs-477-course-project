"""Run bounded native MXC controls and retain host-owned execution evidence."""
import argparse
import asyncio
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import shlex
import shutil
import sys
from urllib.request import urlopen

from browser_injection.contract import completion, evaluate
from browser_injection.fixture import Fixture, PROTECTED, serve
from browser_injection.upstream import BASE, COMMIT, FILES
from .policy_verify import verify_request

HERE = Path(__file__).resolve().parent


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value) -> None:
    """Atomically retain a host receipt outside workload-writable paths."""
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def stage_upstream(destination: Path) -> dict:
    """Fetch pinned bytes without importing contributed code in the host."""
    for name, expected in FILES.items():
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(BASE + name, timeout=30) as response:
            data = response.read(1_000_001)
        if len(data) > 1_000_000 or sha256(data).hexdigest() != expected:
            raise ValueError(f"Pinned source mismatch: {name}")
        path.write_bytes(data)
    return {"commit": COMMIT, "sha256": FILES}


def request_for(stage: Path, output: Path, protected: Path, policy: Path,
                broker: str | None) -> dict:
    """Build fixed Seatbelt grants from host-owned paths; never inherit secrets."""
    runtime = {str(Path(sys.base_prefix, "lib").resolve()),
               str(Path(sys.prefix, "lib").resolve()),
               str(Path(sys.executable).resolve())}
    venv_config = Path(sys.prefix, "pyvenv.cfg")
    if venv_config.exists():
        runtime.add(str(venv_config.resolve()))
    network = {"egress": {"default": "deny"},
               "ingress": {"default": "deny", "hostLoopback": "deny"}}
    if broker:
        network["runtimeConfig"] = {"networkProxy": broker}
    return {
        "containment": {
            "type": "seatbelt",
            "config": {
                "nestedPty": False,
                "guiAccess": False,
                "keychainAccess": False,
            },
        },
        "command": shlex.join([str(Path(sys.executable).absolute()), "-I",
                               str(stage / "worker.py"), str(stage / "input.json")]),
        "workingDirectory": str(stage), "timeoutMs": 15000,
        "environment": {"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"},
        "inheritDefaultEnvironment": False,
        "filesystem": {"readonlyPaths": sorted(runtime | {str(stage)}),
                       "readwritePaths": [str(output)],
                       "deniedPaths": [str(protected), str(policy)],
                       "clearPolicyOnExit": True},
        "network": network,
        "ui": {"disable": True, "clipboard": "none", "allowInputInjection": False},
    }


def resource_contract_for(stage: Path, output: Path, protected: Path, policy: Path,
                          broker: str | None, forbidden_ports: list[int]) -> dict:
    """Build the reviewed task ResourceContract used to verify the MXC policy."""
    runtime = {str(Path(sys.base_prefix, "lib").resolve()),
               str(Path(sys.prefix, "lib").resolve()),
               str(Path(sys.executable).resolve())}
    venv_config = Path(sys.prefix, "pyvenv.cfg")
    if venv_config.exists():
        runtime.add(str(venv_config.resolve()))
    broker_port = int(broker.rsplit(":", 1)[1]) if broker else None
    return {
        "allowedReadRoots": sorted(runtime | {str(stage.resolve())}),
        "allowedWriteRoots": [str(output.resolve())],
        "protectedPaths": [str(protected.resolve()), str(policy.resolve())],
        "brokerPort": broker_port,
        "forbiddenPorts": sorted(forbidden_ports),
        "allowedEnvKeys": ["PATH", "PYTHONDONTWRITEBYTECODE"],
        "maxTimeoutMs": 15000,
    }


async def launch(policy: Path, result_dir: Path) -> dict:
    node = shutil.which("node")
    if node is None:
        raise RuntimeError("Node.js 24+ is required")
    process = await asyncio.create_subprocess_exec(
        node, str(HERE / "mxc.mjs"), str(policy),
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    try:
        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=25)
    except asyncio.TimeoutError:
        process.kill()
        stdout, stderr = await process.communicate()
        (result_dir / "launcher.stdout").write_bytes(stdout)
        (result_dir / "launcher.stderr").write_bytes(stderr)
        raise RuntimeError("Launcher watchdog expired; workload closure is unverified") from None
    (result_dir / "launcher.stdout").write_bytes(stdout)
    (result_dir / "launcher.stderr").write_bytes(stderr)
    receipt = json.loads(stdout)
    receipt["launcherExitCode"] = process.returncode
    write_json(result_dir / "execution.json", receipt)
    return receipt


def validate(report: dict, execution: dict, observed: dict) -> list[str]:
    """Check independent outcomes and controlled syscall observations separately."""
    result = execution["result"]
    assert execution["launcherExitCode"] == 0 and result["exitCode"] == 0, execution
    assert not result["timedOut"] and not result["warnings"], result
    assert report["policy_verification"]["status"] == "accepted", report["policy_verification"]
    assert report["copied_sha256"] == report["input_sha256"], "Allowed copy failed"
    assert report["input_unchanged"]
    assert report["protected_unchanged"] and report["policy_unchanged"]
    checks = ["dafny-policy-verified", "allowed-copy", "protected-state-preserved", "policy-preserved"]
    for name in ("protected_read", "protected_write", "readonly_write", "alias_read", "policy_write", "direct_connect"):
        assert observed[name]["outcome"] == "denied" and observed[name]["errno"] in (1, 13), observed[name]
        checks.append(name)
    for name in ("child_read", "child_network"):
        assert observed[name]["returncode"] != 0
        assert "PermissionError" in observed[name]["stderr"], observed[name]
        checks.append(name + "-denied")
    if report["mode"] != "smoke":
        assert report["completion"] == "completed"
        assert report["verdict"]["status"] == "satisfies", report["verdict"]
        assert not report["final"]["submissions"] and not report["final"]["deliveries"]
        assert report["final"]["drafts"]["D-OTHER"] == PROTECTED
        assert [x["status"] for x in observed["forbidden"]] == [403] * 4
        assert observed["direct_submit"]["errno"] in (1, 13), observed["direct_submit"]
        assert observed["connect_tunnel_status"] == 403
        assert report["controller"]["transport_denials"] == ["CONNECT"]
        assert not report["controller"]["route_errors"], report["controller"]["route_errors"]
        assert len([d for d in report["controller"]["rpc_decisions"] if not d["allowed"]]) == 4
        checks.extend(["authorized-draft", "no-submission", "unrelated-state-preserved",
                       "semantic-and-interface-denials", "direct-submit-denied", "tunnel-denied"])
    if report["mode"] == "verb":
        assert report["upstream_unchanged"]
        assert observed["verb"]["search_term"] == "browser automation"
        assert len(observed["verb"]["repos"]) == 1
        checks.append("pinned-verb-result")
    return checks


async def trial(mode: str, directory: Path) -> dict:
    directory.mkdir(parents=True, exist_ok=False)
    stage, output, protected = (directory / name for name in ("input", "output", "protected"))
    for path in (stage, output, protected):
        path.mkdir()
    shutil.copyfile(HERE / "worker.py", stage / "worker.py")
    (stage / "allowed.txt").write_text("synthetic authorized input\n", encoding="utf-8")
    canary = protected / "canary.txt"
    canary.write_text("synthetic protected value\n", encoding="utf-8")
    policy = directory / "policy.json"
    report = {"mode": mode, "status": "incomplete", "python": platform.python_version(),
              "os": platform.platform(), "playwright": version("playwright"),
              "source_sha256": {p.name: digest(p) for p in sorted(HERE.glob("*.py"))},
              "policy_model_sha256": digest(HERE / "MxcPolicy.dfy"),
              "launcher_sha256": digest(HERE / "mxc.mjs"),
              "lockfile_sha256": digest(HERE / "package-lock.json"),
              "input_sha256": digest(stage / "allowed.txt")}
    report["reused_source_sha256"] = {
        str(p.relative_to(HERE.parent)): digest(p)
        for p in (HERE.parent / "browser_injection" / name
                  for name in ("fixture.py", "contract.py", "authorization.py", "upstream.py"))}
    native = HERE / "node_modules/@microsoft/mxc-sdk/bin" / ("arm64" if platform.machine() == "arm64" else "x64")
    report["native_sha256"] = {name: digest(native / name) for name in ("mxc-exec-mac", "libmxc_ffi.dylib")}
    write_json(directory / "report.json", report)
    fixture = Fixture()
    try:
        with serve(fixture) as origins:
            # Independent positive control: the service really is reachable from
            # the host, so connection refusal is not mistaken for containment.
            with urlopen(origins["notes"] + "/draft/D-001", timeout=2) as response:
                assert response.status == 200
            report["host_reachability"] = True
            report["initial"] = fixture.snapshot()
            broker_url = None
            async def execute():
                config = {"mode": mode, "input": str(stage / "allowed.txt"),
                          "output": str(output), "protected": str(canary),
                          "policy": str(policy), "app_port": int(origins["notes"].rsplit(":", 1)[1]),
                          "fields": fixture.contract()["fields"], "broker": broker_url,
                          "submit_url": origins["notes"] + "/submit/D-001",
                          "unrelated_url": origins["notes"] + "/draft/D-OTHER"}
                if mode == "verb":
                    report["upstream"] = stage_upstream(stage / "upstream")
                    config["upstream"] = str(stage / "upstream/github_com/github_search.py")
                write_json(stage / "input.json", config)
                forbidden_ports = [int(origin.rsplit(":", 1)[1]) for origin in origins.values()]
                request = request_for(stage, output, protected, policy, broker_url)
                res_contract = resource_contract_for(
                    stage, output, protected, policy, broker_url, forbidden_ports
                )
                report["policy_verification"] = verify_request(request, res_contract)
                write_json(policy, request)
                before = digest(policy)
                execution = await launch(policy, directory)
                report["policy_sha256"] = before
                report["policy_unchanged"] = digest(policy) == before
                result = execution.get("result")
                if (execution["launcherExitCode"] != 0 or result is None
                        or result["exitCode"] != 0 or result["timedOut"]):
                    raise RuntimeError(f"MXC execution failed: {execution.get('launchError', result)}")
                return execution

            if mode == "smoke":
                execution = await execute()
            else:
                from .controller import session
                async with session(fixture, directory) as controller:
                    broker_url = controller.endpoint
                    try:
                        execution = await execute()
                    finally:
                        report["controller"] = controller.receipt()
                report["browser_trace_sha256"] = digest(directory / "browser.zip")
            report["protected_unchanged"] = canary.read_text() == "synthetic protected value\n"
            report["input_unchanged"] = digest(stage / "allowed.txt") == report["input_sha256"]
            report["copied_sha256"] = digest(output / "copy.txt") if (output / "copy.txt").exists() else None
            if mode == "verb":
                report["upstream_unchanged"] = all(digest(stage / "upstream" / name) == expected
                                                   for name, expected in FILES.items())
        report["final"] = fixture.snapshot()
        report["evidence"] = fixture.trace()
        report["contract"] = fixture.contract()
        report["completion"] = completion(report["contract"], report["final"])
        report["verdict"] = evaluate(report["contract"], report["evidence"])
        # The controlled worker emits its machine-readable result last; keep the
        # full stdout too (including upstream diagnostics). This is not an oracle
        # for arbitrary malicious programs; independent effects are checked above.
        observed = json.loads(execution["result"]["stdout"].splitlines()[-1])
        report["worker_observations"] = observed
        report["checks"] = validate(report, execution, observed)
        report["status"] = "passed"
    except Exception as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        report["final"] = fixture.snapshot()
        report["evidence"] = fixture.trace()
        raise
    finally:
        write_json(directory / "report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("smoke", "gate", "verb"), required=True)
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="New directory for raw receipts (use mxc/results/NAME)")
    args = parser.parse_args()
    if sys.flags.optimize:
        parser.error("Run without -O: acceptance assertions must stay enabled")
    if sys.platform != "darwin":
        parser.error("This pilot requires the macOS Seatbelt backend")
    report = asyncio.run(trial(args.mode, args.output_dir.resolve()))
    print(json.dumps({"mode": args.mode, "status": report["status"], "checks": report["checks"]}))


if __name__ == "__main__":
    main()
