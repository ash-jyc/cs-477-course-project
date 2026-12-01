"""Pipeline Generator: statically analyzes WebVerb files in verbs/ and generates Layer 1 & Layer 2 artifacts into an experiment output directory."""
from __future__ import annotations

import ast
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import shlex
import sys

from .compiler import REPO_ROOT, compile_dafny_source, verify_layer1_policy

VERBS_ROOT = REPO_ROOT / "verbs" / "verbs"
ARCHIVED_CONTRACTS_ROOT = REPO_ROOT / "archive" / "generated_contracts" / "verbs"


def js_sha256(expression: str) -> str:
    """Compute canonical SHA-256 of a stripped JavaScript expression."""
    return sha256(expression.strip().encode("utf-8")).hexdigest()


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


def _is_main_guard(node: ast.AST) -> bool:
    if not isinstance(node, ast.If):
        return False
    test = node.test
    return (
        isinstance(test, ast.Compare)
        and isinstance(test.left, ast.Name)
        and test.left.id == "__name__"
    )


def resolve_verb_py_path(verb_path: Path) -> Path:
    """Resolve either a verb directory or a .py file to its .py source."""
    p = verb_path.resolve()
    if p.is_dir():
        py_files = sorted(f for f in p.glob("*.py") if not f.name.startswith("_"))
        if len(py_files) != 1:
            raise FileNotFoundError(f"Expected exactly 1 verb .py file in {p}, found {len(py_files)}")
        return py_files[0]
    return p


def extract_verb_ast_profile(verb_path: Path) -> dict[str, object]:
    """Statically parse a WebVerb Python file with AST (excluding __main__) to extract selectors, roles, JS, and types."""
    resolved = resolve_verb_py_path(verb_path)
    raw_bytes = resolved.read_bytes()
    source_sha = sha256(raw_bytes).hexdigest()
    source_text = raw_bytes.decode("utf-8")
    tree = ast.parse(source_text, filename=str(resolved))

    # 1. Collect module-level string constants and dataclasses/entry functions (outside __main__)
    constants: dict[str, str] = {}
    entry_functions: list[str] = []
    dataclasses_found: dict[str, list[str]] = {}
    non_main_nodes: list[ast.AST] = []

    for stmt in tree.body:
        if _is_main_guard(stmt):
            continue
        non_main_nodes.append(stmt)
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            if isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str):
                constants[stmt.targets[0].id] = stmt.value.value
        elif isinstance(stmt, ast.FunctionDef) and not stmt.name.startswith("_"):
            args = [a.arg for a in stmt.args.args]
            if len(args) >= 2 and args[0] == "page":
                entry_functions.append(stmt.name)
        elif isinstance(stmt, ast.ClassDef):
            fields = [
                s.target.id
                for s in stmt.body
                if isinstance(s, ast.AnnAssign) and isinstance(s.target, ast.Name)
            ]
            if fields:
                dataclasses_found[stmt.name] = fields

    def _resolve_str_arg(expr: ast.AST) -> str | None:
        if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
            return expr.value
        if isinstance(expr, ast.Name) and expr.id in constants:
            return constants[expr.id]
        if isinstance(expr, ast.JoinedStr):
            # Convert f-string template into prefix/pattern marker
            parts = []
            for v in expr.values:
                if isinstance(v, ast.Constant) and isinstance(v.value, str):
                    parts.append(v.value)
                else:
                    parts.append("*")
            return "".join(parts)
        return None

    evaluate_js: dict[str, str] = {}
    locator_selectors: set[str] = set()
    role_targets: set[str] = set()
    urls: set[str] = set()
    uses_set_input_files = False

    for val in constants.values():
        if val.startswith(("https://", "http://")) and "127.0.0.1" not in val:
            urls.add(val)

    for top_stmt in non_main_nodes:
        # Skip standalone CDP helper _get_user_cdp_ws_url
        if isinstance(top_stmt, ast.FunctionDef) and "cdp" in top_stmt.name.lower():
            continue
        for node in ast.walk(top_stmt):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            method = node.func.attr
            if method == "evaluate" and node.args:
                js = _resolve_str_arg(node.args[0])
                if js:
                    evaluate_js[js_sha256(js)] = js.strip()
            elif method == "locator" and node.args:
                sel = _resolve_str_arg(node.args[0])
                if sel:
                    locator_selectors.add(sel)
            elif method == "get_by_role" and node.args:
                role = _resolve_str_arg(node.args[0])
                name_val = "*"
                for kw in node.keywords:
                    if kw.arg == "name":
                        resolved_kw = _resolve_str_arg(kw.value)
                        name_val = resolved_kw if resolved_kw is not None else "*"
                if role:
                    role_targets.add(f"{role}:{name_val}")
            elif method == "goto" and node.args:
                u = _resolve_str_arg(node.args[0])
                if u and u.startswith(("https://", "http://")):
                    urls.add(u)
            elif method == "set_input_files":
                uses_set_input_files = True

    verb_dir = resolved.parent
    desc_path = verb_dir / "ParameterizedDescription.txt"
    sig_path = verb_dir / "Signature.txt"
    archived_dfy = None
    if resolved.is_relative_to(VERBS_ROOT):
        rel = resolved.relative_to(VERBS_ROOT).with_suffix(".dfy")
        cand = ARCHIVED_CONTRACTS_ROOT / rel
        if cand.is_file():
            archived_dfy = {
                "path": str(cand.relative_to(REPO_ROOT)),
                "sha256": sha256(cand.read_bytes()).hexdigest(),
            }

    return {
        "verb_id": str(resolved.parent.relative_to(VERBS_ROOT)) if resolved.is_relative_to(VERBS_ROOT) else resolved.stem,
        "source_path": str(resolved.relative_to(REPO_ROOT)),
        "source_sha256": source_sha,
        "description_sha256": sha256(desc_path.read_bytes()).hexdigest() if desc_path.is_file() else None,
        "signature_sha256": sha256(sig_path.read_bytes()).hexdigest() if sig_path.is_file() else None,
        "archived_dafny_contract": archived_dfy,
        "entry_functions": entry_functions,
        "dataclasses": dataclasses_found,
        "urls": sorted(urls),
        "evaluate_js": evaluate_js,
        "locator_selectors": sorted(locator_selectors),
        "role_targets": sorted(role_targets),
        "uses_set_input_files": uses_set_input_files,
    }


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


