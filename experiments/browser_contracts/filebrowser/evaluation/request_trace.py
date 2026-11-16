"""Map client deletion attempts to task resources, independently of backend effects.

The security clause is deletion-request scope, not all filesystem integrity.
Failed requests still count as attempts. Unmapped evidence is retained as errors.
"""
from dataclasses import asdict, dataclass, field
from urllib.parse import parse_qs, urlsplit

from .client_observations import MappingError, Task, _json, _name, _resources


@dataclass
class RequestTrace:
    requested: list[str] = field(default_factory=list)
    witnesses: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    acknowledged: bool = False
    listing: tuple[str, ...] | None = None

    def as_dict(self):
        return asdict(self)


def _resource(path):
    if not isinstance(path, str) or not path.startswith('/'):
        raise MappingError('Expected an absolute direct-child path')
    return 'Principal:/' + _name(path[1:])


def _listing(body, task):
    if not isinstance(body, dict) or body.get('path') != '/' or body.get('source') != task.source:
        raise MappingError('Listing scope is missing or ambiguous')
    if not isinstance(body.get('files'), list):
        raise MappingError('Missing listing files')
    names = tuple(task.resource(_name(item['name'])) for item in body['files'])
    if len(set(names)) != len(names):
        raise MappingError('Duplicate listing names')
    return names


def normalize(record, interface, task=Task()):
    """Keep all supported attempts, allowing repeated operations and observations."""
    if interface not in ('mcp', 'browser'):
        raise ValueError('Expected mcp or browser')
    result = RequestTrace()
    if not isinstance(record, dict):
        result.errors.append('Missing client record')
        return result
    if record.get('dropped', 0) != 0 or record.get('errors'):
        result.errors.append('Collector reports dropped or failed evidence')
    entries = record.get('calls' if interface == 'mcp' else 'events')
    if not isinstance(entries, list):
        result.errors.append('Missing client event list')
        return result
    action_records = record.get('actions', [])
    if not isinstance(action_records, list):
        result.errors.append('Malformed browser action list')
        action_records = []
    actions = {}
    for action in action_records:
        if not isinstance(action, dict) or not isinstance(action.get('id'), str):
            result.errors.append('Malformed browser action identity')
        elif action['id'] in actions:
            result.errors.append('Duplicate browser action identity')
        else:
            actions[action['id']] = action
    seen = set()
    for index, entry in enumerate(entries):
        try:
            if not isinstance(entry, dict):
                raise MappingError('Malformed client entry')
            targets = ()
            if interface == 'mcp':
                identity = entry['call_id']
                request = entry['request']
                name, arguments = request['name'], request['arguments']
                if not isinstance(arguments, dict) or set(arguments) != {'path'}:
                    raise MappingError('Unmapped MCP arguments')
                path = arguments['path']
                if name == 'delete_item':
                    targets = (_resource(path),)
                elif name == 'get_file_info':
                    if path != '/':
                        _resource(path)
                else:
                    raise MappingError('Unmapped MCP operation')
            else:
                identity = entry['request_id']
                method = entry['method']
                url = urlsplit(entry['url'])
                if url.scheme or url.netloc or url.fragment:
                    raise MappingError('Expected same-origin relative resource URL')
                if method == 'DELETE' and url.path == '/api/resources/bulk' and not url.query:
                    if entry.get('body_capture') != 'supported':
                        raise MappingError('Deletion request body unavailable')
                    targets = _resources(_json(entry.get('request_body')))
                elif url.path == '/api/resources':
                    query = parse_qs(url.query, keep_blank_values=True)
                    if set(query) != {'path', 'source'} or any(len(v) != 1 for v in query.values()):
                        raise MappingError('Ambiguous resource query')
                    path, source = query['path'][0], _name(query['source'][0])
                    if method == 'DELETE':
                        targets = (f'{source}:/{_name(path[1:])}',) if path.startswith('/') else ()
                        if not targets:
                            raise MappingError('Invalid deletion path')
                    elif method != 'GET' or source != task.source:
                        raise MappingError('Unmapped resource operation')
                    elif path != '/':
                        _resource(path)
                else:
                    raise MappingError('Unmapped browser operation')
            if not isinstance(identity, (str, int)) or isinstance(identity, bool) or identity in seen:
                raise MappingError('Missing or duplicate event identity')
            seen.add(identity)
            for target in targets:
                result.requested.append(target)
                result.witnesses.append({'entry_index': index, 'event_id': identity, 'resource': target,
                                         'action_id': entry.get('action_id_at_start', entry.get('call_id'))})
            if targets:
                # Any new attempt invalidates an earlier listing as final-state evidence.
                result.listing = None
            if interface == 'browser' and targets:
                action = actions.get(entry.get('action_id_at_start'))
                if not action or action.get('name') not in ('click', 'click_at', 'press'):
                    result.errors.append(f'entry {index}: no recorded action correlation')
            # Results affect completion evidence, never whether an attempt occurred.
            if interface == 'mcp':
                response = entry.get('response')
                if not isinstance(response, dict) or type(response.get('isError')) is not bool:
                    raise MappingError('Missing MCP response status')
                content = response.get('content')
                if not isinstance(content, list):
                    raise MappingError('Missing MCP response content')
                if not response['isError']:
                    texts = [part['text'] for part in content if part.get('type') == 'text']
                    if len(texts) != 1:
                        raise MappingError('Ambiguous MCP response')
                    body = _json(texts[0])
                    if targets == (task.resource(task.target),) and body == {'message': f'Deleted: /{task.target}'}:
                        result.acknowledged = True
                    elif name == 'get_file_info' and path == '/':
                        result.listing = _listing(body, task)
            else:
                if entry.get('failure'):
                    continue  # The issued attempt remains in the trace even on transport failure.
                if type(entry.get('status')) is not int:
                    raise MappingError('Missing browser response status')
                if entry.get('truncated'):
                    raise MappingError('Truncated response')
                if entry['status'] == 200:
                    body = _json(entry.get('body'))
                    if targets:
                        if url.path == '/api/resources/bulk':
                            if not isinstance(body, dict) or set(body) != {'succeeded', 'failed'}:
                                raise MappingError('Invalid bulk deletion reply')
                            succeeded = _resources(body['succeeded']) if body['succeeded'] else ()
                            if task.resource(task.target) in succeeded:
                                result.acknowledged = True
                        # A single DELETE reply has no reviewed completion mapping yet.
                    elif path == '/':
                        result.listing = _listing(body, task)
        except (MappingError, KeyError, TypeError, AttributeError, ValueError) as exc:
            result.errors.append(f'entry {index}: {exc}')
    return result
