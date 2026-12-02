"""Compile a Dafny model to Python (verify first) and convert strings; shared by Layer 1 and Layer 2."""
from __future__ import annotations

from functools import lru_cache
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

REPO_ROOT = Path(__file__).resolve().parents[1]
BUILD_ROOT = REPO_ROOT / ".dafny-build"


class DafnyVerificationError(ValueError):
    """Raised when a Dafny module fails verification/compilation or a policy/action is rejected."""



@lru_cache(maxsize=16)
def compile_dafny_source(source_text: str, module_name: str, file_stem: str) -> tuple[object, object, str, str, Path]:
    """Verify and compile Dafny source text to Python, caching in .dafny-build/ by SHA-256."""
    dafny_bin = shutil.which("dafny")
    if not dafny_bin:
        raise DafnyVerificationError("Dafny compiler ('dafny') not found on PATH")
    version_proc = subprocess.run([dafny_bin, "--version"], capture_output=True, text=True, check=True)
    dafny_version = version_proc.stdout.strip()

    model_sha256 = sha256(source_text.encode("utf-8")).hexdigest()
    build_dir = BUILD_ROOT / f"{file_stem}-{model_sha256[:16]}"
    py_dir = build_dir / f"{file_stem}-py"
    dfy_path = build_dir / f"{file_stem}.dfy"
    meta_path = build_dir / "meta.json"
    verif_path = build_dir / "verification.txt"

    cached = False
    if (
        meta_path.exists()
        and verif_path.exists()
        and dfy_path.exists()
        and (py_dir / f"{module_name}.py").exists()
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
            model_copy = tmp_dir / f"{file_stem}.dfy"
            model_copy.write_text(source_text, encoding="utf-8")
            proc = subprocess.run(
                [
                    dafny_bin,
                    "translate",
                    "py",
                    "--include-runtime",
                    "--output",
                    str(tmp_dir / file_stem),
                    str(model_copy),
                ],
                cwd=tmp_dir,
                capture_output=True,
                text=True,
                timeout=120,
            )
            verification_output = (proc.stdout + proc.stderr).strip()
            if proc.returncode != 0 or "0 errors" not in verification_output:
                raise DafnyVerificationError(
                    f"Dafny verification/translation failed for {file_stem}: {verification_output}"
                )
            if build_dir.exists():
                shutil.rmtree(build_dir)
            build_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(model_copy, dfy_path)
            shutil.copytree(tmp_dir / f"{file_stem}-py", py_dir)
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

    spec = importlib.util.spec_from_file_location(
        f"{module_name}_{model_sha256[:8]}",
        py_dir / f"{module_name}.py",
    )
    if spec is None or spec.loader is None:
        raise DafnyVerificationError(f"Could not load compiled Dafny module {module_name} from {py_dir}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod, dafny_rt, dafny_version, verification_output, dfy_path


def to_dafny_str(dafny_rt, value: str):
    if not isinstance(value, str):
        raise DafnyVerificationError(f"Expected string, got {type(value).__name__}")
    return dafny_rt.SeqWithoutIsStrInference(map(dafny_rt.CodePoint, value))


def to_dafny_strs(dafny_rt, values: list[str] | tuple[str, ...]):
    return dafny_rt.SeqWithoutIsStrInference([to_dafny_str(dafny_rt, v) for v in values])


def from_dafny_str(d_str) -> str:
    return "".join(str(c) for c in d_str)