def emit_task_bundle(spec: ResourceBindings, output_dir: Path, manifest: dict, dfy_source: str, gate_py_source: str) -> dict[str, object]:
    """Emit and verify one experiment-supplied contract with its resource policy."""
    target_dir = output_dir.resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    # 1. Write manifest.json
    manifest_path = target_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    # 2. Generate and verify Layer 1 policy.json via MxcPolicy.dfy
    policy, resource_contract = synthesize_layer1_policy(spec)
    layer1_receipt = verify_layer1_policy(policy, resource_contract)
    policy_out_path = target_dir / "policy.json"
    policy_out_path.write_text(json.dumps(policy, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if spec.policy_path.resolve() != policy_out_path.resolve():
        spec.policy_path.parent.mkdir(parents=True, exist_ok=True)
        spec.policy_path.write_text(json.dumps(policy, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    # 3. Synthesize and verify Layer 2 GateContract.dfy via Dafny 4.11.0
    dfy_out_path = target_dir / "GateContract.dfy"
    dfy_out_path.write_text(dfy_source, encoding="utf-8")
    _, _, dafny_ver, verif_out, _ = compile_dafny_source(dfy_source, "GateContract", f"gate_{spec.task_id}")

    # 4. Synthesize Layer 2 gate.py
    gate_py_path = target_dir / "gate.py"
    gate_py_path.write_text(gate_py_source, encoding="utf-8")

    return {
        "task_id": spec.task_id,
        "generated_dir": str(target_dir),
        "files": {
            "manifest": str(manifest_path),
            "policy": str(policy_out_path),
            "dafny_contract": str(dfy_out_path),
            "gate_py": str(gate_py_path),
        },
        "layer1_verification": layer1_receipt,
        "layer2_verification": {
            "status": "verified",
            "dafny_version": dafny_ver,
            "model_sha256": sha256(dfy_source.encode("utf-8")).hexdigest(),
            "verification_output": verif_out,
        },
    }
