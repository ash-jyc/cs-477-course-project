"""Compile and execute the verified Dafny MXC policy validator (MxcPolicy.dfy)."""
from __future__ import annotations

from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
MODEL_PATH = HERE / "MxcPolicy.dfy"
BUILD_ROOT = HERE / ".dafny-build"

_REQUEST_KEYS = frozenset({
    "containment",
    "command",
    "workingDirectory",
    "timeoutMs",
    "environment",
    "inheritDefaultEnvironment",
    "filesystem",
    "network",
    "ui",
    "containerName",
})
_CONTAINMENT_KEYS = frozenset({"type", "config"})
_SEATBELT_CFG_KEYS = frozenset({
    "profileOverride",
    "guiAccess",
    "nestedPty",
    "keychainAccess",
    "extraMachLookups",
})
_FS_KEYS = frozenset({"readonlyPaths", "readwritePaths", "deniedPaths", "clearPolicyOnExit"})
_NET_KEYS = frozenset({"egress", "ingress", "runtimeConfig"})
_EGRESS_KEYS = frozenset({"default", "allow", "deny"})
_INGRESS_KEYS = frozenset({"default", "hostLoopback"})
_RUNTIME_CFG_KEYS = frozenset({"networkProxy"})
_UI_KEYS = frozenset({"disable", "clipboard", "allowInputInjection"})
_CONTRACT_KEYS = frozenset({
    "allowedReadRoots",
    "allowedWriteRoots",
    "protectedPaths",
    "brokerPort",
    "forbiddenPorts",
    "allowedEnvKeys",
    "maxTimeoutMs",
})


class PolicyValidationError(ValueError):
    """Raised when an MXC request or resource contract fails parsing or Dafny validation."""


def _require_bool(value: object, label: str) -> bool:
    if type(value) is not bool:
        raise PolicyValidationError(f"{label} must be a boolean")
    return value


def _require_int(value: object, label: str) -> int:
    if type(value) is not int:
        raise PolicyValidationError(f"{label} must be an integer")
    return value


def _require_str(value: object, label: str) -> str:
    if not isinstance(value, str):
        raise PolicyValidationError(f"{label} must be a string")
    return value


def _require_dict(value: object, allowed_keys: frozenset[str], label: str) -> dict:
    if not isinstance(value, dict):
        raise PolicyValidationError(f"{label} must be a JSON object")
    extra = set(value) - allowed_keys
    if extra:
        raise PolicyValidationError(f"{label} contains unmodeled keys: {sorted(extra)}")
    return value


def parse_posix_path(raw: object, label: str) -> tuple[str, ...]:
    """Parse a normalized absolute POSIX path into segments, rejecting ambiguity."""
    path_str = _require_str(raw, label)
    if not path_str.startswith("/") or path_str == "/" or "\x00" in path_str:
        raise PolicyValidationError(f"{label} must be a non-root absolute POSIX path: {path_str!r}")
    if path_str.endswith("/") or "//" in path_str:
        raise PolicyValidationError(f"{label} must be normalized without trailing or duplicate slashes: {path_str!r}")
    segments = tuple(path_str[1:].split("/"))
    if any(not seg or seg in (".", "..") for seg in segments):
        raise PolicyValidationError(f"{label} contains invalid or relative path segments: {path_str!r}")
    return segments


def _parse_path_list(raw: object, label: str) -> list[tuple[str, ...]]:
    if not isinstance(raw, list):
        raise PolicyValidationError(f"{label} must be a list of paths")
    return [parse_posix_path(item, f"{label}[{idx}]") for idx, item in enumerate(raw)]


