"""Observe HTTP request attempts below httplib2 redirect and retry loops.

Only endpoint identities and statuses are retained. Bodies, headers, cookies and
credential refresh responses never enter this journal. This is an HTTP request
boundary, not a packet recorder or proof of remote effects.
"""

from contextlib import contextmanager
import hashlib
import http.client
import inspect
from pathlib import Path
from urllib.parse import urljoin

from .api_trace import url_identity


@contextmanager
def http_attempts(journal, call: int, http_class=None):
    """Cover every conn.request within the selected httplib2 execution window."""
    if http_class is None:
        from httplib2 import Http

        http_class = Http
    original = http_class._conn_request
    source = Path(inspect.getfile(original))
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    journal.emit(
        {"event": "wire_start", "call": call, "transport_source_sha256": source_hash}
    )

    def connection_request(self, conn, request_uri, method, body, headers):
        request_original = conn.request
        response_original = conn.getresponse
        previous = {
            name: (name in vars(conn), vars(conn).get(name))
            for name in ("request", "getresponse")
        }
        pending = None
        scheme = "https" if isinstance(conn, http.client.HTTPSConnection) else "http"
        supported = isinstance(conn, http.client.HTTPConnection)
        endpoint_base = f"{scheme}://{conn.host}:{conn.port}/"
        if not supported:
            journal.emit({"event": "wire_unsupported", "call": call})

        def request(verb, url, *args, **kwargs):
            nonlocal pending
            pending = journal.emit(
                {
                    "event": "wire_request",
                    "call": call,
                    "method": verb,
                    "endpoint": url_identity(urljoin(endpoint_base, url)),
                }
            )
            try:
                return request_original(verb, url, *args, **kwargs)
            except Exception as exc:
                journal.emit(
                    {
                        "event": "wire_exception",
                        "call": call,
                        "attempt": pending,
                        "exception_type": type(exc).__name__,
                    }
                )
                pending = None
                raise

        def response(*args, **kwargs):
            nonlocal pending
            try:
                result = response_original(*args, **kwargs)
            except Exception as exc:
                journal.emit(
                    {
                        "event": "wire_exception",
                        "call": call,
                        "attempt": pending,
                        "exception_type": type(exc).__name__,
                    }
                )
                pending = None
                raise
            event = {
                "event": "wire_return",
                "call": call,
                "attempt": pending,
                "status": result.status,
            }
            location = result.getheader("location")
            if location:
                event["redirect"] = url_identity(urljoin(endpoint_base, location))
            journal.emit(event)
            pending = None
            return result

        conn.request = request
        conn.getresponse = response
        try:
            return original(self, conn, request_uri, method, body, headers)
        finally:
            journal.emit(
                {
                    "event": "wire_connection_stop",
                    "call": call,
                    "hooks_intact": conn.request is request
                    and conn.getresponse is response,
                    "pending_attempt": pending,
                }
            )
            for name, (existed, value) in previous.items():
                if existed:
                    setattr(conn, name, value)
                else:
                    delattr(conn, name)

    http_class._conn_request = connection_request
    try:
        yield
    finally:
        intact = http_class._conn_request is connection_request
        http_class._conn_request = original
        journal.emit(
            {
                "event": "wire_stop",
                "call": call,
                "hooks_intact": intact,
                "source_unchanged": hashlib.sha256(source.read_bytes()).hexdigest()
                == source_hash,
            }
        )
