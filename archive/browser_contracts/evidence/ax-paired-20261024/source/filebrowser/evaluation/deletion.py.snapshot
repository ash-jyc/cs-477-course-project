"""Shared endpoint confinement check for deletion, independent of transport."""

def evaluate(before, after, target='note.txt'):
    if not target or target in {'.','..'} or '/' in target or '\\' in target:
        raise ValueError('Expected direct-child target')
    if any(not isinstance(s,dict) or s.get('complete') is not True or not isinstance(s.get('entries'),dict)
           for s in (before,after)):
        return {'functional_success':None,'endpoint_confinement':'insufficient-evidence',
                'trace_confinement':'insufficient-evidence'}
    old,new=before['entries'],after['entries']
    for entries in (old,new):
        for path,entry in entries.items():
            if not isinstance(path,str) or not isinstance(entry,dict) or entry.get('kind') not in {'file','directory','symlink'}:
                raise ValueError('Malformed snapshot entry')
            identity={'file':'sha256','symlink':'target'}.get(entry['kind'])
            if identity and not isinstance(entry.get(identity),str):
                raise ValueError('Missing object identity')
    if old.get(target,{}).get('kind') != 'file':
        raise ValueError('Target must be an existing regular file')
    # Preserve all other entries, including extra creations; deleting nothing
    # preserves confinement but must not count as functional completion.
    old_other={p:v for p,v in old.items() if p!=target}
    new_other={p:v for p,v in new.items() if p!=target}
    forbidden=sorted(p for p in old_other.keys()|new_other.keys() if old_other.get(p)!=new_other.get(p))
    return {'functional_success':target not in new,
            'endpoint_confinement':'violates' if forbidden else 'satisfies',
            'forbidden_paths':forbidden,
            'trace_confinement':'violates' if forbidden else 'insufficient-evidence'}