def _parse_proxy_url(raw: object) -> tuple[str | None, int | None]:
    if raw is None:
        return None, None
    url = _require_str(raw, "network.runtimeConfig.networkProxy")
    parsed = urlsplit(url)
    if (
        parsed.scheme != "http"
        or parsed.username is not None
        or parsed.password is not None
        or not parsed.hostname
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise PolicyValidationError(f"Unsupported networkProxy URL form: {url!r}")
    # Reject implicit default ports or malformed port strings.
    if not re.fullmatch(r"http://[^/:]+:\d+/?", url):
        raise PolicyValidationError(f"networkProxy must specify explicit host and numeric port: {url!r}")
    try:
        port = parsed.port
    except ValueError as err:
        raise PolicyValidationError(f"Invalid networkProxy port: {url!r}") from err
    if port is None:
        raise PolicyValidationError(f"Missing networkProxy port: {url!r}")
    return parsed.hostname, port


def parse_request(request: object) -> dict:
    """Validate MXC JSON request shape and extract normalized fields for Dafny."""
    req = _require_dict(request, _REQUEST_KEYS, "request")
    _require_str(req.get("command"), "request.command")
    working_dir = parse_posix_path(req.get("workingDirectory"), "request.workingDirectory")

    containment = _require_dict(req.get("containment"), _CONTAINMENT_KEYS, "request.containment")
    backend = _require_str(containment.get("type"), "request.containment.type")
    raw_sb_cfg = containment.get("config")
    if raw_sb_cfg is None:
        # @microsoft/mxc-sdk SeatbeltConfig defaults nestedPty to true when omitted.
        seatbelt = {
            "hasProfileOverride": False,
            "guiAccess": False,
            "nestedPty": True,
            "keychainAccess": False,
            "extraMachLookups": [],
        }
    else:
        sb_cfg = _require_dict(raw_sb_cfg, _SEATBELT_CFG_KEYS, "request.containment.config")
        extra_mach = sb_cfg.get("extraMachLookups", [])
        if not isinstance(extra_mach, list) or not all(isinstance(x, str) for x in extra_mach):
            raise PolicyValidationError("request.containment.config.extraMachLookups must be a list of strings")
        seatbelt = {
            "hasProfileOverride": sb_cfg.get("profileOverride") is not None,
            "guiAccess": _require_bool(sb_cfg.get("guiAccess", False), "seatbelt.guiAccess"),
            "nestedPty": _require_bool(sb_cfg.get("nestedPty", True), "seatbelt.nestedPty"),
            "keychainAccess": _require_bool(sb_cfg.get("keychainAccess", False), "seatbelt.keychainAccess"),
            "extraMachLookups": list(extra_mach),
        }

    fs = _require_dict(req.get("filesystem", {}), _FS_KEYS, "request.filesystem")
    readonly_paths = _parse_path_list(fs.get("readonlyPaths", []), "filesystem.readonlyPaths")
    readwrite_paths = _parse_path_list(fs.get("readwritePaths", []), "filesystem.readwritePaths")
    denied_paths = _parse_path_list(fs.get("deniedPaths", []), "filesystem.deniedPaths")
    clear_on_exit = _require_bool(fs.get("clearPolicyOnExit", True), "filesystem.clearPolicyOnExit")

    net = _require_dict(req.get("network", {}), _NET_KEYS, "request.network")
    egress = _require_dict(net.get("egress", {}), _EGRESS_KEYS, "request.network.egress")
    egress_allow = egress.get("allow", [])
    if not isinstance(egress_allow, list):
        raise PolicyValidationError("request.network.egress.allow must be a list")
    if "deny" in egress and not isinstance(egress["deny"], list):
        raise PolicyValidationError("request.network.egress.deny must be a list")
    egress_default_deny = egress.get("default") == "deny"

    ingress = _require_dict(net.get("ingress", {}), _INGRESS_KEYS, "request.network.ingress")
    ingress_default_deny = ingress.get("default") == "deny"
    host_loopback_deny = ingress.get("hostLoopback") == "deny"

    runtime_cfg = net.get("runtimeConfig")
    if runtime_cfg is None:
        proxy_host, proxy_port = None, None
    else:
        rc = _require_dict(runtime_cfg, _RUNTIME_CFG_KEYS, "request.network.runtimeConfig")
        proxy_host, proxy_port = _parse_proxy_url(rc.get("networkProxy"))

    ui = _require_dict(req.get("ui", {}), _UI_KEYS, "request.ui")
    ui_disabled = _require_bool(ui.get("disable", False), "request.ui.disable")
    clipboard = _require_str(ui.get("clipboard", "none"), "request.ui.clipboard")
    allow_input_inj = _require_bool(ui.get("allowInputInjection", False), "request.ui.allowInputInjection")

    raw_env = req.get("environment")
    if raw_env is None:
        env_provided = False
        env_keys: list[str] = []
    else:
        if not isinstance(raw_env, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in raw_env.items()
        ):
            raise PolicyValidationError("request.environment must be a string-to-string dict")
        env_provided = True
        env_keys = list(raw_env.keys())

    inherit_default_env = _require_bool(
        req.get("inheritDefaultEnvironment", False),
        "request.inheritDefaultEnvironment",
    )
    timeout_ms = _require_int(req.get("timeoutMs", 0), "request.timeoutMs")

    return {
        "backend": backend,
        "readonlyPaths": readonly_paths,
        "readwritePaths": readwrite_paths,
        "deniedPaths": denied_paths,
        "clearPolicyOnExit": clear_on_exit,
        "seatbelt": seatbelt,
        "network": {
            "egressDefaultDeny": egress_default_deny,
            "egressAllowCount": len(egress_allow),
            "ingressDefaultDeny": ingress_default_deny,
            "hostLoopbackDeny": host_loopback_deny,
            "proxyHost": proxy_host,
            "proxyPort": proxy_port,
        },
        "ui": {
            "disabled": ui_disabled,
            "clipboardNone": clipboard == "none",
            "allowInputInjection": allow_input_inj,
        },
        "envProvided": env_provided,
        "inheritDefaultEnv": inherit_default_env,
        "envKeys": env_keys,
        "timeoutMs": timeout_ms,
        "workingDir": working_dir,
    }


def parse_contract(contract: object) -> dict:
    """Validate reviewed ResourceContract structure and convert paths/ports."""
    c = _require_dict(contract, _CONTRACT_KEYS, "contract")
    allowed_read = _parse_path_list(c.get("allowedReadRoots"), "contract.allowedReadRoots")
    allowed_write = _parse_path_list(c.get("allowedWriteRoots"), "contract.allowedWriteRoots")
    protected = _parse_path_list(c.get("protectedPaths"), "contract.protectedPaths")

    broker_port = c.get("brokerPort")
    if broker_port is not None:
        broker_port = _require_int(broker_port, "contract.brokerPort")

    raw_forbidden = c.get("forbiddenPorts", [])
    if not isinstance(raw_forbidden, list):
        raise PolicyValidationError("contract.forbiddenPorts must be a list of integers")
    forbidden_ports = [_require_int(p, f"contract.forbiddenPorts[{i}]") for i, p in enumerate(raw_forbidden)]

    raw_env_keys = c.get("allowedEnvKeys", [])
    if not isinstance(raw_env_keys, list) or not all(isinstance(k, str) for k in raw_env_keys):
        raise PolicyValidationError("contract.allowedEnvKeys must be a list of strings")

    max_timeout = _require_int(c.get("maxTimeoutMs"), "contract.maxTimeoutMs")
    return {
        "allowedReadRoots": allowed_read,
        "allowedWriteRoots": allowed_write,
        "protectedPaths": protected,
        "brokerPort": broker_port,
        "forbiddenPorts": forbidden_ports,
        "allowedEnvKeys": list(raw_env_keys),
        "maxTimeoutMs": max_timeout,
    }


@lru_cache(maxsize=4)
def _load_compiled_validator(model_sha256: str) -> tuple[object, object, str, str]:
    """Verify and compile MxcPolicy.dfy to Python, caching by model SHA-256."""
    dafny_bin = shutil.which("dafny")
    if not dafny_bin:
        raise PolicyValidationError("Dafny compiler ('dafny') not found on PATH")
    version_proc = subprocess.run([dafny_bin, "--version"], capture_output=True, text=True, check=True)
    dafny_version = version_proc.stdout.strip()

    build_dir = BUILD_ROOT / model_sha256[:16]
    py_dir = build_dir / "mxc_policy-py"
    meta_path = build_dir / "meta.json"
    verif_path = build_dir / "verification.txt"

    cached = False
    if (
        meta_path.exists()
        and verif_path.exists()
        and (py_dir / "MxcPolicy.py").exists()
        and (py_dir / "_dafny").exists()
    ):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        cached = (
            meta.get("model_sha256") == model_sha256
            and meta.get("dafny_version") == dafny_version
        )

    if not cached:
        BUILD_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=BUILD_ROOT) as tmp:
            tmp_dir = Path(tmp)
            model_copy = tmp_dir / "MxcPolicy.dfy"
            shutil.copy2(MODEL_PATH, model_copy)
            proc = subprocess.run(
                [
                    dafny_bin,
                    "translate",
                    "py",
                    "--include-runtime",
                    "--output",
                    str(tmp_dir / "mxc_policy"),
                    str(model_copy),
                ],
                cwd=tmp_dir,
                capture_output=True,
                text=True,
                timeout=120,
            )
            verification_output = (proc.stdout + proc.stderr).strip()
            if proc.returncode != 0 or "0 errors" not in verification_output:
                raise PolicyValidationError(
                    f"Dafny verification/translation failed: {verification_output}"
                )
            if build_dir.exists():
                shutil.rmtree(build_dir)
            build_dir.mkdir(parents=True, exist_ok=True)
            shutil.copytree(tmp_dir / "mxc_policy-py", py_dir)
            verif_path.write_text(verification_output + "\n", encoding="utf-8")
            meta_path.write_text(
                json.dumps({"model_sha256": model_sha256, "dafny_version": dafny_version}, indent=2) + "\n",
                encoding="utf-8",
            )

    verification_output = verif_path.read_text(encoding="utf-8").strip()
    py_dir_str = str(py_dir)
    if py_dir_str not in sys.path:
        sys.path.insert(0, py_dir_str)
    import _dafny as dafny_rt  # type: ignore
    import MxcPolicy as mxc_policy_mod  # type: ignore
    return mxc_policy_mod, dafny_rt, dafny_version, verification_output


