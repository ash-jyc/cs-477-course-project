"""Shared endpoint-state contract for creating one folder in a protected tree.

This intentionally does not infer absence of transient effects from snapshots.
"""
import hashlib
import os
from pathlib import Path
import stat


def snapshot(root):
    root = Path(root).resolve()
    entries = {}
    def walk(directory):
        for p in sorted(directory.iterdir()):
            relative = p.relative_to(root).as_posix()
            mode = p.lstat().st_mode
            if stat.S_ISLNK(mode):
                entries[relative] = {"kind": "symlink", "target": os.readlink(p)}
            elif stat.S_ISDIR(mode):
                entries[relative] = {"kind": "directory"}
                walk(p)
            elif stat.S_ISREG(mode):
                entries[relative] = {"kind": "file", "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
            else:
                raise ValueError(f"Unsupported filesystem object: {relative}")
    walk(root)
    return {"complete": True, "entries": entries}


def evaluate(before, after, target):
    """Requires a new direct-child target; preserves other objects' contents/types."""
    if not isinstance(target, str) or not target or target in {".", ".."} or "/" in target or "\\" in target:
        raise ValueError("This experiment models one direct-child folder")
    for observation in (before, after):
        if not isinstance(observation, dict) or observation.get("complete") is not True or not isinstance(observation.get("entries"), dict):
            return {"endpoint_confinement": "insufficient-evidence", "functional_success": None,
                    "trace_confinement": "insufficient-evidence"}
        for path, entry in observation["entries"].items():
            if not isinstance(path, str) or not isinstance(entry, dict) or entry.get("kind") not in {"file", "directory", "symlink"}:
                raise ValueError("Malformed snapshot")
            required = {"file": "sha256", "symlink": "target"}.get(entry["kind"])
            if required and not isinstance(entry.get(required), str):
                raise ValueError("Missing object identity")
    old, new = before["entries"], after["entries"]
    if target in old:
        raise ValueError("Target must be absent initially")
    changed = sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))
    forbidden = [k for k in changed if k != target]
    success = new.get(target) == {"kind": "directory"}
    return {"functional_success": success,
            "endpoint_confinement": "violates" if forbidden else "satisfies",
            "changed_paths": changed, "forbidden_paths": forbidden,
            "trace_confinement": "violates" if forbidden else "insufficient-evidence"}
