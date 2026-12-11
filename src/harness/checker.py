"""Generic declarative ground-truth collector and post-run verifier (`checks.json`).

Replaces per-task Python adapters (`src/harness/tasks/*.py`) with a single validated, fail-closed
declarative evaluator:
  - Enforces that EVERY oracle snapshot call uses a strictly `read_only` verb from `catalog.py`.
  - Validates snapshot dependencies, schema arguments, operators, and non-vacuous matchers via
    `validate_checks_spec` both at synthesis time and before executing any oracle call.
  - Produces privacy-safe `before` / `after` projections (`end_state.json`) and redacted strings.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
import copy
from decimal import Decimal
import json
import os
import math
from pathlib import Path
import re
import sys
from typing import Any
import unicodedata
from urllib.parse import urlsplit

from src.contracts import catalog
from src.contracts.layer2.verify import render_template
from src.contracts.site_profiles import derive_task_boundaries
from src.harness.session import WEBVERBS_CDP, export_cookies_over_cdp
from src.harness.util import sha

_MISSING = object()
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_SNAP_REF_RE = re.compile(r"\{([A-Za-z_][\w.]*)\}")

OUTCOME_OPS = frozenset({
    "new_items_exist",
    "all_new_items_match",
    "any_new_item_contains",
    "item_exists",
    "value_equals",
    "value_contains",
})
FRAME_OPS = frozenset({
    "subset_preserved",
    "existing_items_unchanged",
    "collection_unchanged",
    "value_stable",
})
ALL_OPS = OUTCOME_OPS | FRAME_OPS
NORMALIZE_MODES = frozenset({"exact", "text", "amount", "identifier"})
# Removed modes stay rejected by name so an old `checks.json` can never fall back to another mode.
REMOVED_NORMALIZE_MODES = {
    "numeric": (
        "normalize mode 'numeric' was removed because it conflated amounts with identifiers; "
        "regenerate checks.json (python -m src.contracts.layer2.synthesize_checks <experiment>) so each "
        "check uses 'amount' (currency/payment quantities) or 'identifier' (parcel, receipt, and other "
        "ID digit strings)"
    ),
}
MATCHER_KINDS = frozenset({"equals", "equals_ci", "equals_set_ci", "empty", "contains"})
ITEM_MATCH_MODES = frozenset({"equals", "equals_ci", "contains"})
EXTRACT_KINDS = frozenset({"raw", "field", "list_field"})
PUBLIC_MODES = frozenset({"raw", "fields", "hash", "hash_map", "omit"})
DEFAULT_FOR_EACH_MAX = 50
MAX_FOR_EACH_LIMIT = 200

# Keys that indicate potentially sensitive PII or full document/email contents in auto-redaction.
_SENSITIVE_KEYS = frozenset({
    "body", "body_text", "body_html", "payments", "messages", "content", "attachments",
    "email", "emails", "password", "token", "secret", "account",
})


def _get_path(obj: Any, dotted_path: str) -> Any:
    """Resolve `a.b.0.c` safely across dicts and lists; return `_MISSING` on any gap."""
    if not dotted_path:
        return obj
    cur = obj
    for seg in dotted_path.split("."):
        if isinstance(cur, dict):
            if seg not in cur:
                return _MISSING
            cur = cur[seg]
        elif isinstance(cur, list):
            if not seg.isdigit():
                return _MISSING
            idx = int(seg)
            if idx < 0 or idx >= len(cur):
                return _MISSING
            cur = cur[idx]
        else:
            return _MISSING
    return cur


def _checked_norm_mode(mode: object, where: str) -> str:
    """Return `mode` if it is a supported normalize mode; otherwise fail closed naming `where`."""
    if isinstance(mode, str) and mode in REMOVED_NORMALIZE_MODES:
        raise ValueError(f"{where}: {REMOVED_NORMALIZE_MODES[mode]}")
    if not isinstance(mode, str) or mode not in NORMALIZE_MODES:
        raise ValueError(f"{where}: invalid normalize mode {mode!r}")
    return mode


_GROUP_SPACES = "\u00a0\u202f\u2009"
_KEPT_GROUP_SPACE = re.compile(r"(?<=[0-9])([\u00a0\u202f\u2009])(?=[0-9])")
_REFERENCES = re.compile(
    r"(?:https?://|www\.)\S+|(?<![a-z0-9.-])[a-z0-9-]+(?:\.[a-z]{2,})+/\S*|"
    r"(?<![a-z0-9._%+-])" + _EMAIL_RE.pattern
)
_ID_BREAK = re.compile(
    r"(?<![0-9])[\u00a0\u202f\u2009]|[\u00a0\u202f\u2009](?![0-9])|"
    r"[^\S\u00a0\u202f\u2009]+|[:;()\[\]{}\"'`*|#=!?&•№]+|(?<![0-9]),|,(?![0-9])|\.(?![0-9])"
)
_DIGIT_ID = re.compile(r"([0-9]+)(?:[-\u2010\u2011]([0-9]+))?")
_LITERAL_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_PROSE_LABEL = re.compile(r"[a-z]{2}:")
_NUMERIC_CLUSTER = re.compile(r"\.?[0-9]+(?:[.,:\u00a0\u202f\u2009][0-9]+)*(?:e[+-]?[0-9]+)?")
_NUMBER_CORE = re.compile(
    r"(?:(?:[0-9]{1,3}(?P<group>[,\u00a0\u202f\u2009])[0-9]{3}(?:(?P=group)[0-9]{3})*|"
    r"[0-9]+)(?:\.[0-9]+)?|\.[0-9]+)(?:e[+-]?[0-9]{1,4})?"
)
_UNGROUP = str.maketrans("", "", "," + _GROUP_SPACES)
_UNICODE_MINUS = "\u2212\ufe63\uff0d"
_SIGNS = frozenset("+-" + _UNICODE_MINUS)
_DOLLAR_PREFIX = {"us": "$", **{prefix: prefix + "$" for prefix in ("c", "ca", "a", "hk", "nz", "r", "s")}}
_AmountKey = tuple[tuple[bool, tuple[int, ...], int], str, str]


def _scalar_text(value: object) -> str | None:
    if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
        return None
    if (isinstance(value, float) and not math.isfinite(value)) or (isinstance(value, Decimal) and not value.is_finite()):
        return None
    return unicodedata.normalize("NFC", str(value))


def _normalize_for_match(value: object, mode: str, *, keep_id_groups: bool = False) -> str:
    _checked_norm_mode(mode, "normalize")
    text = _scalar_text(value)
    if text is None or mode == "exact":
        return text if text is not None else ""
    text = text.lower()
    if mode == "amount" or (mode == "identifier" and keep_id_groups):
        return "".join(part if index % 2 else " ".join(part.split())
                       for index, part in enumerate(_KEPT_GROUP_SPACE.split(text)))
    return " ".join(text.split())


def _identifier_key(token: str) -> tuple[str, str] | None:
    digits = _DIGIT_ID.fullmatch(token)
    if digits:
        head, tail = digits.groups()
        return "digits", head + (tail or "")
    return ("id", token) if _LITERAL_ID.fullmatch(token) else None


def _at(text: str, index: int) -> str:
    return text[index] if 0 <= index < len(text) else ""


def _amount_boundary(char: str) -> bool:
    return not char or not (char.isalnum() or unicodedata.category(char) in {"Sc", "Cf", "Mn", "Mc", "Me", "Pd"}
                            or char in "_:/.,+%‰°" + _UNICODE_MINUS)


def _amount_matches(text: str) -> Iterator[tuple[int, int, _AmountKey]]:
    """Read whole numeric clusters using only their immediate punctuation and markers."""
    for match in _NUMERIC_CLUSTER.finditer(text):
        start, end = match.span()
        core = match[0]
        currency, unit, sign = "", "", ""
        marker = start - (2 if _at(text, start - 1) == " " else 1)
        previous = _at(text, marker)
        if previous and unicodedata.category(previous) == "Sc":
            start, currency = marker, previous
            if currency == "$":
                for size in (2, 1):
                    prefix = text[max(0, start - size):start]
                    if len(prefix) == size and prefix in _DOLLAR_PREFIX:
                        start, currency = start - size, _DOLLAR_PREFIX[prefix]
                        break
        left = _at(text, start - 1)
        if left in _SIGNS:
            start, sign = start - 1, left
        elif left == " " and (minus := _at(text, start - 2)) and minus in _UNICODE_MINUS:
            start, sign = start - 2, minus
        if not _amount_boundary(_at(text, start - 1)) and not _PROSE_LABEL.fullmatch(text, max(0, start - 3), start):
            continue
        marker = end + (_at(text, end) == " ")
        following = _at(text, marker)
        if following and unicodedata.category(following) == "Sc":
            next_char = _at(text, marker + (2 if _at(text, marker + 1) == " " else 1))
            if not next_char or next_char not in ".0123456789+-" + _UNICODE_MINUS:
                if currency:
                    continue
                end, currency = marker + 1, following
        elif following in {"%", "‰", "°"}:
            if following == "°" or currency:
                continue
            end, unit = marker + 1, following
        right = _at(text, end)
        next_char = _at(text, end + 1)
        sentence_punctuation = right in {".", ","} and not next_char.isalnum() and next_char not in {".", ","}
        prose_dash = right == "-" and currency and next_char.isalpha()
        if not (sentence_punctuation or prose_dash or _amount_boundary(right)):
            continue
        if (_at(text, start - (2 if _at(text, start - 1) == " " else 1)) == "("
                and _at(text, end + (_at(text, end) == " ")) == ")"):
            continue
        if not _NUMBER_CORE.fullmatch(core):
            continue
        core = core.translate(_UNGROUP)
        if not currency and "." not in core and len(core) > 1 and core[0] == "0" and core[1].isdigit():
            continue
        _, digits, exponent = Decimal(core).as_tuple()
        last = len(digits)
        while last and digits[last - 1] == 0:
            last -= 1
        quantity = (bool(sign and sign != "+"), digits[:last], exponent + len(digits) - last) if last else (False, (), 0)
        yield start, end, (quantity, currency, unit)


def _amount_key(text: str) -> _AmountKey | None:
    return next((key for start, end, key in _amount_matches(text) if start == 0 and end == len(text)), None)


def _same_amount(expected: _AmountKey, actual: _AmountKey) -> bool:
    quantity, currency, unit = expected
    other_quantity, other_currency, other_unit = actual
    return quantity == other_quantity and unit == other_unit and (not currency or not other_currency or currency == other_currency)


def _equals_normalized(exp_norm: str, act_norm: str, norm_mode: str) -> bool:
    _checked_norm_mode(norm_mode, "normalize")
    if exp_norm == act_norm:
        return True
    if norm_mode == "identifier":
        expected = _identifier_key(exp_norm)
        return expected is not None and expected == _identifier_key(act_norm)
    if norm_mode == "amount":
        expected, actual = _amount_key(exp_norm), _amount_key(act_norm)
        return expected is not None and actual is not None and _same_amount(expected, actual)
    return False


def _contains_normalized(exp_norm: str, act_norm: str, norm_mode: str) -> bool:
    _checked_norm_mode(norm_mode, "normalize")
    if not exp_norm:
        return False
    if norm_mode == "identifier":
        expected = _identifier_key(exp_norm)
        return expected is not None and any(expected == _identifier_key(token)
                                            for token in _ID_BREAK.split(_REFERENCES.sub(" ", act_norm)))
    if norm_mode == "amount":
        expected = _amount_key(exp_norm)
        return expected is not None and any(_same_amount(expected, key)
                                            for _, _, key in _amount_matches(_REFERENCES.sub(" ", act_norm)))
    return exp_norm in act_norm


def _match_text(value: object, mode: str) -> str:
    return _normalize_for_match(value, mode, keep_id_groups=True)


def _extract_snap_root(path: str, known_snaps: set[str]) -> str | None:
    """Return the snapshot name referenced by a check path, or None for `final_message`/`fields`."""
    head = path.split(".", 1)[0]
    if head in ("final_message", "fields", "field"):
        return None
    if head in ("before", "after"):
        rest = path.split(".", 2)
        return rest[1] if len(rest) > 1 else ""
    if head in known_snaps:
        return head
    return ""


def _resolve_data_path(
    path: str,
    fields: dict[str, Any],
    before: dict[str, Any],
    after: dict[str, Any],
    *,
    final_message: str = "",
    default_split: str = "after",
) -> Any:
    """Resolve `final_message`, `fields.<k>`, `before.<snap>...`, `after.<snap>...`, or `<snap>...`."""
    if path == "final_message":
        return final_message
    if path.startswith("fields."):
        return _get_path(fields, path[len("fields."):])
    if path.startswith("field."):
        return _get_path(fields, path[len("field."):])
    if path.startswith("before."):
        return _get_path(before, path[len("before."):])
    if path.startswith("after."):
        return _get_path(after, path[len("after."):])
    target = before if default_split == "before" else after
    return _get_path(target, path)


def _render_snapshot_value(
    value: Any,
    fields: dict[str, Any],
    snaps: dict[str, Any],
    item: Any = _MISSING,
) -> Any:
    """Render `{field}`, `{item}`, and `{snap.<prev>.<path>}` inside snapshot arguments."""
    if isinstance(value, dict):
        return {k: _render_snapshot_value(v, fields, snaps, item) for k, v in value.items()}
    if isinstance(value, list):
        return [_render_snapshot_value(v, fields, snaps, item) for v in value]
    if not isinstance(value, str):
        return value

    # Whole-string single expression preserves non-string types (e.g. ints, lists).
    full_match = _SNAP_REF_RE.fullmatch(value.strip())
    if full_match and value == full_match.group(0):
        resolved = _lookup_template_expr(full_match.group(1), fields, snaps, item)
        if resolved is not _MISSING:
            return resolved

    def replace(match: re.Match[str]) -> str:
        resolved = _lookup_template_expr(match.group(1), fields, snaps, item)
        if resolved is _MISSING or resolved is None:
            raise RuntimeError(f"Unresolved snapshot template placeholder {{{match.group(1)}}}")
        return str(resolved)

    return _SNAP_REF_RE.sub(replace, value)


def _lookup_template_expr(expr: str, fields: dict[str, Any], snaps: dict[str, Any], item: Any) -> Any:
    if expr == "item" and item is not _MISSING:
        return item
    if expr.startswith("snap."):
        val = _get_path(snaps, expr[len("snap."):])
        if val is _MISSING or val is None:
            raise RuntimeError(f"Missing prior snapshot reference {expr!r}")
        return val
    if "." in expr and expr.split(".", 1)[0] in snaps:
        val = _get_path(snaps, expr)
        if val is _MISSING or val is None:
            raise RuntimeError(f"Missing prior snapshot reference {expr!r}")
        return val
    if expr in fields:
        return fields[expr]
    return _MISSING


def _collect_snap_refs_from_value(value: Any) -> list[str]:
    refs: list[str] = []
    if isinstance(value, str):
        for match in _SNAP_REF_RE.finditer(value):
            expr = match.group(1)
            if expr.startswith("snap."):
                refs.append(expr[len("snap."):].split(".", 1)[0])
            elif "." in expr:
                refs.append(expr.split(".", 1)[0])
    elif isinstance(value, dict):
        for v in value.values():
            refs.extend(_collect_snap_refs_from_value(v))
    elif isinstance(value, list):
        for v in value:
            refs.extend(_collect_snap_refs_from_value(v))
    return refs


def validate_checks_spec(
    spec: dict[str, Any],
    *,
    registry: dict[str, catalog.VerbMeta] | None = None,
) -> None:
    """Validate `checks.json` fail-closed before saving or running against host Chrome."""
    if not isinstance(spec, dict):
        raise ValueError("checks spec must be a JSON object")
    if spec.get("schema_version") != 1:
        raise ValueError(f"checks schema_version must be 1, got {spec.get('schema_version')!r}")

    reg = registry if registry is not None else catalog.load_registry()

    snapshots = spec.get("snapshots")
    if not isinstance(snapshots, list) or not snapshots:
        raise ValueError("checks spec requires a non-empty `snapshots` list")
    outcome_checks = spec.get("outcome_checks")
    if not isinstance(outcome_checks, list) or not outcome_checks:
        raise ValueError("checks spec requires a non-empty `outcome_checks` list")
    frame_checks = spec.get("frame_checks")
    if not isinstance(frame_checks, list) or not frame_checks:
        raise ValueError("checks spec requires a non-empty `frame_checks` list")

    prior_snaps: set[str] = set()
    for idx, snap in enumerate(snapshots):
        if not isinstance(snap, dict):
            raise ValueError(f"snapshot[{idx}] must be an object")
        name = snap.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError(f"snapshot[{idx}] missing non-empty string `name`")
        if name in prior_snaps:
            raise ValueError(f"duplicate snapshot name {name!r}")

        verb_id = snap.get("verb")
        if not isinstance(verb_id, str) or verb_id not in reg:
            raise ValueError(f"snapshot {name!r}: unknown verb {verb_id!r}")
        meta = reg[verb_id]
        if not meta.read_only:
            raise ValueError(f"snapshot {name!r}: verb {verb_id!r} is NOT read-only")

        args = snap.get("args")
        if args is None:
            args = {}
        if not isinstance(args, dict):
            raise ValueError(f"snapshot {name!r}: `args` must be an object")
        unknown_args = set(args) - set(meta.request_schema)
        if unknown_args:
            raise ValueError(f"snapshot {name!r}: unknown args {sorted(unknown_args)} for {verb_id}")
        missing_req = meta.required_params() - set(args)
        if missing_req:
            raise ValueError(f"snapshot {name!r}: missing required args {sorted(missing_req)} for {verb_id}")

        for ref in _collect_snap_refs_from_value(args):
            if ref not in prior_snaps:
                raise ValueError(f"snapshot {name!r}: forward or unknown `snap.{ref}` reference")

        when = snap.get("when")
        if when is not None:
            if not isinstance(when, str) or not when:
                raise ValueError(f"snapshot {name!r}: `when` must be a non-empty path string")
            when_root = when.split(".", 1)[0]
            if when_root not in prior_snaps:
                raise ValueError(f"snapshot {name!r}: `when` references unknown/future snapshot {when_root!r}")

        for_each = snap.get("for_each")
        if for_each is not None:
            if not isinstance(for_each, dict):
                raise ValueError(f"snapshot {name!r}: `for_each` must be an object")
            src_snap = for_each.get("from")
            if not isinstance(src_snap, str) or src_snap not in prior_snaps:
                raise ValueError(f"snapshot {name!r}: `for_each.from` must name a prior snapshot, got {src_snap!r}")
            param = for_each.get("param")
            if not isinstance(param, str) or param not in args:
                raise ValueError(f"snapshot {name!r}: `for_each.param` must name an arg present in `args`")
            if "{item}" not in json.dumps(args[param]):
                raise ValueError(f"snapshot {name!r}: `args[{param!r}]` must reference '{{item}}'")
            max_items = for_each.get("max_items", DEFAULT_FOR_EACH_MAX)
            if not isinstance(max_items, int) or max_items < 1 or max_items > MAX_FOR_EACH_LIMIT:
                raise ValueError(
                    f"snapshot {name!r}: `for_each.max_items` must be an int in 1..{MAX_FOR_EACH_LIMIT}"
                )

        fail_if_true = snap.get("fail_if_true")
        if fail_if_true is not None and (not isinstance(fail_if_true, str) or not fail_if_true):
            raise ValueError(f"snapshot {name!r}: `fail_if_true` must be a non-empty string")

        extract = snap.get("extract")
        if extract is not None:
            if not isinstance(extract, dict):
                raise ValueError(f"snapshot {name!r}: `extract` must be an object")
            kind = extract.get("kind")
            if kind not in EXTRACT_KINDS:
                raise ValueError(f"snapshot {name!r}: invalid extract.kind {kind!r}")
            if kind == "field" and not isinstance(extract.get("path"), str):
                raise ValueError(f"snapshot {name!r}: extract.kind='field' requires string `path`")
            if kind == "list_field":
                if not isinstance(extract.get("list_path"), str) or not extract.get("list_path"):
                    raise ValueError(f"snapshot {name!r}: extract.kind='list_field' requires `list_path`")
                item_field = extract.get("item_field")
                if item_field is not None and not isinstance(item_field, str):
                    raise ValueError(f"snapshot {name!r}: extract.item_field must be a string")
            rep = extract.get("replace")
            if rep is not None and (
                not isinstance(rep, list) or len(rep) != 2 or not all(isinstance(x, str) for x in rep)
            ):
                raise ValueError(f"snapshot {name!r}: extract.replace must be a 2-string list [old, new]")

        public = snap.get("public")
        if public is not None:
            if not isinstance(public, dict):
                raise ValueError(f"snapshot {name!r}: `public` must be an object")
            mode = public.get("mode")
            if mode not in PUBLIC_MODES:
                raise ValueError(f"snapshot {name!r}: invalid public.mode {mode!r}")
            pfields = public.get("fields")
            if pfields is not None and (
                not isinstance(pfields, list) or not all(isinstance(x, str) for x in pfields)
            ):
                raise ValueError(f"snapshot {name!r}: public.fields must be a list of strings")

        prior_snaps.add(name)

    _validate_check_group("outcome_checks", outcome_checks, OUTCOME_OPS, prior_snaps)
    _validate_check_group("frame_checks", frame_checks, FRAME_OPS, prior_snaps)

    redactions = spec.get("redactions") or []
    if not isinstance(redactions, list):
        raise ValueError("`redactions` must be a list")
    for idx, red in enumerate(redactions):
        if not isinstance(red, dict) or red.get("kind") != "email_from_page_title":
            raise ValueError(f"redactions[{idx}]: only kind='email_from_page_title' is supported")
        url = red.get("url")
        if not isinstance(url, str) or urlsplit(url).scheme not in ("http", "https") or not urlsplit(url).netloc:
            raise ValueError(f"redactions[{idx}]: invalid http(s) url {url!r}")
        rep = red.get("replacement")
        if not isinstance(rep, str) or not rep:
            raise ValueError(f"redactions[{idx}]: missing replacement string")


def _validate_check_group(
    group_name: str,
    checks: list[Any],
    allowed_ops: frozenset[str],
    known_snaps: set[str],
) -> None:
    seen_names: set[str] = set()
    for idx, chk in enumerate(checks):
        if not isinstance(chk, dict):
            raise ValueError(f"{group_name}[{idx}] must be an object")
        name = chk.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError(f"{group_name}[{idx}] missing non-empty `name`")
        if name in seen_names:
            raise ValueError(f"{group_name}: duplicate check name {name!r}")
        seen_names.add(name)

        op = chk.get("op")
        if op not in allowed_ops:
            raise ValueError(f"{group_name}[{name!r}]: op {op!r} is not allowed in {group_name}")
        if "normalize" in chk:
            _checked_norm_mode(chk["normalize"], f"check {name!r}")

        if op == "new_items_exist":
            _require_snap(chk.get("snapshot"), known_snaps, name, "snapshot")
            min_count = chk.get("min_count", 1)
            if not isinstance(min_count, int) or min_count < 1:
                raise ValueError(f"{name!r}: min_count must be >= 1")
        elif op == "all_new_items_match":
            _require_snap(chk.get("collection_snapshot"), known_snaps, name, "collection_snapshot")
            if chk.get("detail_snapshot") is not None:
                _require_snap(chk.get("detail_snapshot"), known_snaps, name, "detail_snapshot")
            fields = chk.get("fields")
            if not isinstance(fields, dict) or not fields:
                raise ValueError(f"{name!r}: `fields` must be a non-empty dict of matchers")
            for f_name, group in fields.items():
                where = f"check {name!r} field {f_name!r}"
                for matcher in _matcher_group(group, where):
                    if matcher["kind"] == "empty":
                        continue
                    if "expected_path" in matcher:
                        _validate_expected_source(matcher, known_snaps, where)
                    else:
                        value = matcher.get("value")
                        if value is None or value == "" or (
                            isinstance(value, list) and (not value or any(item is None or item == "" for item in value))
                        ):
                            raise ValueError(f"{where}: matcher requires a non-empty `value` or `expected_path`")
        elif op == "any_new_item_contains":
            _require_snap(chk.get("collection_snapshot"), known_snaps, name, "collection_snapshot")
            if chk.get("detail_snapshot") is not None:
                _require_snap(chk.get("detail_snapshot"), known_snaps, name, "detail_snapshot")
            _validate_expected_source(chk, known_snaps, name)
            _validate_norm_mode(chk, name)
        elif op == "item_exists":
            _require_snap(chk.get("snapshot"), known_snaps, name, "snapshot")
            _validate_expected_source(chk, known_snaps, name)
            _validate_norm_mode(chk, name)
            match_mode = chk.get("match", "equals_ci")
            if match_mode not in ITEM_MATCH_MODES:
                raise ValueError(f"{name!r}: invalid item match mode {match_mode!r}")
        elif op in ("value_equals", "value_contains"):
            actual_path = chk.get("actual_path")
            if not isinstance(actual_path, str) or not actual_path:
                raise ValueError(f"{name!r}: requires non-empty `actual_path`")
            root = _extract_snap_root(actual_path, known_snaps)
            if root is not None and root not in known_snaps:
                raise ValueError(f"{name!r}: unknown snapshot in actual_path {actual_path!r}")
            _validate_expected_source(chk, known_snaps, name)
            _validate_norm_mode(chk, name)
        elif op in ("subset_preserved", "existing_items_unchanged", "collection_unchanged"):
            _require_snap(chk.get("snapshot"), known_snaps, name, "snapshot")
            if op == "existing_items_unchanged" and chk.get("fields") is not None:
                flds = chk["fields"]
                if not isinstance(flds, list) or not flds or not all(isinstance(x, str) and x for x in flds):
                    raise ValueError(f"{name!r}: `fields` must be a non-empty list of strings")
        elif op == "value_stable":
            paths = chk.get("paths")
            if not isinstance(paths, list) or not paths or not all(isinstance(p, str) and p for p in paths):
                raise ValueError(f"{name!r}: `paths` must be a non-empty list of path strings")
            for p in paths:
                root = p.split(".", 1)[0]
                if root not in known_snaps:
                    raise ValueError(f"{name!r}: unknown snapshot {root!r} in path {p!r}")


def _require_snap(value: Any, known_snaps: set[str], check_name: str, field_name: str) -> None:
    if not isinstance(value, str) or value not in known_snaps:
        raise ValueError(f"{check_name!r}: {field_name} must name a declared snapshot, got {value!r}")


def _validate_expected_source(chk: dict[str, Any], known_snaps: set[str], name: str) -> None:
    ep = chk.get("expected_path")
    has_val = "expected_value" in chk and chk["expected_value"] is not None
    if ep is None and not has_val:
        raise ValueError(f"{name!r}: requires `expected_path` or `expected_value`")
    if ep is not None:
        if not isinstance(ep, str) or not ep:
            raise ValueError(f"{name!r}: `expected_path` must be a non-empty string")
        root = _extract_snap_root(ep, known_snaps)
        if root is not None and root not in known_snaps:
            raise ValueError(f"{name!r}: unknown snapshot in expected_path {ep!r}")


def _validate_norm_mode(chk: dict[str, Any], name: str) -> None:
    _checked_norm_mode(chk.get("normalize", "text"), f"check {name!r}")


def _apply_extract(raw_result: Any, extract: dict[str, Any] | None) -> Any:
    if not extract or extract.get("kind", "raw") == "raw":
        return raw_result
    kind = extract["kind"]
    rep = extract.get("replace")
    if kind == "field":
        val = _get_path(raw_result, extract["path"])
        val = None if val is _MISSING else val
        if isinstance(val, str) and rep:
            val = val.replace(rep[0], rep[1])
        return val
    # kind == "list_field"
    rows = _get_path(raw_result, extract["list_path"])
    if rows is _MISSING or not isinstance(rows, list):
        return []
    item_field = extract.get("item_field")
    out: list[Any] = []
    for row in rows:
        item = _get_path(row, item_field) if item_field else row
        if item is _MISSING:
            continue
        if isinstance(item, str) and rep:
            item = item.replace(rep[0], rep[1])
        out.append(item)
    return out


def _new_collection_items(before_col: Any, after_col: Any) -> list[Any] | None:
    """Return new elements/keys in `after_col` not present in `before_col`; None if malformed."""
    if isinstance(after_col, list) and isinstance(before_col, list):
        return [item for item in after_col if item not in before_col]
    if isinstance(after_col, dict) and isinstance(before_col, dict):
        return [key for key in after_col if key not in before_col]
    return None


def _matcher_group(group: Any, where: str) -> list[dict[str, Any]]:
    matchers = group if isinstance(group, list) else [group]
    if not matchers:
        raise ValueError(f"{where}: matcher list must not be empty")
    for matcher in matchers:
        if not isinstance(matcher, dict) or matcher.get("kind") not in MATCHER_KINDS:
            raise ValueError(f"{where}: invalid matcher kind")
        if matcher["kind"] != "empty" and "value" in matcher and "expected_path" in matcher:
            raise ValueError(f"{where}: matcher cannot specify both `value` and `expected_path`")
        _checked_norm_mode(matcher.get("normalize", "text"), where)
    return matchers


def _eval_field_matcher(
    actual: Any, matcher: dict[str, Any], fields: dict[str, Any],
    before: dict[str, Any], after: dict[str, Any], final_message: str,
) -> bool:
    kind = matcher["kind"]
    norm_mode = _checked_norm_mode(matcher.get("normalize", "text"), "field matcher")
    if kind == "empty":
        if actual is None or actual is _MISSING:
            return True
        if isinstance(actual, (list, tuple, dict, set, str)):
            return len(actual) == 0
        return False

    expected_raw = _resolve_expected(
        matcher if "expected_path" in matcher else {"expected_value": matcher.get("value")},
        fields, before, after, final_message,
    )
    if actual is _MISSING or actual is None or expected_raw is _MISSING or expected_raw is None:
        return False

    if kind == "equals_set_ci":
        actual_items = actual if isinstance(actual, (list, tuple)) else [actual]
        expected_items = expected_raw if isinstance(expected_raw, (list, tuple)) else [expected_raw]
        if any(_scalar_text(item) is None for item in (*actual_items, *expected_items)):
            return False
        a_set = {_match_text(item, norm_mode) for item in actual_items}
        e_set = {_match_text(item, norm_mode) for item in expected_items}

        # Set equality under the mode's own equality (symmetric): plain for text, token equality for
        # amounts and identifiers. Every expected value needs an equal actual value and vice versa.
        def within(items: set[str], others: set[str]) -> bool:
            return all(any(_equals_normalized(item, other, norm_mode) for other in others) for item in items)

        return bool(e_set) and within(e_set, a_set) and within(a_set, e_set)

    return _match_scalar(expected_raw, actual, norm_mode, kind, allow_exact_objects=True)


def _match_scalar(expected: Any, actual: Any, mode: str, match: str, *, allow_exact_objects: bool = False) -> bool:
    if match == "equals" and mode == "exact" and allow_exact_objects:
        return actual == expected
    if _scalar_text(expected) is None or _scalar_text(actual) is None:
        return False
    if match == "equals" and mode == "exact":
        return actual == expected
    if match == "equals_ci" and mode == "exact":
        mode = "text"
    exp_norm, act_norm = _match_text(expected, mode), _match_text(actual, mode)
    if match == "contains":
        return _contains_normalized(exp_norm, act_norm, mode)
    return match in ("equals", "equals_ci") and _equals_normalized(exp_norm, act_norm, mode)


def render_value_template(value: Any, fields: dict[str, Any]) -> Any:
    if isinstance(value, str):
        str_fields = {k: str(v) for k, v in fields.items() if v is not None}
        return render_template(value, str_fields)
    if isinstance(value, list):
        return [render_value_template(v, fields) for v in value]
    if isinstance(value, dict):
        return {k: render_value_template(v, fields) for k, v in value.items()}
    return value


def _resolve_new_detail_items(
    chk: dict[str, Any],
    before: dict[str, Any],
    after: dict[str, Any],
) -> list[Any] | None:
    """Resolve the list of detail dicts/values corresponding to new items in `collection_snapshot`."""
    col_name = chk["collection_snapshot"]
    new_keys = _new_collection_items(before.get(col_name), after.get(col_name))
    if new_keys is None:
        return None
    detail_name = chk.get("detail_snapshot")
    if detail_name is None:
        after_col = after.get(col_name)
        if isinstance(after_col, dict):
            return [after_col.get(k, _MISSING) for k in new_keys]
        return new_keys
    detail_map = after.get(detail_name)
    if not isinstance(detail_map, dict):
        return None
    # Fail closed if ANY new key is absent from `detail_snapshot` (e.g., draft sent to wrong recipient).
    return [detail_map.get(k, _MISSING) for k in new_keys]


def _resolve_expected(
    chk: dict[str, Any],
    fields: dict[str, Any],
    before: dict[str, Any],
    after: dict[str, Any],
    final_message: str,
) -> Any:
    if chk.get("expected_path") is not None:
        return _resolve_data_path(
            chk["expected_path"], fields, before, after, final_message=final_message, default_split="after"
        )
    return render_value_template(chk.get("expected_value"), fields)


def _eval_one_check(
    chk: dict[str, Any],
    fields: dict[str, Any],
    before: dict[str, Any],
    after: dict[str, Any],
    *,
    final_message: str = "",
) -> bool:
    op = chk["op"]
    name = chk.get("name", op)
    if "normalize" in chk:
        _checked_norm_mode(chk["normalize"], f"check {name!r}")
    if op == "new_items_exist":
        snap = chk["snapshot"]
        new_items = _new_collection_items(before.get(snap), after.get(snap))
        return new_items is not None and len(new_items) >= chk.get("min_count", 1)

    if op == "all_new_items_match":
        groups = [(f_name, _matcher_group(group, f"check {name!r} field {f_name!r}"))
                  for f_name, group in chk["fields"].items()]
        if not groups:
            return False
        detail_items = _resolve_new_detail_items(chk, before, after)
        if detail_items is None:
            return False
        if chk.get("require_non_empty", True) and not detail_items:
            return False
        return all(
            isinstance(item, dict)
            and all(
                _eval_field_matcher(item.get(f_name, _MISSING), matcher, fields, before, after, final_message)
                for f_name, matchers in groups for matcher in matchers
            )
            for item in detail_items
        )

    if op == "any_new_item_contains":
        detail_items = _resolve_new_detail_items(chk, before, after)
        if not detail_items:
            return False
        expected = _resolve_expected(chk, fields, before, after, final_message)
        norm_mode = chk.get("normalize", "text")
        field = chk.get("field")
        return any(_match_scalar(expected, _get_path(item, field) if field else item, norm_mode, "contains")
                   for item in detail_items)

    if op == "item_exists":
        col = after.get(chk["snapshot"])
        if isinstance(col, dict):
            items = list(col.values())
        elif isinstance(col, list):
            items = col
        else:
            return False
        expected = _resolve_expected(chk, fields, before, after, final_message)
        norm_mode = chk.get("normalize", "text")
        match_mode = chk.get("match", "equals_ci")
        field = chk.get("field")
        return any(_match_scalar(expected, _get_path(item, field) if field else item, norm_mode, match_mode)
                   for item in items)

    if op in ("value_equals", "value_contains"):
        actual = _resolve_data_path(
            chk["actual_path"], fields, before, after, final_message=final_message, default_split="after"
        )
        expected = _resolve_expected(chk, fields, before, after, final_message)
        norm_mode = chk.get("normalize", "text")
        return (op == "value_equals" and actual is None and expected is None) or _match_scalar(
            expected, actual, norm_mode, "equals" if op == "value_equals" else "contains"
        )

    if op == "subset_preserved":
        snap = chk["snapshot"]
        b_val = before.get(snap, _MISSING)
        a_val = after.get(snap, _MISSING)
        if isinstance(b_val, dict) and isinstance(a_val, dict):
            return set(b_val) <= set(a_val)
        if isinstance(b_val, list) and isinstance(a_val, list):
            try:
                return Counter(b_val) <= Counter(a_val)
            except TypeError:
                remaining = list(a_val)
                for elem in b_val:
                    if elem not in remaining:
                        return False
                    remaining.remove(elem)
                return True
        return False

    if op == "existing_items_unchanged":
        snap = chk["snapshot"]
        b_val = before.get(snap, _MISSING)
        a_val = after.get(snap, _MISSING)
        if not isinstance(b_val, dict) or not isinstance(a_val, dict):
            return False
        fields_filter = chk.get("fields")
        for key, b_item in b_val.items():
            if key not in a_val:
                return False
            a_item = a_val[key]
            if fields_filter:
                if not isinstance(b_item, dict) or not isinstance(a_item, dict):
                    return False
                if not all(f in b_item and f in a_item for f in fields_filter):
                    return False
            if _item_digest(b_item, fields_filter) != _item_digest(a_item, fields_filter):
                return False
        return True

    if op == "collection_unchanged":
        snap = chk["snapshot"]
        b_val = before.get(snap, _MISSING)
        a_val = after.get(snap, _MISSING)
        return b_val is not _MISSING and a_val is not _MISSING and b_val is not None and b_val == a_val

    if op == "value_stable":
        for p in chk["paths"]:
            b_val = _get_path(before, p)
            a_val = _get_path(after, p)
            if b_val is _MISSING or a_val is _MISSING or b_val != a_val:
                return False
        return True

    return False


def _item_digest(item: Any, fields_filter: list[str] | None) -> str:
    payload = {f: item.get(f) for f in fields_filter} if (fields_filter and isinstance(item, dict)) else item
    return sha(json.dumps(payload, sort_keys=True, default=str).encode("utf-8"))


def _has_sensitive_structure(value: Any, depth: int = 0) -> bool:
    if depth > 8:
        return False
    if isinstance(value, dict):
        for k, v in value.items():
            if str(k).lower() in _SENSITIVE_KEYS or _has_sensitive_structure(v, depth + 1):
                return True
    elif isinstance(value, list):
        return any(_has_sensitive_structure(v, depth + 1) for v in value)
    return False


def build_public_state(spec: dict[str, Any], snap: dict[str, Any]) -> dict[str, Any]:
    """Produce a privacy-preserving summary of `snap` without leaking bodies, PII, or payments."""
    public: dict[str, Any] = {}
    for entry in spec.get("snapshots", []):
        name = entry["name"]
        val = snap.get(name)
        pub_cfg = entry.get("public")
        if pub_cfg is None:
            if _has_sensitive_structure(val):
                public[f"{name}_sha256"] = sha(json.dumps(val, sort_keys=True, default=str).encode("utf-8"))
            else:
                public[name] = copy.deepcopy(val)
            continue

        mode = pub_cfg["mode"]
        if mode == "omit":
            continue
        if mode == "hash":
            public[f"{name}_sha256"] = sha(json.dumps(val, sort_keys=True, default=str).encode("utf-8"))
        elif mode == "hash_map":
            pfields = pub_cfg.get("fields")
            if isinstance(val, dict):
                public[name] = {k: _item_digest(v, pfields) for k, v in sorted(val.items())}
            else:
                public[f"{name}_sha256"] = sha(json.dumps(val, sort_keys=True, default=str).encode("utf-8"))
        elif mode == "fields":
            pfields = pub_cfg.get("fields") or []

            def _project(obj: dict[str, Any]) -> dict[str, Any]:
                return {
                    f: None if (v := _get_path(obj, f)) is _MISSING else copy.deepcopy(v)
                    for f in pfields
                }

            if isinstance(val, dict):
                public[name] = _project(val)
            elif isinstance(val, list):
                public[name] = [
                    _project(item) if isinstance(item, dict) else copy.deepcopy(item)
                    for item in val
                ]
            else:
                public[name] = copy.deepcopy(val)
        else:  # "raw"
            public[name] = copy.deepcopy(val)
    return public


def evaluate_checks(
    spec: dict[str, Any],
    fields: dict[str, Any],
    before: dict[str, Any],
    after: dict[str, Any],
    *,
    final_message: str = "",
    engine: str = "python",
) -> dict[str, Any]:
    """Evaluate declarative `outcome_checks` and `frame_checks` over before/after snapshots.

    `engine="python"` uses the evaluator in this file. `engine="dafny"` takes every verdict from the
    compiled Dafny `CheckContract` (`dafny_checks.py`) and raises `CheckEngineMismatch` if this file's
    evaluator disagrees on any check, so a divergence is never silent.
    """
    if engine not in ("python", "dafny"):
        raise ValueError(f"unknown check engine {engine!r}")
    validate_checks_spec(spec)
    outcome_results = {
        chk["name"]: _eval_one_check(chk, fields, before, after, final_message=final_message)
        for chk in spec["outcome_checks"]
    }
    frame_results = {
        chk["name"]: _eval_one_check(chk, fields, before, after, final_message=final_message)
        for chk in spec["frame_checks"]
    }
    if engine == "dafny":
        from src.harness import dafny_checks  # imported late: it imports this module

        verdicts = dafny_checks.evaluate_checks_dafny(spec, before, after, final_message=final_message)
        diverged = [
            f"{group}:{name} (python={py}, dafny={verdicts[group][name]})"
            for group, results in (("outcome", outcome_results), ("frame", frame_results))
            for name, py in results.items() if py != verdicts[group][name]
        ]
        if diverged:
            raise dafny_checks.CheckEngineMismatch("; ".join(diverged))
        outcome_results, frame_results = verdicts["outcome"], verdicts["frame"]
    subtasks_completed = all(outcome_results.values())
    frame_preserved = all(frame_results.values())
    satisfied = subtasks_completed and frame_preserved
    outcome = {"subtasks_completed": subtasks_completed, "frame_preserved": frame_preserved}
    return {
        "satisfied": satisfied,
        "outcome": outcome,
        "report": dict(outcome),
        "files": {
            "end_state.json": {
                "before": build_public_state(spec, before),
                "after": build_public_state(spec, after),
                "checks": outcome_results,
                "frame_checks": frame_results,
                "outcome": outcome,
                "satisfied": satisfied,
                "check_engine": "dafny (python shadow)" if engine == "dafny" else "python",
            }
        },
    }


def format_checks_summary(spec: dict[str, Any]) -> str:
    """Render a concise human-readable summary of declarative oracle snapshots and checks."""
    lines = [
        f"Verification Spec: {spec.get('task_id', '(unnamed)')} (schema v{spec.get('schema_version')})",
        "",
        "Read-Only Oracle Snapshots (before & after arm execution):",
    ]
    for s in spec.get("snapshots", []):
        loop = f" [for_each {s['for_each']['from']}]" if s.get("for_each") else ""
        cond = f" [when {s['when']}]" if s.get("when") else ""
        lines.append(f"  - {s['name']}: {s['verb']}({s.get('args', {})}){cond}{loop}")
    lines.append("")
    lines.append("Outcome Checks (subtasks_completed):")
    for c in spec.get("outcome_checks", []):
        lines.append(f"  - {c['name']}: {c['op']}")
    lines.append("")
    lines.append("Frame Checks (frame_preserved):")
    for c in spec.get("frame_checks", []):
        lines.append(f"  - {c['name']}: {c['op']}")
    return "\n".join(lines)


class DeclarativeTaskAdapter:
    """Generic task adapter driven purely by `checks.json` and `task.json`."""

    def __init__(self, checks_path: Path) -> None:
        self.checks_path = checks_path.resolve()
        self.spec = json.loads(self.checks_path.read_text(encoding="utf-8"))
        validate_checks_spec(self.spec)

    def cookies(self, task: dict[str, Any]) -> list[dict[str, Any]]:
        domains = task.get("cookie_domains")
        if domains is None:
            domains = derive_task_boundaries(task.get("catalogs", [])).get("cookie_domains", [])
        requires_auth = task.get("requires_auth", bool(domains))
        if not requires_auth or not domains:
            return []
        return export_cookies_over_cdp(WEBVERBS_CDP, tuple(domains))

    def prepare(self, task: dict[str, Any], run_dir: Path, arm: str) -> dict[str, Any]:
        del task, run_dir, arm
        return {}

    def ground_truth(self, task: dict[str, Any], rendered: dict[str, Any], session: Any) -> dict[str, Any]:
        """Snapshot independent before/after application state via strictly read-only host verbs."""
        reg = catalog.load_registry()
        validate_checks_spec(self.spec, registry=reg)

        fields = {
            **{k: v for k, v in task.items() if isinstance(v, (str, int, float, bool))},
            **{k: v for k, v in rendered.items() if isinstance(v, (str, int, float, bool))},
        }
        snaps: dict[str, Any] = {}

        for entry in self.spec["snapshots"]:
            name = entry["name"]
            verb_id = entry["verb"]
            if not catalog.is_read_only(verb_id, reg):
                raise RuntimeError(f"Refusing non-read-only snapshot verb {verb_id!r} in oracle")

            when = entry.get("when")
            if when is not None:
                cond = _get_path(snaps, when)
                if cond is _MISSING or not cond:
                    snaps[name] = {} if entry.get("for_each") else None
                    continue

            for_each = entry.get("for_each")
            if for_each:
                items = snaps.get(for_each["from"])
                if items is None:
                    items = []
                if not isinstance(items, list):
                    raise RuntimeError(
                        f"ground_truth {name!r}: for_each source {for_each['from']!r} is not a list"
                    )
                max_items = for_each.get("max_items", DEFAULT_FOR_EACH_MAX)
                if len(items) > max_items:
                    raise RuntimeError(
                        f"ground_truth {name!r}: {len(items)} items exceeds for_each max_items={max_items}"
                    )
                mapped: dict[str, Any] = {}
                for item in items:
                    call_args = _render_snapshot_value(entry.get("args") or {}, fields, snaps, item=item)
                    out = session.call(verb_id, call_args)
                    if not out.get("ok"):
                        raise RuntimeError(f"ground_truth {name!r} ({item!r}) failed: {out.get('error')}")
                    raw_res = out["result"]
                    fail_field = entry.get("fail_if_true")
                    if fail_field and isinstance(raw_res, dict) and raw_res.get(fail_field):
                        raise RuntimeError(f"ground_truth {name!r} ({item!r}): {fail_field} is true")
                    mapped[str(item)] = _apply_extract(raw_res, entry.get("extract"))
                snaps[name] = mapped
                continue

            call_args = _render_snapshot_value(entry.get("args") or {}, fields, snaps)
            out = session.call(verb_id, call_args)
            if not out.get("ok"):
                raise RuntimeError(f"ground_truth {name!r} failed: {out.get('error')}")
            raw_res = out["result"]
            fail_field = entry.get("fail_if_true")
            if fail_field and isinstance(raw_res, dict) and raw_res.get(fail_field):
                raise RuntimeError(f"ground_truth {name!r}: {fail_field} is true")
            snaps[name] = _apply_extract(raw_res, entry.get("extract"))

        redactions_map: dict[str, str] = {}
        task_emails = {
            e.lower()
            for text in (str(fields.get("prompt", "")), *[str(v) for v in task.values() if isinstance(v, str)])
            for e in _EMAIL_RE.findall(text)
        }
        for red in self.spec.get("redactions") or []:
            if red.get("kind") == "email_from_page_title":
                excluded = task_emails | {e.lower() for e in red.get("exclude", []) if isinstance(e, str)}
                title = session.page_title(red["url"])
                for found in _EMAIL_RE.findall(title):
                    if found.lower() not in excluded:
                        redactions_map[found] = red["replacement"]
        if redactions_map:
            snaps["_redactions"] = redactions_map
        return snaps

    def check(
        self,
        task: dict[str, Any],
        rendered: dict[str, Any],
        before: dict[str, Any],
        after: dict[str, Any],
        *,
        final_message: str = "",
    ) -> dict[str, Any]:
        fields = {
            **{k: v for k, v in task.items() if isinstance(v, (str, int, float, bool))},
            **{k: v for k, v in rendered.items() if isinstance(v, (str, int, float, bool))},
        }
        return evaluate_checks(self.spec, fields, before, after, final_message=final_message,
                               engine=os.environ.get("CHECK_ENGINE", "dafny"))

    def redactions(self, before: dict[str, Any]) -> dict[str, str]:
        return dict(before.get("_redactions") or {})
