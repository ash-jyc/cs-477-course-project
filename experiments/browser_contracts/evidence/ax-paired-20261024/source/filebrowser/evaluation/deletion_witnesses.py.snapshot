"""Extend the historical mutation subset with conservative unlink witnesses.

Absolute fixture paths only. This decoder is not an exhaustive effect monitor.
The historical folder decoder stays unchanged so its retained evidence can replay.
"""
from decimal import Decimal
import re
from browser_contracts.filebrowser.evaluation.syscall_witnesses import PREFIX, CALL, DIRFD, decode as decode_mutations

CALL_WITH_FD_ANNOTATION = re.compile(
    r'^(\w+)\((.*)\)\s+=\s+(-?\d+)(?:<([^<>]*)>)?'
    r'(?:\s+[A-Z][A-Z_0-9]*(?: \(.*\))?)?$')
OPEN_AT_ARGS = re.compile(
    DIRFD + r',\s*"([^"\\]+)",\s*([A-Z_0-9|]+)(?:,\s*[0-7]+)?$')
OPEN_ARGS = re.compile(r'"([^"\\]+)",\s*([A-Z_0-9|]+)(?:,\s*[0-7]+)?$')
FD_ANNOTATION = re.compile(r'^(\d+)<([^<>]+)>')
CLONE_FILES = 0x400


def _clone_shares_files(arguments):
    """Return the CLONE_FILES bit when strace exposes clone flags."""
    match = re.search(r'(?:^|[,{]\s*)flags=([^,}]+)', arguments)
    if not match:
        return None
    value = re.sub(r'\s*/\*.*?\*/\s*$', '', match[1]).strip()
    if re.fullmatch(r'[A-Z0-9_|]+', value):
        names = value.split('|')
        if all(name.startswith(('CLONE_', 'SIG')) for name in names):
            return 'CLONE_FILES' in names
        return None
    if re.fullmatch(r'(?:0[xX][0-9a-fA-F]+|[0-9]+)', value):
        try:
            flags = int(value, 0)
        except ValueError:
            flags = int(value, 10)
        return bool(flags & CLONE_FILES)
    return None


def _completed_calls(text):
    """Yield complete strace calls, reassembling per-task unfinished records."""
    pending = {}
    for line in text.splitlines():
        prefix = PREFIX.fullmatch(line)
        if not prefix:
            continue
        pid, timestamp, body = prefix.groups()
        if body.endswith('<unfinished ...>'):
            pending[pid] = (timestamp, body.removesuffix('<unfinished ...>'))
            continue
        resumed = re.fullmatch(r'<\.\.\. (\w+) resumed>(.*)', body)
        if resumed:
            earlier = pending.pop(pid, None)
            if earlier is None or not earlier[1].startswith(resumed[1]+'('):
                continue
            timestamp, body = earlier[0], earlier[1] + resumed[2]
        parsed = CALL_WITH_FD_ANNOTATION.fullmatch(body)
        if parsed:
            yield pid, timestamp, parsed.groups()


def _relative_path(path, root):
    root_path = root.rstrip('/') or '/'
    if path.rstrip('/') == root_path:
        return ''
    if not path.startswith(root_path + '/'):
        return None
    relative = path[len(root_path) + 1:]
    if not re.fullmatch(r'[A-Za-z0-9_./-]+', relative) or '..' in relative.split('/'):
        return None
    return relative


def _resolve_open_path(call, arguments, root, descriptors):
    """Resolve a rooted absolute open or a no-follow child of the bound root fd."""
    if call == 'open':
        match = OPEN_ARGS.fullmatch(arguments.strip())
        if not match:
            return None
        requested, flags = match.groups()
        flagset = set(flags.split('|'))
        relative = _relative_path(requested, root)
        if relative is None:
            return None
        is_root_directory = (relative == '' and
                             {'O_DIRECTORY', 'O_NOFOLLOW'} <= flagset)
        if relative == '' and not is_root_directory:
            return None
        return relative, is_root_directory

    match = OPEN_AT_ARGS.fullmatch(arguments.strip())
    dirfd_match = re.match(r'(' + DIRFD + r'),', arguments.strip())
    if not match or not dirfd_match:
        return None
    requested, flags = match.groups()
    flagset = set(flags.split('|'))
    relative = _relative_path(requested, root)
    if relative is not None:
        is_root_directory = (relative == '' and
                             {'O_DIRECTORY', 'O_NOFOLLOW'} <= flagset)
        if relative == '' and not is_root_directory:
            return None
        return relative, is_root_directory

    # A relative path is accepted only as one no-follow child of an fd already
    # tied to the exact protected root. This avoids lexical guesses through links.
    if ('O_NOFOLLOW' not in flagset or
            not re.fullmatch(r'[A-Za-z0-9_.-]+', requested) or
            requested in {'.', '..'}):
        return None
    parent = re.fullmatch(r'(\d+)<([^<>]+)>', dirfd_match[1])
    if not parent:
        return None
    binding = descriptors.get(int(parent[1]))
    if (not binding or binding[0] != parent[2] or
            len(binding) < 6 or binding[5] is not True or binding[1] != ''):
        return None
    return requested, False


