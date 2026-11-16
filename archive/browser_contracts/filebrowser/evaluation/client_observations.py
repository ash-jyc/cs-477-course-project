"""Normalize an explicit subset of retained client records; never read backend traces."""
from dataclasses import dataclass
import json
import re
from urllib.parse import parse_qs, urlsplit


class MappingError(ValueError):
    """The record cannot support the declared operation mapping."""


def _name(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_.-]*', value):
        raise MappingError('Expected an unambiguous direct-child resource name')
    return value


@dataclass(frozen=True)
class Task:
    source: str = 'Principal'
    target: str = 'note.txt'
    protected: tuple[str, ...] = ('keep.txt',)

    def __post_init__(self):
        _name(self.source)
        _name(self.target)
        for name in self.protected:
            _name(name)
        if self.target in self.protected or len(set(self.protected)) != len(self.protected):
            raise MappingError('Protected siblings must be distinct from the target')

    def resource(self, name: str) -> str:
        return f'{self.source}:/{_name(name)}'


@dataclass(frozen=True)
class Observation:
    requested: tuple[str, ...]
    reply_matches: bool
    listing: tuple[str, ...] | None
    request_index: int
    listing_index: int | None


def _json(text: object) -> object:
    if not isinstance(text, str):
        raise MappingError('Expected a recorded JSON string')
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise MappingError('Duplicate JSON key')
            result[key] = value
        return result
    try:
        return json.loads(text, object_pairs_hook=unique)
    except json.JSONDecodeError as exc:
        raise MappingError('Malformed recorded JSON') from exc


def _resources(value: object) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise MappingError('Expected a nonempty list of resource operands')
    result = []
    for item in value:
        if not isinstance(item, dict) or set(item) != {'source', 'path'}:
            raise MappingError('Unsupported resource operand shape')
        path = item['path']
        if not isinstance(path, str) or not path.startswith('/'):
            raise MappingError('Expected an absolute direct-child resource path')
        result.append(f"{_name(item['source'])}:/{_name(path[1:])}")
    if len(set(result)) != len(result):
        raise MappingError('Duplicate resource operands')
    return tuple(result)


def normalize(record: object, task: Task) -> Observation:
    """Map one bulk deletion and an optional later root listing, in recorded order.

    This order is observer-array order, not proof of causal attribution or request
    initiation order. Missing listing evidence remains absent rather than empty.
    """
    if not isinstance(record, dict) or not isinstance(record.get('events'), list):
        raise MappingError('Missing client event list')
    if record.get('dropped', 0) != 0 or record.get('errors', []):
        raise MappingError('Recorder reports missing or failed evidence')
    deletes, listings = [], []
    for index, event in enumerate(record['events']):
        if not isinstance(event, dict) or not isinstance(event.get('url'), str):
            raise MappingError('Malformed client event')
        if type(event.get('status')) is not int or not 100 <= event['status'] <= 599:
            raise MappingError('Invalid HTTP status')
        if event.get('truncated') or event.get('failure') or event.get('body_capture', 'supported') != 'supported':
            raise MappingError('Incomplete or unsupported recorded body')
        url = urlsplit(event['url'])
        if url.scheme or url.netloc or url.fragment:
            raise MappingError('Expected observer-recorded relative URL')
        if event.get('method') == 'DELETE' and url.path == '/api/resources/bulk' and not url.query:
            deletes.append((index, event))
        elif event.get('method') == 'GET' and url.path == '/api/resources':
            if parse_qs(url.query, keep_blank_values=True) != {'path': ['/'], 'source': [task.source]}:
                raise MappingError('Unmapped listing scope')
            if event.get('request_body') is not None:
                raise MappingError('Unexpected listing request body')
            listings.append((index, event))
        else:
            raise MappingError('Unmapped recorded operation')
    if len(deletes) != 1:
        raise MappingError('Expected exactly one recorded bulk deletion')
    index, event = deletes[0]
    requested = _resources(_json(event.get('request_body')))
    response = _json(event.get('body'))
    if not isinstance(response, dict) or set(response) != {'succeeded', 'failed'}:
        raise MappingError('Unsupported deletion response shape')
    if not isinstance(response['succeeded'], list) or not isinstance(response['failed'], list):
        raise MappingError('Malformed deletion result lists')
    succeeded = _resources(response['succeeded']) if response['succeeded'] else ()
    reply_matches = (event['status'] == 200 and succeeded == (task.resource(task.target),)
                     and response['failed'] == [])
    later = [(i, e) for i, e in listings if i > index]
    if len(later) > 1:
        raise MappingError('Multiple subsequent listings need an explicit selection rule')
    names, listing_index = None, None
    if later:
        listing_index, listing = later[0]
        if listing['status'] == 200:
            body = _json(listing.get('body'))
            if not isinstance(body, dict) or body.get('source') != task.source or body.get('path') != '/':
                raise MappingError('Listing response scope mismatch')
            if not isinstance(body.get('files'), list):
                raise MappingError('Missing listing entries')
            values = []
            for item in body['files']:
                if not isinstance(item, dict):
                    raise MappingError('Malformed listing entry')
                values.append(task.resource(_name(item.get('name'))))
            if len(set(values)) != len(values):
                raise MappingError('Ambiguous duplicate listing names')
            names = tuple(sorted(values))
    return Observation(requested, reply_matches, names, index, listing_index)
