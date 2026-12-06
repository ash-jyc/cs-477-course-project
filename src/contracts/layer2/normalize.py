"""Canonical schema-driven normalization for task plans, verb call arguments, and origins.

Both the live host pre-call gate (`src/harness/verb_gate.py`) and the post-run verifier
(`src/contracts/layer2/verify.py`) share this module so benign formatting differences (such as
`"Kenmore, WA"` vs `"Kenmore WA"` or hyphenated compact IDs) never trigger false blocks, while
security-critical fields (such as optional empty email lists `cc`/`bcc` or locked defaults) are
canonicalized uniformly from `src/contracts/catalog.py` metadata rather than per-task hacks.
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
            return "<invalid-list-arg>"
        items = list(value)
    else:
        return "<invalid-list-arg>"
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
    """Normalize a verb call's arguments into `{name: canonical_string}` pairs for PlanContract."""
    raw = dict(args or {})
    meta = catalog.get_verb(verb_id)

    # Close optional security-sensitive defaults (e.g. `cc`/`bcc` []) and any schema defaults
    # explicitly constrained by the plan's `arg_kinds`.
    for param, default in catalog.verb_closed_defaults(verb_id).items():
        raw.setdefault(param, default)
    if meta and arg_kinds:
        for param in arg_kinds:
            spec = meta.request_schema.get(param)
            if spec and spec.get("default") is not None:
                raw.setdefault(param, spec["default"])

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
            continue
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
