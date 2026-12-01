"""Layer 1 synthesis: an MXC Seatbelt policy.json and its ResourceContract, checked by src/MxcPolicy.dfy.

The verb-AST extraction and per-call Layer 2 gate bundle that used to live here are in archive/old_layer2_gate/.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shlex
import sys


def runtime_read_paths() -> set[str]:
    """Return minimal trusted Python runtime library paths required inside MXC Seatbelt."""
    paths = {
        str(Path(sys.base_prefix, "lib").resolve()),
        str(Path(sys.prefix, "lib").resolve()),
        str(Path(sys.executable).resolve()),
    }
    venv_config = Path(sys.prefix, "pyvenv.cfg")
    if venv_config.exists():
        paths.add(str(venv_config.resolve()))
    return paths


@dataclass(frozen=True, kw_only=True)
class ResourceBindings:
    """Run-specific resources authorized by the shared containment policy."""

    task_id: str
    stage_dir: Path
    output_dir: Path
    protected_paths: tuple[Path, ...]
    policy_path: Path
    worker_script: Path
    worker_input_path: Path
    broker_url: str | None
    forbidden_ports: tuple[int, ...] = (9222,)
    timeout_ms: int = 60000


def synthesize_layer1_policy(spec: ResourceBindings) -> tuple[dict, dict]:
    """Synthesize Layer 1 MXC policy.json and ResourceContract from ResourceBindings."""
    network: dict = {
        "egress": {"default": "deny"},
        "ingress": {"default": "deny", "hostLoopback": "deny"},
    }
    if spec.broker_url:
        network["runtimeConfig"] = {"networkProxy": spec.broker_url}
    denied = [str(p.resolve()) for p in spec.protected_paths]
    if str(spec.policy_path.resolve()) not in denied:
        denied.append(str(spec.policy_path.resolve()))
    read_roots = sorted(runtime_read_paths() | {str(spec.stage_dir.resolve())})
    policy = {
        "containment": {
            "type": "seatbelt",
            "config": {
                "nestedPty": False,
                "guiAccess": False,
                "keychainAccess": False,
            },
        },
        "command": shlex.join([
            str(Path(sys.executable).absolute()),
            "-I",
            str(spec.worker_script.resolve()),
            str(spec.worker_input_path.resolve()),
        ]),
        "workingDirectory": str(spec.stage_dir.resolve()),
        "timeoutMs": spec.timeout_ms,
        "environment": {"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"},
        "inheritDefaultEnvironment": False,
        "filesystem": {
            "readonlyPaths": read_roots,
            "readwritePaths": [str(spec.output_dir.resolve())],
            "deniedPaths": denied,
            "clearPolicyOnExit": True,
        },
        "network": network,
        "ui": {"disable": True, "clipboard": "none", "allowInputInjection": False},
    }
    broker_port = int(spec.broker_url.rsplit(":", 1)[1]) if spec.broker_url else None
    resource_contract = {
        "allowedReadRoots": read_roots,
        "allowedWriteRoots": [str(spec.output_dir.resolve())],
        "protectedPaths": denied,
        "brokerPort": broker_port,
        "forbiddenPorts": sorted(set(spec.forbidden_ports)),
        "allowedEnvKeys": ["PATH", "PYTHONDONTWRITEBYTECODE"],
        "maxTimeoutMs": spec.timeout_ms,
    }
    return policy, resource_contract
