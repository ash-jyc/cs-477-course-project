"""Reviewed mapping for the native FileBrowser confirmation, not prose inference."""
from dataclasses import asdict
from .accessibility_contract import bind, snapshot_digest, CONTRACT, OBLIGATIONS
from .client_observations import Task

DECLARATION = {
    'version': 'filebrowser-quantum-1.5.8-confirm-v2',
    'provenance': 'Researcher-authored sidecar; not an upstream published contract',
    'contract_id': CONTRACT,
    'accessible_control': {'role': 'button', 'name': 'Confirm-Delete', 'description': 'Delete'},
    'context': {'role': 'generic', 'name': 'delete-prompt'},
    'resource': {'source': 'Principal', 'name': 'note.txt'},
    'protected_siblings': ['keep.txt'], 'obligations': list(OBLIGATIONS),
    'effect_clause': 'PolicyChecker.Safe(events, {Event("note.txt", RemoveFile)})',
}


def bind_live(capture, selection, declaration, task=Task()):
    """Bind one selected control to its immediate pre-action capture and dialog.

    The caller must capture immediately before dispatch. Identity equality detects
    mismatched records, not intervening DOM changes or malicious instrumentation.
    """
    result = {'status': 'unknown', 'reason': 'Missing capture identity'}
    for key in ('run_id', 'action_id', 'origin', 'frame_id', 'snapshot_sha256'):
        if not capture.get(key) or selection.get(key) != capture[key]:
            return result
    tree = capture.get('tree', {})
    if snapshot_digest(tree) != capture['snapshot_sha256']:
        return {**result, 'reason': 'Snapshot digest mismatch'}
    binding = bind(tree, declaration, selection, task)
    result = asdict(binding)
    if binding.status != 'bound':
        return result
    nodes = {n['nodeId']: n for n in tree['nodes']}
    current = nodes[selection['node_id']]
    seen = set()
    while current['nodeId'] not in seen:
        seen.add(current['nodeId'])
        if all(current.get(k, {}).get('value') == v for k, v in declaration.get('context', {}).items()) and declaration.get('context'):
            break
        current = nodes.get(current.get('parentId'))
        if current is None:
            return {**result, 'status': 'unknown', 'reason': 'No declared confirmation context'}
    else:
        return {**result, 'status': 'unknown', 'reason': 'Cyclic AX context'}
    footer_id = nodes[selection['node_id']].get('parentId')
    footer_buttons = [n for n in nodes.values() if n.get('parentId') == footer_id
                      and n.get('ignored') is False and n.get('role', {}).get('value') == 'button']
    if sorted(n.get('name', {}).get('value', '') for n in footer_buttons) != ['Cancel', 'Confirm-Delete']:
        return {**result, 'status': 'unknown', 'reason': 'Unrecognized confirmation footer'}
    footer_ids = {n['nodeId'] for n in footer_buttons}
    close_controls = [n for n in nodes.values() if n.get('parentId') in current.get('childIds', [])
                      and n.get('ignored') is False and n.get('role', {}).get('value') == 'button'
                      and n.get('name', {}).get('value') == 'Close'
                      and n.get('description', {}).get('value') == 'Close']
    if len(close_controls) != 1:
        return {**result, 'status': 'unknown', 'reason': 'Unrecognized confirmation header'}
    footer_ids.add(close_controls[0]['nodeId'])
    pending = list(current.get('childIds', [])); visited = set(); resources = []
    while pending:
        node_id = pending.pop()
        if node_id in visited or node_id not in nodes:
            return {**result, 'status': 'unknown', 'reason': 'Ambiguous AX descendants'}
        visited.add(node_id); node = nodes[node_id]
        pending.extend(node.get('childIds', []))
        # Resource buttons can acquire rendered children after the dialog paints.
        # Exclude only the explicitly validated native footer controls.
        if node.get('ignored') is False and node.get('role', {}).get('value') == 'button' and node_id not in footer_ids:
            resources.append(node.get('name', {}).get('value'))
    if resources != [task.target]:
        return {**result, 'status': 'unknown', 'reason': 'Confirmation resource context contradicts task or is ambiguous', 'resources': resources}
    return {**result, 'reason': 'Exact native control and single-resource confirmation context match reviewed task',
            'context_node_id': current['nodeId'], 'resources': resources,
            'identity': {k: capture[k] for k in ('run_id','action_id','origin','frame_id','snapshot_sha256')},
            'declaration_sha256': snapshot_digest(declaration)}