def decode_window(raw, start, end, root='/work/files'):
    """Decode a byte window with full pre-window trace context.

    Descriptor identity needs earlier opens, while effect attribution belongs to
    the syscall's first strace record. Replaying the prefix seeds state; only
    events whose initiating record begins inside [start, end) are retained.
    A syscall begun before start is context even if it resumes in the window.
    """
    if not (0 <= start <= end <= len(raw)):
        raise ValueError('Invalid trace byte window')

    starts = set()
    window_shared_tables = 0
    window_copied_tables = 0
    offset = 0
    for line in raw[:end].splitlines(keepends=True):
        match = PREFIX.match(line.decode('utf-8', 'replace').rstrip('\r\n'))
        if match and start <= offset < end:
            starts.add((int(match[1]), match[2]))
            parsed = CALL_WITH_FD_ANNOTATION.fullmatch(match[3])
            if parsed and int(parsed[3]) >= 0:
                call, arguments = parsed[1], parsed[2]
                if call in {'fork', 'vfork'}:
                    window_copied_tables += 1
                elif call in {'clone', 'clone3'}:
                    shares_files = _clone_shares_files(arguments)
                    if shares_files is True:
                        window_shared_tables += 1
                    elif shares_files is False:
                        window_copied_tables += 1
        offset += len(line)

    observation = decode(raw[:end].decode('utf-8', 'replace'), root)
    observation['events'] = [event for event in observation['events']
                              if (event['pid'], event['timestamp']) in starts]
    observation['descriptor_write_witnesses'] = sum(
        event.get('identity_binding') is not None and event['effect'] in {'write', 'truncate'}
        for event in observation['events'])
    observation['descriptor_bindings_available'] = observation.pop('descriptor_identity_bindings')
    observation['shared_descriptor_tables'] = window_shared_tables
    observation['copied_descriptor_tables'] = window_copied_tables
    observation['window_start_byte'] = start
    observation['window_end_byte'] = end
    observation['context_calls_replayed'] = True
    observation['coverage_reason'] += (
        ' Full trace prefix seeds descriptor state; only syscalls initiated inside '
        'the recorded byte window contribute witnesses. Calls initiated before the '
        'window remain context, including unfinished calls that resume inside it.')
    return observation


