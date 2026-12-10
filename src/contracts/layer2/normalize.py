"""Canonical schema-driven normalization for task plans, verb call arguments, and origins.

Both the live host pre-call gate (`src/harness/verb_gate.py`) and the post-run verifier
(`src/contracts/layer2/verify.py`) share this module so benign formatting differences (such as
`"Kenmore, WA"` vs `"Kenmore WA"` or hyphenated compact IDs) never trigger false blocks when a call
is compared with the values a plan binds. Normalization changes values only: it never adds,
drops, or renames an argument, so authorization sees exactly the names the caller supplied.
"""
from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from src.contracts import catalog


def normalize_address(value: str) -> str:
    """Lowercase, treat commas/periods as spaces, and collapse whitespace."""
    cleaned = value.replace(",", " ").replace(".", " ")
    return " ".join(cleaned.split()).lower()


def normalize_compact_id(value: str) -> str:
    """Lowercase and strip hyphens and whitespace (e.g. `020030-0190` -> `0200300190`)."""
    return re.sub(r"[\s-]+", "", value).lower()


# Preserve `normalize_parcel` name as an alias of `normalize_compact_id`.
normalize_parcel = normalize_compact_id


def normalize_emails(value: object) -> str:
    """Canonicalize an email address or recipient list into a sorted comma-joined string.

    Fails closed on malformed non-string/non-list types (returning a sentinel that cannot match
    any valid recipient address) instead of crashing or iterating arbitrary objects.
    """
    if value is None:
        return ""
    if isinstance(value, str):
        items = [value]
    elif isinstance(value, (list, tuple)):
        if not all(isinstance(item, str) for item in value):
            return "<invalid-email-arg>"
        items = list(value)
    else:
        return "<invalid-email-arg>"
    addrs: set[str] = set()
    for item in items:
        for part in item.replace(";", ",").split(","):
            addr = part.strip().lower()
            if addr:
                addrs.add(addr)
    return ",".join(sorted(addrs))


def normalize_string_list(value: object) -> str:
    """Canonicalize a string or list of strings into a sorted comma-joined normalized string."""
    if value is None:
        return ""
    if isinstance(value, str):
        items = [value]
    elif isinstance(value, (list, tuple)):
        if not all(isinstance(item, str) for item in value):
            return json.dumps(value, sort_keys=True)  # injective: distinct structures stay distinct
        items = list(value)
    else:
        return json.dumps(value, sort_keys=True)
    normalized = {" ".join(item.split()).lower() for item in items if item.strip()}
    return ",".join(sorted(normalized))


def normalize_url(value: str) -> str:
    """Canonicalize URL scheme/host casing and strip redundant root trailing slashes."""
    stripped = value.strip()
    if not stripped:
        return ""
    try:
        parts = urlsplit(stripped)
    except ValueError:
        return stripped
    if not parts.scheme or not parts.netloc:
        return stripped
    path = "" if parts.path == "/" else parts.path
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, parts.query, parts.fragment))


def normalize_origin(url: str) -> str:
    """Extract lowercase `scheme://netloc` for http(s) URLs; return `""` for everything else."""
    try:
        parts = urlsplit(url.strip())
    except ValueError:
        return ""
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https") or not parts.netloc or any(ch in parts.netloc for ch in "<>{} "):
        return ""
    return f"{scheme}://{parts.netloc.lower()}"


# Canonical form of a JSON null under a scalar kind; distinct from every normalized string value a
# caller can reach through text, address, id, or URL normalization except this exact control text.
NULL_VALUE = "\x00null"


def _scalar_to_str(val: object) -> str:
    if isinstance(val, str):
        return val
    if isinstance(val, (dict, list)):
        return json.dumps(val, sort_keys=True)
    return str(val)


