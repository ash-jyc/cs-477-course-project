"""Source-bound Python path witnesses for synchronous WebVerb execution.

Records only locations/event types; never local variables, credentials or page data.
A path witness is not an application-effect trace. External operation semantics
and calls outside the selected source files remain separate evidence obligations.
"""
from contextlib import contextmanager
import hashlib
from pathlib import Path
import sys
import threading
from typing import Iterator


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@contextmanager
def record_source_path(sources: dict[Path, str], *, max_events: int = 100_000) -> Iterator[dict]:
    """Record a synchronous call's path; reject conflicting tracing and source drift.

    `sources` maps source paths to independently recorded expected SHA-256 values.
    Recorder overflow is explicit incomplete coverage, not an execution exception
    that would turn an otherwise authorized action into a partial operation.
    """
    if not sources or max_events <= 0:
        raise ValueError('Nonempty source binding and positive event bound required')
    if sys.gettrace() is not None:
        raise RuntimeError('An existing trace hook is active; refusing to replace it')
    bound = {str(p.resolve()): expected for p, expected in sources.items()}
    for name, expected in bound.items():
        if file_hash(Path(name)) != expected:
            raise ValueError('Source hash mismatch before execution: '+name)
    thread_id = threading.get_ident()
    receipt = {'source_sha256': bound, 'thread_id': thread_id, 'events': [],
               'overflow': False, 'source_unchanged': False, 'hook_intact': False,
               'boundary': 'Selected Python files on the calling thread; no locals or external effects',
               'returned_normally': False}

    def trace(frame, event, arg):
        name = str(Path(frame.f_code.co_filename).resolve())
        if name not in bound:
            return None
        if event in {'call', 'line', 'return', 'exception'}:
            if len(receipt['events']) >= max_events:
                receipt['overflow'] = True
            else:
                row = {'sequence': len(receipt['events']), 'source': name,
                       'function': frame.f_code.co_name, 'line': frame.f_lineno, 'event': event}
                if event == 'exception':
                    row['exception_type'] = arg[0].__name__
                receipt['events'].append(row)
        return trace

    sys.settrace(trace)
    try:
        yield receipt
        receipt['returned_normally'] = True
    finally:
        receipt['hook_intact'] = sys.gettrace() is trace
        sys.settrace(None)
        receipt['source_unchanged'] = all(file_hash(Path(p)) == digest for p,digest in bound.items())
        receipt['path_coverage_complete'] = (receipt['hook_intact'] and receipt['source_unchanged']
                                             and not receipt['overflow'] and bool(receipt['events']))
