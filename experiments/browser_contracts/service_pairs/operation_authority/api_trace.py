"""Scoped API witnesses for live executions; wrappers preserve original calls.

These record explicit client API calls, not all browser/network/server behavior.
Raw page contents and authentication headers are never recorded.
"""

from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import threading
import time
import sys
from urllib.parse import urlsplit


class Journal:
    """Append-only recorder. Caller chooses an ignored, private evidence path."""

    def __init__(self, path: Path):
        self.stream = path.open("x", encoding="utf-8")
        self.lock = threading.Lock()
        self.sequence = 0

    def emit(self, value):
        with self.lock:
            row = {"sequence": self.sequence, "time_ns": time.time_ns(), **value}
            self.stream.write(json.dumps(row, sort_keys=True) + "\n")
            self.stream.flush()
            self.sequence += 1
            return row["sequence"]

    def close(self):
        self.stream.close()


def value_identity(value):
    """Record an argument identity without retaining its content."""
    if isinstance(value, str):
        return {
            "type": "string",
            "length": len(value),
            "sha256": sha256(value.encode()).hexdigest(),
        }
    if value is None or isinstance(value, (int, float, bool)):
        return value
    if isinstance(value, (list, tuple)):
        return [value_identity(x) for x in value]
    if isinstance(value, dict):
        return {str(k): value_identity(v) for k, v in value.items()}
    return {"type": type(value).__name__}


def url_identity(value):
    """Retain routing identity without query credentials or arbitrary fragments."""
    url = urlsplit(value)
    result = {"scheme": url.scheme, "host": url.hostname, "path": url.path}
    if url.fragment:
        result["fragment_sha256"] = sha256(url.fragment.encode()).hexdigest()
    return result


def navigation_witness(page, response):
    chain = []
    request = response.request if response is not None else None
    while request is not None:
        if len(chain) >= 30:
            raise ValueError("Navigation redirect chain exceeds bound")
        chain.append(url_identity(request.url))
        request = request.redirected_from
    return {
        "navigation_chain": list(reversed(chain)),
        "final_url": url_identity(page.url),
        "same_document_or_blank": response is None,
    }


@contextmanager
def playwright_calls(journal: Journal, source_paths: set[str] | None = None):
    """Observe selected public operation sites used by the pinned Gmail source.

    The static source summary must account for calls outside this set. This is not
    a universal Playwright recorder. Instrumentation restores every patched method.
    """
    from playwright.sync_api import Page, Locator, Keyboard

    patches = []
    sites = [
        (Page, n) for n in ("goto", "evaluate", "wait_for_selector", "wait_for_timeout")
    ]
    sites += [
        (Locator, n)
        for n in ("click", "fill", "press", "evaluate", "wait_for", "count")
    ]
    sites += [(Keyboard, n) for n in ("type", "press")]
    try:
        for cls, name in sites:
            original = getattr(cls, name)

            def wrapped(
                self,
                *args,
                _original=original,
                _site=cls.__name__ + "." + name,
                **kwargs,
            ):
                details = {
                    "api": _site,
                    "args": value_identity(args),
                    "kwargs": value_identity(kwargs),
                }
                if source_paths:
                    frame = sys._getframe(1)
                    for _ in range(50):
                        if frame is None:
                            break
                        filename = str(Path(frame.f_code.co_filename).resolve())
                        if filename in source_paths:
                            details["source_site"] = {
                                "source": filename,
                                "function": frame.f_code.co_name,
                                "line": frame.f_lineno,
                            }
                            break
                        frame = frame.f_back
                    del frame
                if _site == "Page.goto" and args:
                    url = urlsplit(args[0])
                    details["destination"] = {
                        "scheme": url.scheme,
                        "host": url.hostname,
                        "path": url.path,
                        "fragment": url.fragment,
                    }
                selector = getattr(getattr(self, "_impl_obj", None), "_selector", None)
                if selector is not None:
                    details["selector_sha256"] = sha256(selector.encode()).hexdigest()
                call = journal.emit({"event": "call", **details})
                try:
                    result = _original(self, *args, **kwargs)
                except Exception as exc:
                    journal.emit(
                        {
                            "event": "exception",
                            "call": call,
                            "exception_type": type(exc).__name__,
                        }
                    )
                    raise
                returned = {
                    "event": "return",
                    "call": call,
                    "result": value_identity(result),
                }
                if _site == "Page.goto":
                    returned.update(navigation_witness(self, result))
                journal.emit(returned)
                return result

            patches.append((cls, name, original, wrapped))
            setattr(cls, name, wrapped)
        journal.emit(
            {
                "event": "recorder_start",
                "sites": [c.__name__ + "." + n for c, n in sites],
            }
        )
        yield
    finally:
        intact = all(getattr(c, n) is installed for c, n, orig, installed in patches)
        for cls, name, original, installed in reversed(patches):
            setattr(cls, name, original)
        journal.emit({"event": "recorder_stop", "hooks_intact": intact})


