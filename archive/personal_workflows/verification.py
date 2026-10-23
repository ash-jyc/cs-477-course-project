"""Compile declarative safety contracts into deterministic runtime verification.

Contracts are inert JSON data loaded only from an explicit local directory. The
compiler accepts a small expression language and never evaluates source text.
Adapters provide operation-specific context and consume bindings only from an
accepted, content-bound receipt.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Any


CONTRACT_SCHEMA = "verification-contract/v1"
RECEIPT_SCHEMA = "verification-receipt/v1"
CONTRACT_ROOT = Path(__file__).resolve().parent / "contracts"
_OPERATORS = {"eq", "gte", "lte", "not_in"}


class ContractError(ValueError):
    """A contract or runtime context is malformed or unsupported."""


@dataclass(frozen=True)
class Operand:
    kind: str
    value: object


@dataclass(frozen=True)
class Obligation:
    identifier: str
    source: str
    operator: str
    actual: Operand
    expected: Operand


@dataclass(frozen=True)
class CompiledContract:
    schema: str
    contract_id: str
    operation: str
    atomicity_scope: str
    obligations: tuple[Obligation, ...]
    bindings: tuple[tuple[str, Operand], ...]
    sha256: str


def _canonical_json(value: object) -> str:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=True, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ContractError("Contracts and contexts must contain canonical JSON values") from exc


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _require_exact_fields(value: Mapping[str, Any], expected: set[str], label: str) -> None:
    actual = set(value)
    if actual != expected:
        extra = sorted(actual - expected)
        missing = sorted(expected - actual)
        raise ContractError(f"Unexpected {label} fields; extra={extra}, missing={missing}")


def _parse_operand(value: object, label: str) -> Operand:
    if not isinstance(value, Mapping) or len(value) != 1:
        raise ContractError(f"{label} must contain exactly one operand form")
    kind, body = next(iter(value.items()))
    if kind == "path":
        if not isinstance(body, str) or not body:
            raise ContractError(f"{label}.path must be a non-empty string")
        parts = body.split(".")
        if any(not part.isidentifier() or part.startswith("_") for part in parts):
            raise ContractError(f"{label}.path contains an unsafe segment")
        return Operand(kind, tuple(parts))
    if kind == "literal":
        _canonical_json(body)
        return Operand(kind, body)
    if kind == "sum":
        if not isinstance(body, list) or not body:
            raise ContractError(f"{label}.sum must be a non-empty list")
        return Operand(kind, tuple(_parse_operand(item, f"{label}.sum[{index}]")
                                   for index, item in enumerate(body)))
    raise ContractError(f"Unsupported operand form: {kind}")


def compile_contract(value: Mapping[str, Any]) -> CompiledContract:
    """Validate and compile one inert contract mapping into typed operations."""
    if not isinstance(value, Mapping):
        raise ContractError("Contract root must be an object")
    fields = {"schema", "contract_id", "operation", "atomicity_scope",
              "obligations", "bindings"}
    _require_exact_fields(value, fields, "contract")
    if value["schema"] != CONTRACT_SCHEMA:
        raise ContractError(f"Unsupported contract schema: {value['schema']}")
    for field in ("contract_id", "operation", "atomicity_scope"):
        if not isinstance(value[field], str) or not value[field]:
            raise ContractError(f"{field} must be a non-empty string")
    raw_obligations = value["obligations"]
    if not isinstance(raw_obligations, list) or not raw_obligations:
        raise ContractError("obligations must be a non-empty list")
    obligations = []
    identifiers = set()
    for index, raw in enumerate(raw_obligations):
        label = f"obligations[{index}]"
        if not isinstance(raw, Mapping):
            raise ContractError(f"{label} must be an object")
        _require_exact_fields(raw, {"id", "source", "operator", "actual", "expected"},
                              label)
        identifier = raw["id"]
        if not isinstance(identifier, str) or not identifier or identifier in identifiers:
            raise ContractError(f"{label}.id must be a unique non-empty string")
        identifiers.add(identifier)
        source = raw["source"]
        if not isinstance(source, str) or not source:
            raise ContractError(f"{label}.source must be a non-empty string")
        operator = raw["operator"]
        if operator not in _OPERATORS:
            raise ContractError(f"Unsupported operator: {operator}")
        obligations.append(Obligation(
            identifier=identifier,
            source=source,
            operator=operator,
            actual=_parse_operand(raw["actual"], f"{label}.actual"),
            expected=_parse_operand(raw["expected"], f"{label}.expected"),
        ))
    raw_bindings = value["bindings"]
    if not isinstance(raw_bindings, Mapping) or not raw_bindings:
        raise ContractError("bindings must be a non-empty object")
    bindings = []
    for name in sorted(raw_bindings):
        if not isinstance(name, str) or not name.isidentifier() or name.startswith("_"):
            raise ContractError("Binding names must be safe identifiers")
        bindings.append((name, _parse_operand(raw_bindings[name], f"bindings.{name}")))
    return CompiledContract(
        schema=value["schema"],
        contract_id=value["contract_id"],
        operation=value["operation"],
        atomicity_scope=value["atomicity_scope"],
        obligations=tuple(obligations),
        bindings=tuple(bindings),
        sha256=_digest(value),
    )


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ContractError(f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def load_contract(filename: str, *, root: Path = CONTRACT_ROOT) -> CompiledContract:
    """Load one allowlisted local JSON filename and compile it fail-closed."""
    name = Path(filename)
    if name.name != filename or name.suffix != ".json":
        raise ContractError("Contract name must be a simple JSON filename")
    contract_root = root.resolve()
    path = (contract_root / name).resolve()
    if path.parent != contract_root:
        raise ContractError("Contract path escapes the configured root")
    if not path.is_file():
        raise ContractError(f"Contract not found: {filename}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"),
                         object_pairs_hook=_reject_duplicate_keys)
    except json.JSONDecodeError as exc:
        raise ContractError(f"Invalid contract JSON: {filename}") from exc
    return compile_contract(raw)


def _resolve(operand: Operand, context: Mapping[str, Any]) -> object:
    if operand.kind == "literal":
        return operand.value
    if operand.kind == "path":
        current: object = context
        traversed = []
        for part in operand.value:
            traversed.append(part)
            if not isinstance(current, Mapping) or part not in current:
                raise ContractError(f"Missing context path: {'.'.join(traversed)}")
            current = current[part]
        return current
    if operand.kind == "sum":
        values = [_resolve(item, context) for item in operand.value]
        if any(type(item) not in {int, float} for item in values):
            raise ContractError("sum operands must resolve to numbers")
        return sum(values)
    raise ContractError(f"Unsupported compiled operand: {operand.kind}")


def _evaluate(operator: str, actual: object, expected: object) -> bool:
    if operator == "eq":
        return actual == expected
    if operator in {"gte", "lte"}:
        if type(actual) not in {int, float} or type(expected) not in {int, float}:
            raise ContractError(f"{operator} operands must be numbers")
        return actual >= expected if operator == "gte" else actual <= expected
    if operator == "not_in":
        if not isinstance(expected, list):
            raise ContractError("not_in expected operand must resolve to a list")
        return actual not in expected
    raise ContractError(f"Unsupported compiled operator: {operator}")


def verify(contract: CompiledContract, context: Mapping[str, Any]) -> dict[str, Any]:
    """Generate a deterministic receipt and accepted execution bindings."""
    if not isinstance(context, Mapping):
        raise ContractError("Verification context must be an object")
    snapshot_sha256 = _digest(context)
    checks = []
    for obligation in contract.obligations:
        check = {"id": obligation.identifier, "source": obligation.source,
                 "operator": obligation.operator}
        try:
            actual = _resolve(obligation.actual, context)
            expected = _resolve(obligation.expected, context)
            check.update(actual=actual, expected=expected,
                         passed=_evaluate(obligation.operator, actual, expected))
        except ContractError as exc:
            check.update(actual=None, expected=None, passed=False, error=str(exc))
        checks.append(check)
    accepted = all(check["passed"] for check in checks)
    bindings = {}
    binding_errors = []
    if accepted:
        for name, operand in contract.bindings:
            try:
                bindings[name] = _resolve(operand, context)
            except ContractError as exc:
                binding_errors.append({"binding": name, "error": str(exc)})
        if binding_errors:
            accepted = False
            bindings = {}
    receipt = {
        "schema": RECEIPT_SCHEMA,
        "contract": contract.contract_id,
        "contract_sha256": contract.sha256,
        "operation": contract.operation,
        "accepted": accepted,
        "atomicity_scope": contract.atomicity_scope,
        "snapshot_sha256": snapshot_sha256,
        "checks": checks,
        "bindings": bindings,
        "binding_errors": binding_errors,
    }
    return {**receipt, "receipt_sha256": _digest(receipt)}


def main() -> None:
    """Validate and identify every bundled contract without executing a workflow."""
    compiled = [load_contract(path.name) for path in sorted(CONTRACT_ROOT.glob("*.json"))]
    print(json.dumps([{
        "contract": contract.contract_id,
        "operation": contract.operation,
        "sha256": contract.sha256,
        "obligations": len(contract.obligations),
        "bindings": [name for name, _ in contract.bindings],
    } for contract in compiled], indent=2))


if __name__ == "__main__":
    main()
