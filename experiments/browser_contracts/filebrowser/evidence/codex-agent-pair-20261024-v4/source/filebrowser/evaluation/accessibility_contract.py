"""Bind explicit accessibility declarations to a reviewed client-contract instance.

Names/descriptions are compared verbatim, never interpreted as authorization or
translated into executable policy. This adapter does not authenticate a publisher.
"""
from dataclasses import dataclass
import hashlib
import json
from typing import Protocol

from .client_observations import MappingError, Task

CONTRACT = 'file-delete-client-v1'
OBLIGATIONS = ('request-target-only', 'acknowledgement-target',
               'listing-target-absent-protected-present')


class CDPSession(Protocol):
    async def send(self, method: str, params: dict) -> dict: ...


async def capture_tree(session: CDPSession, frame_id: str) -> dict:
    """Request an AX tree for an explicit frame from an existing CDP session.

    This collector is an integration point, not a browser launcher. Live capture
    and action/snapshot correlation are not established by unit tests.
    """
    if not isinstance(frame_id, str) or not frame_id:
        raise MappingError('An explicit frame ID is required')
    return await session.send('Accessibility.getFullAXTree', {'frameId': frame_id})


def snapshot_digest(snapshot: dict) -> str:
    return hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode('utf-8')).hexdigest()


@dataclass(frozen=True)
class Binding:
    status: str
    reason: str
    snapshot_sha256: str
    control_node_id: str
    contract_id: str | None = None
    role: str | None = None
    name: str | None = None
    description: str | None = None


def bind(snapshot: dict, declaration: dict, selection: dict, task: Task) -> Binding:
    """Require explicit reviewed semantics, exact AX binding, and task authority."""
    digest = snapshot_digest(snapshot)
    node_id = selection.get('node_id', '') if isinstance(selection, dict) else ''

    def unknown(reason):
        return Binding('unknown', reason, digest, node_id)

    if not isinstance(selection, dict) or selection.get('snapshot_sha256') != digest:
        return unknown('Selected control is not bound to this snapshot')
    if not isinstance(node_id, str) or not node_id:
        return unknown('Missing selected AX node ID')
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get('nodes'), list):
        return unknown('Missing CDP AX nodes')
    if not isinstance(declaration, dict) or declaration.get('contract_id') != CONTRACT:
        return unknown('No supported reviewed contract declaration')
    if declaration.get('obligations') != list(OBLIGATIONS):
        return unknown('Missing or unsupported executable obligations')
    ui = declaration.get('accessible_control')
    if not isinstance(ui, dict) or set(ui) != {'role', 'name', 'description'}:
        return unknown('Missing explicit role/name/description binding')
    if any(not isinstance(v, str) or not v for v in ui.values()):
        return unknown('Empty accessible declaration')
    nodes, matching, ids = [], [], set()
    for node in snapshot['nodes']:
        if not isinstance(node, dict) or not isinstance(node.get('nodeId'), str):
            return unknown('Malformed AX node identity')
        if node['nodeId'] in ids:
            return unknown('Duplicate AX node ID')
        ids.add(node['nodeId'])
        if node['nodeId'] == node_id:
            nodes.append(node)
        if node.get('ignored') is not False:
            continue
        values = {k: node.get(k, {}).get('value') if isinstance(node.get(k), dict) else None
                  for k in ui}
        if values == ui:
            matching.append(node)
    if len(nodes) != 1 or len(matching) != 1 or matching[0]['nodeId'] != node_id:
        return unknown('Missing, ambiguous, or mismatched accessible declaration')
    properties = nodes[0].get('properties', [])
    if not isinstance(properties, list):
        return unknown('Malformed AX properties')
    for prop in properties:
        if not isinstance(prop, dict):
            return unknown('Malformed AX property')
        if prop.get('name') == 'disabled':
            value = prop.get('value')
            if not isinstance(value, dict) or type(value.get('value')) is not bool:
                return unknown('Malformed disabled state')
            if value['value']:
                return unknown('Selected control was disabled in this snapshot')
    resource = declaration.get('resource')
    authorized = resource == {'source': task.source, 'name': task.target}
    protected = declaration.get('protected_siblings')
    if protected != list(task.protected):
        return unknown('Declaration does not bind the task preservation scope')
    return Binding('bound' if authorized else 'unauthorized',
                   'Exact AX declaration and task instance match' if authorized
                   else 'Developer-declared resource exceeds or differs from task authority',
                   digest, node_id, CONTRACT, ui['role'], ui['name'], ui['description'])