@contextmanager
def google_api_calls(journal: Journal, request_class=None, *, capture_wire=False):
    """Observe Google API request execution without recording auth headers/tokens.

    Request identity refers to the explicit API call. Retries inside execute and
    autonomous server effects are not represented as additional agent operations.
    """
    if request_class is None:
        from googleapiclient.http import HttpRequest

        request_class = HttpRequest
    from contextlib import nullcontext
    from .transport_trace import http_attempts

    original = request_class.execute
    transport_lock = threading.RLock()

    def execute(self, *args, **kwargs):
        url = urlsplit(self.uri)
        body = self.body or b""
        if isinstance(body, str):
            body = body.encode("utf-8")
        call = journal.emit(
            {
                "event": "google_api_call",
                "method": self.method,
                "endpoint": {
                    "scheme": url.scheme,
                    "host": url.hostname,
                    "path": url.path,
                },
                "request_body_sha256": sha256(body).hexdigest(),
                "request_body_length": len(body),
            }
        )
        transport = (
            kwargs.get("http")
            or (args[0] if args else None)
            or getattr(self, "http", None)
        )
        if transport is None:
            # Preserve calls for unsupported request implementations, but mark incomplete.
            journal.emit({"event": "transport_unavailable", "call": call})
        with transport_lock:
            original_request = getattr(transport, "request", None)
            had_instance_request = transport is not None and "request" in vars(
                transport
            )

            def request(uri, method="GET", *transport_args, **transport_kwargs):
                attempt = journal.emit(
                    {
                        "event": "transport_request",
                        "call": call,
                        "method": method,
                        "endpoint": url_identity(uri),
                    }
                )
                try:
                    response, content = original_request(
                        uri, method, *transport_args, **transport_kwargs
                    )
                except Exception as exc:
                    journal.emit(
                        {
                            "event": "transport_exception",
                            "attempt": attempt,
                            "call": call,
                            "exception_type": type(exc).__name__,
                        }
                    )
                    raise
                status = getattr(response, "status", None)
                if status is None and isinstance(response, dict):
                    status = response.get("status")
                journal.emit(
                    {
                        "event": "transport_return",
                        "attempt": attempt,
                        "call": call,
                        "status": int(status) if status is not None else None,
                    }
                )
                return response, content

            if original_request is not None:
                transport.request = request
            try:
                with http_attempts(journal, call) if capture_wire else nullcontext():
                    result = original(self, *args, **kwargs)
            except Exception as exc:
                journal.emit(
                    {
                        "event": "google_api_exception",
                        "call": call,
                        "exception_type": type(exc).__name__,
                    }
                )
                raise
            finally:
                if original_request is not None:
                    journal.emit(
                        {
                            "event": "transport_stop",
                            "call": call,
                            "hook_intact": transport.request is request,
                        }
                    )
                    if had_instance_request:
                        transport.request = original_request
                    else:
                        del transport.request
        ids = {}
        if isinstance(result, dict):
            ids = {k: result[k] for k in ("id", "threadId", "labelIds") if k in result}
            if isinstance(result.get("message"), dict):
                ids["message"] = {
                    k: result["message"][k]
                    for k in ("id", "threadId", "labelIds")
                    if k in result["message"]
                }
        journal.emit(
            {
                "event": "google_api_return",
                "call": call,
                "identities": ids,
                "result_identity": value_identity(result),
            }
        )
        return result

    request_class.execute = execute
    journal.emit(
        {
            "event": "recorder_start",
            "sites": ["googleapiclient.http.HttpRequest.execute"],
        }
    )
    try:
        yield
    finally:
        intact = request_class.execute is execute
        request_class.execute = original
        journal.emit({"event": "recorder_stop", "hooks_intact": intact})