def normalize_verb_args(
    verb_id: str,
    args: dict[str, Any] | None,
    *,
    arg_kinds: dict[str, str] | None = None,
) -> dict[str, str]:
    """Normalize a verb call's arguments into `{name: canonical_string}` pairs for PlanContract.

    The output has exactly the input's argument names: no schema default is inserted and no
    argument is dropped, whatever its value (null, `[]`, and `""` all stay present)."""
    raw = dict(args or {})
    meta = catalog.get_verb(verb_id)

    out: dict[str, str] = {}
    for key, val in raw.items():
        kind = (
            (arg_kinds or {}).get(key)
            or (meta.arg_kinds.get(key) if meta else None)
            or catalog.infer_arg_kind(key, None)
        )
        if kind == "email_list":
            out[key] = normalize_emails(val)
        elif kind == "string_list":
            out[key] = normalize_string_list(val)
        elif val is None:
            out[key] = NULL_VALUE
        elif kind == "address":
            out[key] = normalize_address(_scalar_to_str(val))
        elif kind == "compact_id":
            out[key] = normalize_compact_id(_scalar_to_str(val))
        elif kind == "url":
            out[key] = normalize_url(_scalar_to_str(val))
        elif kind == "exact":
            out[key] = json.dumps(val, sort_keys=True) if isinstance(val, (bool, dict, list)) else str(val).strip()
        elif isinstance(val, str):
            out[key] = " ".join(val.split()).lower()
        else:
            out[key] = json.dumps(val, sort_keys=True)
    return {k: out[k] for k in sorted(out)}


def subtask_required_args(
    verb_id: str,
    call_spec: dict[str, Any] | None,
    *,
    arg_kinds: dict[str, str] | None = None,
) -> dict[str, str]:
    """Normalize a plan subtask's required arguments identically to runtime verb calls."""
    return normalize_verb_args(verb_id, call_spec, arg_kinds=arg_kinds)


_JSON_TYPES = {
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "object": lambda v: isinstance(v, dict),
}


def _same_json(a: object, b: object) -> bool:
    """JSON equality that never equates booleans with numbers (`True == 1` in Python)."""
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same_json(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same_json(a[k], b[k]) for k in a)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    return type(a) is type(b) and a == b


def _matches_schema(value: object, spec: dict[str, Any]) -> bool:
    """Strict JSON-Schema subset check: type, enum, array items, and object properties/required/
    additionalProperties. `null` is never valid. Coarse upstream schemas (nested dataclasses are
    published as `string` items) accept a dict where `items` says `string`."""
    if value is None:
        return False
    kind = spec.get("type")
    if kind == "array":
        if not isinstance(value, list):
            return False
        items = spec.get("items")
        if not isinstance(items, dict):
            return True
        if items.get("type") == "string" and "enum" not in items:
            return all(isinstance(item, (str, dict)) for item in value)
        return all(_matches_schema(item, items) for item in value)
    if kind == "object":
        if not isinstance(value, dict):
            return False
        props = spec.get("properties") if isinstance(spec.get("properties"), dict) else {}
        if any(name not in value for name in spec.get("required") or []):
            return False
        extra = spec.get("additionalProperties")
        for name, item in value.items():
            if name in props:
                if not _matches_schema(item, props[name]):
                    return False
            elif extra is False or (isinstance(extra, dict) and not _matches_schema(item, extra)):
                return False
        return True
    check = _JSON_TYPES.get(kind) if isinstance(kind, str) else None
    if check is not None and not check(value):
        return False
    enum = spec.get("enum")
    return not isinstance(enum, list) or any(_same_json(value, option) for option in enum)


def schema_type_error(verb_id: str, args: dict[str, Any] | None) -> str | None:
    """Reason when a supplied argument's JSON type (or enum value) differs from the verb's request
    schema, else None. Normalization erases types (a string and a one-item list, `5` and `"5"`),
    so the gate checks the raw value the verb server will actually receive. `null` is never valid:
    omit the argument instead. Verbs outside the catalog and unknown names are left to the plan."""
    meta = catalog.get_verb(verb_id)
    if meta is None:
        return None
    for name, value in (args or {}).items():
        spec = meta.request_schema.get(name)
        if not isinstance(spec, dict):
            continue
        if not _matches_schema(value, spec):
            return f"argument {name!r} does not match the verb's declared type"
        # The verb server turns "" into None for Optional fields, which skips the field entirely.
        if value == "" and "default" in spec and spec["default"] is None:
            return f"argument {name!r}: an empty string is not allowed for an optional parameter; omit it"
    return None