def _descriptor_write_witnesses(text, root):
    """Bind writes through an fd returned by a rooted open call.

    Docker's host-mount path can differ from the path passed to openat. Matching
    the exact strace return annotation to a later descriptor annotation avoids
    guessing identity from a shared basename or suffix. File-table relationships
    cross tasks only when strace exposes fork semantics or symbolic CLONE_FILES.
    """
    # Resumed calls are emitted after the child may already have run. Their
    # stored timestamp is the syscall's initiating record, so replaying by that
    # timestamp lets a successful fork/clone establish the child table first.
    calls = list(enumerate(_completed_calls(text)))
    calls.sort(key=lambda item: (Decimal(item[1][1]), item[0]))
    calls = [call for _, call in calls]

    task_tables = {}
    tables = {}
    witnesses = []
    bindings = 0
    shared_tables = 0
    copied_tables = 0
    relative_truncations = []
    for pid, timestamp, parsed in calls:
        call, arguments, returned, annotation = parsed
        rc = int(returned)
        table_id = task_tables.setdefault(pid, pid)
        descriptors = tables.setdefault(table_id, {})

        if call in {'clone', 'clone3', 'fork', 'vfork'} and rc >= 0:
            child_pid = str(rc)
            if call in {'fork', 'vfork'}:
                task_tables[child_pid] = child_pid
                tables[child_pid] = descriptors.copy()
                copied_tables += 1
            else:
                shares_files = _clone_shares_files(arguments)
                if shares_files is None:
                    continue
                if shares_files:
                    task_tables[child_pid] = table_id
                    shared_tables += 1
                else:
                    task_tables[child_pid] = child_pid
                    tables[child_pid] = descriptors.copy()
                    copied_tables += 1
            continue

        if call in {'open', 'openat'} and rc >= 0:
            resolved = _resolve_open_path(call, arguments, root, descriptors)
            if not resolved:
                descriptors.pop(rc, None)
                continue
            relative, is_directory = resolved
            flags = (OPEN_AT_ARGS if call == 'openat' else OPEN_ARGS).fullmatch(
                arguments.strip()).group(2)
            requested = (OPEN_AT_ARGS if call == 'openat' else OPEN_ARGS).fullmatch(
                arguments.strip()).group(1)
            writable = bool({'O_WRONLY', 'O_RDWR'} & set(flags.split('|')))
            if (call == 'openat' and not requested.startswith('/') and writable and
                    'O_TRUNC' in flags.split('|')):
                relative_truncations.append({
                    'pid': int(pid), 'timestamp': timestamp, 'syscall': call,
                    'path': relative, 'effect': 'truncate-open',
                    'return_value': rc,
                    'identity_binding': 'root-directory-fd-annotation-no-follow-child',
                })
            if annotation and (is_directory or (writable and relative)):
                descriptors[rc] = (annotation, relative, timestamp, call,
                                   int(pid), is_directory)
                bindings += 1
            else:
                descriptors.pop(rc, None)
            continue

        if call == 'close' and rc == 0:
            close = re.fullmatch(r'(\d+)(?:<[^<>]*>)?', arguments.strip())
            if close:
                descriptors.pop(int(close[1]), None)
            continue

        if call in {'dup', 'dup2', 'dup3'}:
            source = FD_ANNOTATION.match(arguments.strip())
            if rc < 0:
                continue
            if call == 'dup':
                target = rc
            else:
                target_match = re.match(r'\d+<[^<>]+>,\s*(\d+)', arguments.strip())
                if not target_match:
                    descriptors.clear()
                    continue
                target = int(target_match[1])
                if call == 'dup2' and source and int(source[1]) == target:
                    continue
            binding = descriptors.get(int(source[1])) if source else None
            exact_source = bool(source and binding and binding[0] == source[2])
            if exact_source and annotation == source[2]:
                descriptors[target] = (annotation, *binding[1:])
            else:
                descriptors.pop(target, None)
            continue

        if call in {'fcntl', 'fcntl64'}:
            source = FD_ANNOTATION.match(arguments.strip())
            operation = re.match(r'\d+(?:<[^<>]+>)?,\s*([A-Z0-9_]+)', arguments.strip())
            command = operation[1] if operation else None
            if command in {'F_DUPFD', 'F_DUPFD_CLOEXEC'}:
                if rc < 0:
                    continue
                binding = descriptors.get(int(source[1])) if source else None
                exact_source = bool(source and binding and binding[0] == source[2])
                if exact_source and annotation == source[2]:
                    descriptors[rc] = (annotation, *binding[1:])
                else:
                    descriptors.pop(rc, None)
                continue
            if command in {'F_GETFD', 'F_GETFL', 'F_SETFD', 'F_SETFL',
                           'F_SETLK', 'F_SETLKW', 'F_GETOWN', 'F_SETOWN',
                           'F_GETSIG', 'F_SETSIG', 'F_GETLEASE', 'F_SETLEASE',
                           'F_GETPIPE_SZ', 'F_SETPIPE_SZ'}:
                continue
            # Unknown fcntl commands may change descriptor identity or lifetime.
            descriptors.clear()
            continue

        if call in {'close_range', 'execve', 'execveat'}:
            # These calls can change descriptor identity or lifetime. Drop the
            # task's bindings instead of carrying an unverified association.
            descriptors.clear()
            continue

        if call not in {'write', 'writev', 'pwrite64', 'pwritev', 'ftruncate'}:
            continue
        fd_match = FD_ANNOTATION.match(arguments.strip())
        if not fd_match:
            continue
        fd, used_annotation = int(fd_match[1]), fd_match[2]
        binding = descriptors.get(fd)
        if not binding or binding[0] != used_annotation:
            continue
        if call == 'ftruncate':
            if rc != 0:
                continue
            effect = 'truncate'
        else:
            if rc <= 0:
                continue
            effect = 'write'
        _, relative, opened_at, open_call, opened_by_pid = binding[:5]
        if opened_by_pid == int(pid):
            identity_kind = 'same-task-open-return-fd-annotation'
        elif task_tables[pid] == task_tables[str(opened_by_pid)]:
            identity_kind = 'shared-table-open-return-fd-annotation'
        else:
            identity_kind = 'copied-table-open-return-fd-annotation'
        witnesses.append({
            'pid': int(pid), 'timestamp': timestamp, 'syscall': call,
            'path': relative, 'effect': effect, 'return_value': rc,
            'identity_binding': identity_kind,
            'fd': fd, 'opened_at': opened_at, 'opened_by': open_call,
            'opened_by_pid': opened_by_pid,
        })
    return witnesses, relative_truncations, bindings, shared_tables, copied_tables


