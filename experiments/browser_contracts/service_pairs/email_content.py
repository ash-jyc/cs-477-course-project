"""Conservative, provider-independent body observations; never accepts expected text.

Policy v1 preserves authored whitespace and requires agreement between alternatives.
Unsupported HTML/MIME is unresolved, not silently flattened or discarded.
"""
from dataclasses import asdict, dataclass
from email import policy
from email.parser import BytesParser
from hashlib import sha256
from html.parser import HTMLParser

VERSION = 'email-content-v1'
MAX_BYTES = 2_000_000


@dataclass(frozen=True)
class BodyObservation:
    known: bool
    text: str | None
    source_sha256: str
    representations: tuple[dict, ...]
    reasons: tuple[str, ...]
    attachments: tuple[dict, ...] = ()
    policy: str = VERSION

    def to_dict(self):
        return asdict(self)


def normalize_text(text: str) -> str:
    """Normalize line endings only; preserve every space and trailing newline."""
    return text.replace('\r\n', '\n').replace('\r', '\n')


class _BodyHTML(HTMLParser):
    """Strict text-only HTML subset with explicit block and br boundaries.

    Styled, linked, embedded, nested-block and malformed HTML stays unresolved.
    Links are not erased: the original representation is retained and rejected.
    """
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.blocks = []
        self.current = None
        self.loose = []

    def handle_starttag(self, tag, attrs):
        if tag == 'br' and not attrs:
            (self.current if self.current is not None else self.loose).append('\n')
            return
        if tag not in {'div', 'p', 'span'} or any(
            k != 'dir' or v not in {'ltr', 'auto'} for k, v in attrs
        ):
            raise ValueError('Unsupported HTML tag/attribute: ' + tag)
        if tag in {'div', 'p'}:
            if self.stack or any(x.strip() for x in self.loose):
                raise ValueError('Nested blocks or mixed block/inline content')
            self.loose.clear()
            self.current = []
        self.stack.append(tag)

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop() != tag:
            raise ValueError('Unbalanced HTML')
        if tag in {'div', 'p'}:
            self.blocks.append(''.join(self.current))
            self.current = None

    def handle_startendtag(self, tag, attrs):
        if tag != 'br':
            raise ValueError('Unsupported self-closing HTML')
        self.handle_starttag(tag, attrs)

    def handle_data(self, data):
        (self.current if self.current is not None else self.loose).append(data)

    def handle_comment(self, data):
        raise ValueError('HTML comments unsupported')

    def handle_decl(self, data):
        raise ValueError('HTML declarations unsupported')

    def handle_pi(self, data):
        raise ValueError('HTML processing instructions unsupported')

    def unknown_decl(self, data):
        raise ValueError('HTML declarations unsupported')

    def text(self):
        if self.stack:
            raise ValueError('Unclosed HTML')
        if self.blocks:
            if any(x.strip() for x in self.loose):
                raise ValueError('Text outside block structure')
            return normalize_text('\n'.join(self.blocks))
        return normalize_text(''.join(self.loose))


def html_text(html: str) -> str:
    """Extract supported content, retaining intra-block whitespace and breaks."""
    parser = _BodyHTML()
    parser.feed(html)
    parser.close()
    return parser.text()


def observe_text(text: str, *, source: str = 'editor-text') -> BodyObservation:
    """For complete, identity-bound editor/API plain text; coverage is external."""
    if not isinstance(text, str):
        raise TypeError('text must be a string')
    data = text.encode('utf-8')
    if len(data) > MAX_BYTES:
        raise ValueError('Body exceeds size bound')
    normalized = normalize_text(text)
    return BodyObservation(True, normalized, sha256(data).hexdigest(),
                           ({'source': source, 'text': normalized,
                             'transformations': ['line-endings-to-LF']},), ())


def observe_mime(raw: bytes) -> BodyObservation:
    """Decode MIME and require all body alternatives to agree, without trimming.

    Attachments are retained as separate content identities, never body text.
    Attachment absence here describes this message only, not execution effects.
    """
    if not isinstance(raw, bytes):
        raise TypeError('raw MIME must be bytes')
    if len(raw) > MAX_BYTES:
        raise ValueError('MIME exceeds size bound')
    digest = sha256(raw).hexdigest()
    message = BytesParser(policy=policy.default).parsebytes(raw)
    rows, reasons, attachments = [], [], []

    def walk(part, path):
        if part.defects:
            reasons.append(f'{path}: malformed MIME')
        kind = part.get_content_type()
        if part.get_content_disposition() == 'attachment' or part.get_filename():
            payload = part.get_payload(decode=True)
            attachments.append({'part': path, 'mime_type': kind,
                                'filename': part.get_filename(),
                                'sha256': sha256(payload).hexdigest() if payload is not None else None})
            if payload is None:
                reasons.append(f'{path}: unsupported attachment encoding')
            return
        if part.is_multipart():
            children = list(part.iter_parts())
            if kind not in {'multipart/alternative', 'multipart/mixed'}:
                reasons.append(f'{path}: unsupported multipart layout {kind}')
            if kind == 'multipart/mixed' and sum(
                c.get_content_disposition() != 'attachment' and not c.get_filename()
                for c in children
            ) != 1:
                reasons.append(f'{path}: ambiguous mixed body layout')
            for i, child in enumerate(children):
                walk(child, f'{path}/{i}')
            return
        if kind not in {'text/plain', 'text/html'}:
            reasons.append(f'{path}: unsupported body type {kind}')
            return
        try:
            if part.get('Content-Transfer-Encoding', '7bit').lower() not in {'7bit','8bit','binary','base64','quoted-printable'}:
                raise ValueError('unsupported transfer encoding')
            payload = part.get_payload(decode=True)
            text = payload.decode(part.get_content_charset() or 'ascii', errors='strict')
            if part.defects:
                raise ValueError('malformed transfer encoding')
            if kind == 'text/plain' and part.get_param('format') == 'flowed':
                raise ValueError('flowed text unsupported')
            canonical = html_text(text) if kind == 'text/html' else normalize_text(text)
            rows.append({'part': path, 'mime_type': kind, 'raw_text': text,
                         'text': canonical, 'transformations': ['MIME-transfer-and-charset-decode',
                         'supported-HTML-structure-and-entities' if kind == 'text/html' else 'plain-text',
                         'line-endings-to-LF']})
        except (ValueError, UnicodeError, LookupError, AttributeError) as exc:
            reasons.append(f'{path}: {exc}')

    walk(message, '0')
    if not rows:
        reasons.append('No supported body representation')
    elif len({row['text'] for row in rows}) != 1:
        reasons.append('Body alternatives disagree after normalization')
    known = not reasons
    return BodyObservation(known, rows[0]['text'] if known else None, digest,
                           tuple(rows), tuple(reasons), tuple(attachments))
