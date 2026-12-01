"""Layer 1 check before launch: every MXC policy the runner starts is first validated by the
Dafny model (src/MxcPolicy.dfy, via src/compiler.py) against a resource contract.

The contract states what the container may touch, independently of how the policy was written:
its read and write roots, the host paths it must never see, its single network peer, ports it
must not use, the environment keys it may receive, and a timeout bound. A policy that fails is
not launched.
"""
from __future__ import annotations

import json
from pathlib import Path

from src.compiler import verify_layer1_policy


def contract(*, read_roots: list[str], write_roots: list[str], protected: list[Path], broker_port: int,
             forbidden_ports: list[int], env_keys: list[str], max_timeout_ms: int) -> dict:
    return {
        "allowedReadRoots": sorted(set(read_roots) | set(write_roots)),  # a writable root is also readable
        "allowedWriteRoots": sorted(write_roots),
        "protectedPaths": sorted(str(p) for p in protected),
        "brokerPort": broker_port,
        "forbiddenPorts": sorted(set(forbidden_ports)),
        "allowedEnvKeys": sorted(env_keys),
        "maxTimeoutMs": max_timeout_ms,
    }


def validate(policy: dict, resource_contract: dict, receipt_path: Path, redact: dict[str, str] | None = None) -> None:
    """Raise PolicyValidationError if the Dafny validator rejects `policy`; otherwise write a receipt
    (contract + verdict, with `redact` substitutions applied) to `receipt_path`."""
    verdict = verify_layer1_policy(policy, resource_contract)
    text = json.dumps({"contract": resource_contract, "status": verdict["status"],
                       "dafny_version": verdict["dafny_version"], "model_sha256": verdict["model_sha256"]}, indent=2)
    for secret, label in (redact or {}).items():
        text = text.replace(secret, label)
    receipt_path.write_text(text + "\n", encoding="utf-8")
