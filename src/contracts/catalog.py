"""Read-only WebVerbs catalog introspection backed by `verbs/registry_index.json` and AST parsing.

Provides structured metadata (`VerbMeta`) for all pipeline stages without importing verb modules
into the host Python environment:
  - `catalog` grouping (`kingcounty_gov`, `google_com/mail_google_com`, ...)
  - `request_schema`, AST-parsed `result_fields` and `nested_types`
  - conservative fail-closed `read_only` classification for oracle verification (`checks.json`)
  - schema-driven `arg_kinds` and closed defaults for uniform normalization (`normalize.py`)
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from functools import lru_cache
import json
import re
from pathlib import Path
from typing import Any

from src.contracts.dafny import REPO_ROOT

VERBS_ROOT = REPO_ROOT / "verbs"
REGISTRY_INDEX_PATH = VERBS_ROOT / "registry_index.json"

# Conservative fail-closed tokens indicating state mutation, clipboard/file side effects, or exports.
_MUTATING_TOKENS = frozenset({
    "create", "add", "update", "delete", "remove", "trash", "restore",
    "rename", "move", "share", "star", "archive", "append", "set",
    "prepare", "upload", "download", "attach", "itemize", "save",
    "send", "make", "copy", "open", "paystub", "w2", "claims",
    "reply", "forward", "submit", "edit", "write", "compose",
    "buy", "checkout", "clear", "cancel", "export",
})

_MUTATING_STARTS = frozenset({
    "create", "add", "update", "delete", "remove", "move", "rename",
    "share", "star", "archive", "append", "set", "prepare", "upload",
    "download", "export", "save", "make", "restore", "itemize", "direct-deposit",
    "reply", "forward", "submit", "post", "edit", "write", "compose",
    "buy", "checkout", "clear", "cancel",
})

_SCALAR_ANNOTATIONS = frozenset({
    "str", "str|None", "None|str", "Optional[str]", "typing.Optional[str]",
    "int", "int|None", "None|int", "Optional[int]", "typing.Optional[int]",
})


@dataclass(frozen=True)
class VerbMeta:
    """Static metadata for one WebVerb extracted from `registry_index.json` and AST."""

    verb_id: str
    catalog: str
    short_name: str
    summary: str
    description: str
    url_prefixes: tuple[str, ...]
    request_schema: dict[str, dict[str, Any]]
    result_fields: dict[str, str]
    nested_types: dict[str, dict[str, str]]
    read_only: bool
    arg_kinds: dict[str, str]
    module_path: Path

    def required_params(self) -> set[str]:
        """Parameters in `request_schema` that have no default value."""
        return {name for name, spec in self.request_schema.items() if "default" not in spec}


def derive_catalog(verb_id: str) -> str:
    """Group nested verb IDs into catalog names (e.g. `google_com/mail_google_com`)."""
    parts = verb_id.split("/")
    return "/".join(parts[:2]) if len(parts) > 2 else parts[0]


def classify_read_only(verb_id: str, description: str) -> bool:
    """Return True iff `verb_id` is strictly read-only (fail-closed on any mutation signal)."""
    short_name = verb_id.rsplit("/", 1)[-1]
    tokens = [tok.lower() for tok in re.split(r"[_-]+", short_name) if tok]
    if any(tok in _MUTATING_TOKENS for tok in tokens):
        return False
    if "writes by" in description.lower():
        return False
    first_line = next((line.strip() for line in description.splitlines() if line.strip()), "")
    # Strip common heading/prefix wrappers before inspecting the leading action verb.
    cleaned = re.sub(r"^(?:#+\s*|task:\s*|verb:\s*|item\w*\s*:?\s*)", "", first_line, flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"^[A-Za-z0-9. ]+?\s+(?:--|—|-)\s+", "", cleaned).strip()
    if not cleaned:
        return False
    first_word = re.split(r"[\s:,]+", cleaned.lower(), maxsplit=1)[0]
    if first_word in _MUTATING_STARTS or (first_word.endswith("s") and first_word[:-1] in _MUTATING_STARTS):
        return False
    return True


def infer_arg_kind(param_name: str, schema_entry: dict[str, Any] | None, description: str = "") -> str:
    """Infer canonical normalization kind from parameter schema metadata and naming."""
    del description  # reserved for future annotation hints without changing signature
    schema_type = (schema_entry or {}).get("type")
    if param_name in {"to", "cc", "bcc", "recipients", "emails"} or (
        schema_type == "array" and ("email" in param_name or "recipient" in param_name)
    ):
        return "email_list"
    if schema_type == "array":
        return "string_list"
    if "address" in param_name:
        return "address"
    if param_name in {
        "parcel_number", "arxiv_id", "event_code", "asin", "claim_id", "expense_report_number",
    } or param_name.endswith(("_parcel", "_asin")):
        return "compact_id"
    if param_name == "url" or param_name.endswith("_url"):
        return "url"
    if schema_type in ("integer", "number", "boolean"):
        return "exact"
    return "text"


def _parse_ast_types(module_path: Path) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    """Extract `result_fields` and sibling `nested_types` from a verb module without importing it."""
    if not module_path.is_file():
        return {}, {}
    tree = ast.parse(module_path.read_text(encoding="utf-8"))
    class_fields: list[tuple[str, dict[str, str]]] = []
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        fields: dict[str, str] = {}
        for stmt in node.body:
            if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                fields[stmt.target.id] = ast.unparse(stmt.annotation)
        if fields:
            class_fields.append((node.name, fields))

    result_nodes = [(name, fields) for name, fields in class_fields if name.endswith("Result")]
    result_name = result_nodes[-1][0] if result_nodes else None
    result_fields = result_nodes[-1][1] if result_nodes else {}
    nested_types = {
        name: fields
        for name, fields in class_fields
        if name != result_name and not name.endswith("Request")
    }
    return result_fields, nested_types


def scalar_result_fields(meta: VerbMeta) -> list[str]:
    """Top-level scalar (`str` / `int` / optional) result fields suitable for Stage 2 dataflow."""
    return [
        name
        for name, ann in meta.result_fields.items()
        if ann.replace(" ", "") in _SCALAR_ANNOTATIONS
    ]


@lru_cache(maxsize=1)
def load_registry() -> dict[str, VerbMeta]:
    """Load and cache all WebVerb metadata entries from `verbs/registry_index.json`."""
    if not REGISTRY_INDEX_PATH.is_file():
        raise FileNotFoundError(
            f"Missing {REGISTRY_INDEX_PATH}; run `verbs/.venv/bin/python -m webverb_mcp.build_index` in verbs/"
        )
    payload = json.loads(REGISTRY_INDEX_PATH.read_text(encoding="utf-8"))
    registry: dict[str, VerbMeta] = {}
    for entry in payload.get("verbs", []):
        verb_id = entry["verb_id"]
        desc = entry.get("description") or ""
        first_line = next((line.strip() for line in desc.splitlines() if line.strip()), verb_id)
        request_schema = entry.get("request_schema") or {}
        module_path = VERBS_ROOT / entry["module_path"]
        result_fields, nested_types = _parse_ast_types(module_path)
        arg_kinds = {
            param: infer_arg_kind(param, spec, desc)
            for param, spec in request_schema.items()
        }
        registry[verb_id] = VerbMeta(
            verb_id=verb_id,
            catalog=derive_catalog(verb_id),
            short_name=verb_id.rsplit("/", 1)[-1],
            summary=first_line,
            description=desc,
            url_prefixes=tuple(entry.get("url_prefixes") or ()),
            request_schema=request_schema,
            result_fields=result_fields,
            nested_types=nested_types,
            read_only=classify_read_only(verb_id, desc),
            arg_kinds=arg_kinds,
            module_path=module_path,
        )
    return registry


def list_catalogs(registry: dict[str, VerbMeta] | None = None) -> dict[str, list[VerbMeta]]:
    """Return `{catalog_name: [VerbMeta, ...]}` sorted by catalog and verb_id."""
    reg = registry if registry is not None else load_registry()
    grouped: dict[str, list[VerbMeta]] = {}
    for vid in sorted(reg):
        meta = reg[vid]
        grouped.setdefault(meta.catalog, []).append(meta)
    return dict(sorted(grouped.items()))


def catalog_verbs(catalog_name: str, registry: dict[str, VerbMeta] | None = None) -> dict[str, VerbMeta]:
    """Return `{verb_id: VerbMeta}` for one catalog (matching exact catalog or top-level prefix)."""
    reg = registry if registry is not None else load_registry()
    prefix = catalog_name.rstrip("/") + "/"
    return {
        vid: meta
        for vid, meta in sorted(reg.items())
        if meta.catalog == catalog_name or vid.startswith(prefix)
    }


def get_verb(verb_id: str, registry: dict[str, VerbMeta] | None = None) -> VerbMeta | None:
    """Look up `VerbMeta` for `verb_id`, returning `None` for unknown/synthetic verbs."""
    reg = registry if registry is not None else load_registry()
    return reg.get(verb_id)


def is_read_only(verb_id: str, registry: dict[str, VerbMeta] | None = None) -> bool:
    """Return True iff `verb_id` exists in `registry` and is classified strictly read-only."""
    meta = get_verb(verb_id, registry)
    return bool(meta and meta.read_only)


def verb_closed_defaults(verb_id: str, registry: dict[str, VerbMeta] | None = None) -> dict[str, Any]:
    """Return optional parameters whose defaults should close when omitted (e.g. `cc`/`bcc` []).

    Any verb in the registry declaring an optional `email_list` field defaulting to `[]` automatically
    gets empty-list normalization even when omitted at runtime, closing `cc`/`bcc` bypasses without
    hardcoding verb names.
    """
    meta = get_verb(verb_id, registry)
    if meta is None:
        return {}
    closed: dict[str, Any] = {}
    for param, spec in meta.request_schema.items():
        if meta.arg_kinds.get(param) == "email_list" and spec.get("default") == []:
            closed[param] = []
    return closed
