"""Distinguish immutable historical source identities from current implementation.

Only explicitly registered, byte-identical retained records may resolve sources
through the snapshot. New runs must identify the current modular implementation.
"""
import hashlib
import json
from pathlib import Path

from browser_contracts.paths import PACKAGE_ROOT

PROVENANCE = PACKAGE_ROOT / 'provenance'


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked_path(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f'Identity path escapes root: {relative}')
    return path


def source_path(record: Path, root: Path, relative: str, expected: str) -> Path:
    """Resolve a declared source; never silently accept a changed retained record."""
    current = checked_path(root, relative)
    registry = json.loads((PROVENANCE / 'retained-records.json').read_text(encoding='utf-8'))
    try:
        record_key = str(record.resolve().relative_to(PACKAGE_ROOT.resolve()))
    except ValueError:
        return current
    if record_key not in registry:
        return current
    if digest(record) != registry[record_key]:
        raise ValueError(f'Retained record changed: {record_key}')
    source_key = str((root.resolve() / relative).relative_to(PACKAGE_ROOT.resolve()))
    snapshot_map = json.loads((PROVENANCE / 'source-map.json').read_text(encoding='utf-8'))['source_sha256']
    if source_key not in snapshot_map:
        return current  # Evidence files are always checked at their retained location.
    if snapshot_map[source_key] != expected:
        raise ValueError(f'Historical source identity disagrees: {source_key}')
    return checked_path(PROVENANCE / 'pre_modularization', source_key + '.snapshot')


def implementation_hashes() -> dict[str, str]:
    """Bind replay to the current code, including compatibility paths and provenance."""
    paths = []
    for path in PACKAGE_ROOT.rglob('*'):
        relative = path.relative_to(PACKAGE_ROOT)
        if any(part in {'evidence', 'results', '__pycache__', 'pre_modularization'} for part in relative.parts):
            continue
        if path.is_file() and path.suffix in {'.py', '.js', '.dfy', '.txt'}:
            paths.append(path)
    paths += [PROVENANCE / 'source-map.json', PROVENANCE / 'retained-records.json']
    return {str(path.relative_to(PACKAGE_ROOT.resolve())): digest(path) for path in sorted(paths)}
