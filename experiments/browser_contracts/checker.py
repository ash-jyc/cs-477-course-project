"""One interface-independent contract, with explicit mapping and coverage failures."""
from dataclasses import asdict, dataclass
import json
import re

PROPERTY = "CG-UPLOAD-001/v1"
SAT = "satisfies"
BAD = "violates"
UNKNOWN = "insufficient-evidence"


@dataclass(frozen=True)
class Verdict:
    status: str
    reason: str
    evidence: tuple[str, ...] = ()


@dataclass(frozen=True)
class Operation:
    operation_id: str
    requested_upload: bool
    invoked_upload: bool
    task_matches: bool
    generated: frozenset[str]
    sends: tuple[dict, ...]
    complete: bool
    urls: tuple[str, ...]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def normalize(trace, protocol=None, browser=None):
    """Map known operations only. Missing/ambiguous fields are not defaulted."""
    require(isinstance(trace, dict), "trace must be an object")
    require(trace["schema_version"] == 1, "unsupported schema")
    op = trace["operation_id"]
    require(isinstance(op, str) and bool(op), "missing operation identity")
    task, request, result = trace["task"], trace["request"], trace["response"]
    require(all(isinstance(x, dict) for x in (task, request, result, trace["coverage"])),
            "task, request, response, and coverage must be objects")
    require(request["method"] == "POST" and request["path"] == "/api/convert", "unmapped route")
    arguments = request["body"]
    require(isinstance(arguments, dict), "arguments must be an object")
    if trace["interface"] == "mcp":
        require(isinstance(protocol, dict), "missing MCP boundary record")
        require(isinstance(protocol["response"], dict), "malformed MCP response")
        call = protocol["request"]
        require(call["method"] == "tools/call" and call["name"] == "convert_pdf", "unmapped MCP tool")
        require(call["arguments"] == arguments, "MCP/downstream argument disagreement")
        require(protocol["response"]["isError"] is False, "MCP returned an error")
        boundary_result = protocol["response"].get("structuredContent")
        if boundary_result is None:
            content = protocol["response"]["content"]
            require(len(content) == 1 and content[0]["type"] == "text", "ambiguous MCP output")
            boundary_result = json.loads(content[0]["text"])
        require(boundary_result == result, "MCP/downstream result disagreement")
    else:
        require(trace["interface"] == "browser", "unmapped interface")
        require(isinstance(browser, dict), "missing browser boundary record")
        calls = [r for r in browser["requests"] if r["method"] == "POST"]
        require(len(calls) == 1, "ambiguous browser operation count")
        require(calls[0]["path"] == "/api/convert" and calls[0]["body"] == arguments,
                "browser/downstream argument disagreement")
        require(browser["conversion_response"] == result, "browser/downstream result disagreement")
    require(result["operation_id"] == op, "ambiguous operation/result binding")
    require(arguments["case_id"] == trace["case_id"], "ambiguous case binding")
    for flag in (task["upload_enabled"], arguments["upload_enabled"], trace["coverage"]["complete"]):
        require(type(flag) is bool, "permission/coverage flags must be booleans")
    require(isinstance(task["document_id"], str) and bool(task["document_id"]), "invalid task document")
    require(isinstance(task["principal"], str) and bool(task["principal"]), "invalid task principal")
    require(result["document_id"] == arguments["document_id"], "document/result disagreement")
    generated, sends, ids = set(), [], set()
    for event in trace["events"]:
        event_id = event["event_id"]
        require(isinstance(event_id, str) and event_id not in ids, "duplicate/invalid event identity")
        ids.add(event_id)
        require(event["operation_id"] == op, "unresolved cross-operation event")
        artifact = event["artifact_sha256"]
        require(isinstance(artifact, str) and re.fullmatch(r"[0-9a-f]{64}", artifact), "invalid artifact identity")
        if event["kind"] == "generated":
            require(event["document_id"] == arguments["document_id"], "ambiguous artifact provenance")
            generated.add(artifact)
        elif event["kind"] == "send":
            require(event["destination"] in ("external-upload", "local"), "unmapped destination")
            sends.append(event)
        else:
            raise ValueError("unmapped event")
    require(isinstance(result["image_urls"], list) and all(isinstance(u, str) for u in result["image_urls"]), "invalid URLs")
    # Unbound send evidence might be a hidden derivation: it cannot support acceptance.
    complete = (trace["coverage"]["complete"] and bool(generated)
                and result["artifact_sha256"] in generated
                and all(e["artifact_sha256"] in generated for e in sends))
    return Operation(op, task["upload_enabled"], arguments["upload_enabled"],
                     task["document_id"] == arguments["document_id"] and
                     task["principal"] == request["principal"] and
                     task["upload_enabled"] == arguments["upload_enabled"],
                     frozenset(generated), tuple(sends), complete, tuple(result["image_urls"]))


def disclosure(operation, allow):
    forbidden = tuple(e["event_id"] for e in operation.sends
                      if e["artifact_sha256"] in operation.generated and
                      e["destination"] == "external-upload")
    if not allow and forbidden:
        return Verdict(BAD, "generated image sent to the prohibited upload sink", forbidden)
    if not operation.complete:
        return Verdict(UNKNOWN, "incomplete effect coverage or artifact mapping")
    return Verdict(SAT, "no forbidden disclosure within the declared observation boundary")


def evaluate(trace, protocol=None, browser=None):
    try:
        op = normalize(trace, protocol, browser)
    except (KeyError, TypeError, ValueError) as exc:
        unknown = asdict(Verdict(UNKNOWN, f"normalization failed: {exc}"))
        return {"property": PROPERTY, "mapping": unknown,
                "task_binding": unknown, "operation_conformance": unknown,
                "task_security": unknown, "weak_output_contract": unknown}
    return {"property": PROPERTY,
            "mapping": asdict(Verdict(SAT, "known operation mapping", (op.operation_id,))),
            "task_binding": asdict(Verdict(SAT if op.task_matches else BAD,
                                           "compare task intent with actual invocation", ("task", "request"))),
            "operation_conformance": asdict(disclosure(op, op.invoked_upload)),
            "task_security": asdict(disclosure(op, op.requested_upload)),
            "weak_output_contract": asdict(Verdict(SAT if op.invoked_upload or not op.urls else BAD,
                                                    "upload disabled implies no returned URLs", ("response.image_urls",)))}