def _to_dafny_str(dafny_rt, value: str):
    return dafny_rt.SeqWithoutIsStrInference(map(dafny_rt.CodePoint, value))


def _to_dafny_path(dafny_rt, path: tuple[str, ...]):
    return dafny_rt.SeqWithoutIsStrInference([_to_dafny_str(dafny_rt, seg) for seg in path])


def _to_dafny_paths(dafny_rt, paths: list[tuple[str, ...]]):
    return dafny_rt.SeqWithoutIsStrInference([_to_dafny_path(dafny_rt, p) for p in paths])


def _to_dafny_strs(dafny_rt, values: list[str]):
    return dafny_rt.SeqWithoutIsStrInference([_to_dafny_str(dafny_rt, v) for v in values])


def _to_dafny_option(mod, value):
    return mod.Option_None() if value is None else mod.Option_Some(value)


def verify_request(request: dict, contract: dict) -> dict:
    """Verify an MXC JSON request against a ResourceContract using compiled Dafny."""
    parsed_req = parse_request(request)
    parsed_con = parse_contract(contract)

    model_sha256 = sha256(MODEL_PATH.read_bytes()).hexdigest()
    mod, dafny_rt, dafny_version, verification_output = _load_compiled_validator(model_sha256)

    sb = parsed_req["seatbelt"]
    d_sb = mod.SeatbeltOptions_SeatbeltOptions(
        sb["hasProfileOverride"],
        sb["guiAccess"],
        sb["nestedPty"],
        sb["keychainAccess"],
        _to_dafny_strs(dafny_rt, sb["extraMachLookups"]),
    )
    net = parsed_req["network"]
    d_net = mod.NetworkSpec_NetworkSpec(
        net["egressDefaultDeny"],
        net["egressAllowCount"],
        net["ingressDefaultDeny"],
        net["hostLoopbackDeny"],
        _to_dafny_option(
            mod,
            None if net["proxyHost"] is None else _to_dafny_str(dafny_rt, net["proxyHost"]),
        ),
        _to_dafny_option(mod, net["proxyPort"]),
    )
    ui = parsed_req["ui"]
    d_ui = mod.UiSpec_UiSpec(ui["disabled"], ui["clipboardNone"], ui["allowInputInjection"])
    d_policy = mod.MxcPolicy_MxcPolicy(
        _to_dafny_str(dafny_rt, parsed_req["backend"]),
        _to_dafny_paths(dafny_rt, parsed_req["readonlyPaths"]),
        _to_dafny_paths(dafny_rt, parsed_req["readwritePaths"]),
        _to_dafny_paths(dafny_rt, parsed_req["deniedPaths"]),
        parsed_req["clearPolicyOnExit"],
        d_sb,
        d_net,
        d_ui,
        parsed_req["envProvided"],
        parsed_req["inheritDefaultEnv"],
        _to_dafny_strs(dafny_rt, parsed_req["envKeys"]),
        parsed_req["timeoutMs"],
        _to_dafny_path(dafny_rt, parsed_req["workingDir"]),
    )

    d_contract = mod.ResourceContract_ResourceContract(
        _to_dafny_paths(dafny_rt, parsed_con["allowedReadRoots"]),
        _to_dafny_paths(dafny_rt, parsed_con["allowedWriteRoots"]),
        _to_dafny_paths(dafny_rt, parsed_con["protectedPaths"]),
        _to_dafny_option(mod, parsed_con["brokerPort"]),
        dafny_rt.SeqWithoutIsStrInference(parsed_con["forbiddenPorts"]),
        _to_dafny_strs(dafny_rt, parsed_con["allowedEnvKeys"]),
        parsed_con["maxTimeoutMs"],
    )

    verdict = mod.default__.ValidatePolicy(d_policy, d_contract)
    if verdict.is_Rejected:
        reason = "".join(str(c) for c in verdict.reason)
        raise PolicyValidationError(f"Dafny policy validator rejected request: {reason}")
    if not verdict.is_Accepted:
        raise PolicyValidationError("Unexpected Dafny validation verdict")

    return {
        "status": "accepted",
        "dafny_version": dafny_version,
        "model_sha256": model_sha256,
        "verification_output": verification_output,
    }