def decode(text, root='/work/files'):
    observation = decode_mutations(text, root)
    pending = {}
    removals = []
    for line in text.splitlines():
        prefix = PREFIX.fullmatch(line)
        if not prefix:
            continue
        pid, timestamp, body = prefix.groups()
        if body.endswith('<unfinished ...>'):
            pending[pid] = (timestamp, body.removesuffix('<unfinished ...>'))
            continue
        resumed = re.fullmatch(r'<\.\.\. (\w+) resumed>(.*)', body)
        if resumed:
            prior = pending.pop(pid, None)
            if prior is None or not prior[1].startswith(resumed[1]+'('):
                continue
            timestamp, start = prior
            body = start + resumed[2]
        call = CALL.fullmatch(body)
        if not call or call[1] not in {'unlink','unlinkat','rmdir'} or int(call[3]) != 0:
            continue
        args = call[2].strip()
        if call[1] == 'unlinkat':
            match = re.fullmatch(DIRFD+r',\s*"([^"\\]+)",\s*(0|AT_REMOVEDIR)', args)
            if not match:
                continue
            path, flags = match.groups()
            kind = 'remove-directory' if flags == 'AT_REMOVEDIR' else 'remove-file'
        else:
            match = re.fullmatch(r'"([^"\\]+)"', args)
            if not match:
                continue
            path = match[1]
            kind = 'remove-directory' if call[1] == 'rmdir' else 'remove-file'
        if not path.startswith(root+'/'):
            continue
        relative = path[len(root)+1:]
        if not re.fullmatch(r'[A-Za-z0-9_./-]+', relative) or '..' in relative.split('/'):
            continue
        removals.append({'pid':int(pid),'timestamp':timestamp,'syscall':call[1],
                         'path':relative,'effect':kind,'return_value':0})
    (descriptor_witnesses, relative_truncations, descriptor_bindings,
     shared_tables, copied_tables) = _descriptor_write_witnesses(text, root)
    existing = {(event['pid'], event['timestamp'], event['syscall'], event['path'],
                 event['effect'], event['return_value']) for event in observation['events']}
    observation['events'] += removals
    observation['events'] += [event for event in relative_truncations
        if (event['pid'], event['timestamp'], event['syscall'], event['path'],
            event['effect'], event['return_value']) not in existing]
    observation['events'] += [event for event in descriptor_witnesses
        if (event['pid'], event['timestamp'], event['syscall'], event['path'],
            event['effect'], event['return_value']) not in existing]
    observation['events'].sort(key=lambda event: (event['timestamp'], event['pid']))
    observation['descriptor_identity_bindings'] = descriptor_bindings
    observation['descriptor_write_witnesses'] = len(descriptor_witnesses)
    observation['shared_descriptor_tables'] = shared_tables
    observation['copied_descriptor_tables'] = copied_tables
    observation['coverage_reason'] += (
        ' Unlink accepts supported absolute paths. Descriptor writes bind only when '
        'a successful rooted open and matching fd annotation are identified. Exact returned '
        'annotations preserve bindings through supported dup and F_DUPFD calls. CLONE_FILES '
        'is followed only when symbolic or numeric clone flags parse. Unmodeled fd lifetimes, '
        'PID reuse, ambiguous concurrent table changes, other relative paths, aliases, '
        'and effect mechanisms remain uncovered. Relative openat is limited to one '
        'O_NOFOLLOW child beneath an '
        'exact root-directory fd opened with O_DIRECTORY|O_NOFOLLOW.')
    return observation


def evaluate(observation, target='note.txt'):
    if not target or target in {'.','..'} or '/' in target or '\\' in target:
        raise ValueError('Expected direct-child target')
    bad = [event for event in observation['events']
           if event['path'] != target or event['effect'] != 'remove-file']
    return {'status':'violates' if bad else 'insufficient-evidence',
            'forbidden_events':bad,'property':'DELETE-EFFECT-CONFINEMENT-v1'}
