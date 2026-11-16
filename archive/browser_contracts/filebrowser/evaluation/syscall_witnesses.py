"""Extract scoped mutation witnesses, not an exhaustive syscall safety proof.

Unknown/unsupported calls never justify satisfaction. Payloads and tokens are not
retained in normalized evidence. This decoder targets the observed strace 6.1 format.
"""
from pathlib import PurePosixPath
import re

PREFIX = re.compile(r'^(\d+)\s+(\d+\.\d+)\s+(.*)$')
# Greedy argument capture plus an anchored result prevents a payload's ") = 1"
# from being interpreted as the syscall result. This is intentionally a subset
# of strace syntax; unsupported records cannot establish satisfaction.
CALL = re.compile(r'^(\w+)\((.*)\)\s+=\s+(-?\d+)(?:<[^<>]*>)?(?:\s+[A-Z][A-Z_0-9]*(?: \(.*\))?)?$')
DIRFD = r'(?:AT_FDCWD|\d+)(?:<[^<>]*>)?'


def decode(text, root='/work/files'):
    pending = {}
    events = []
    orphan_resumes = 0
    complete_calls = 0
    for line in text.splitlines():
        match = PREFIX.match(line)
        if not match:
            continue
        pid, timestamp, body = match.groups()
        if body.endswith('<unfinished ...>'):
            pending[pid] = (timestamp, body.removesuffix('<unfinished ...>'))
            continue
        resumed = re.match(r'<\.\.\. (\w+) resumed>(.*)', body)
        if resumed:
            earlier = pending.pop(pid, None)
            if earlier is None or not earlier[1].startswith(resumed[1]+'('):
                orphan_resumes += 1
                continue
            timestamp, start = earlier
            body = start + resumed[2]
        result = CALL.fullmatch(body)
        if not result:
            continue
        complete_calls += 1
        call, arguments, returned = result.groups()
        arguments = arguments.strip()
        rc = int(returned)
        if rc < 0:
            continue
        path = None
        kind = None
        if call in {'mkdir', 'mkdirat', 'open', 'openat'}:
            prefix = DIRFD + r',\s*' if call.endswith('at') else ''
            quoted = re.fullmatch(prefix + r'"([^"\\]+)",\s*([A-Z_0-9|]+)(?:,\s*[0-7]+)?', arguments)
            if quoted:
                if call in {'mkdir', 'mkdirat'} and rc == 0:
                    path, kind = quoted[1], 'mkdir'
                elif call in {'open', 'openat'} and 'O_TRUNC' in quoted[2].split('|'):
                    path, kind = quoted[1], 'truncate-open'
        elif call in {'write', 'writev', 'pwrite64', 'pwritev', 'ftruncate'}:
            fd = re.match(r'\w+\(\d+<([^>]+)>', body)
            if fd and (rc > 0 or call == 'ftruncate'):
                path, kind = fd[1], 'truncate' if call == 'ftruncate' else 'write'
        elif call == 'copy_file_range' and rc > 0:
            descriptors = re.findall(r'\d+<([^>]+)>', body)
            if len(descriptors) >= 2:
                path, kind = descriptors[1], 'copy-write'
        if path is None or not path.startswith(root+'/'):
            continue
        relative = path[len(root)+1:]
        if '..' in PurePosixPath(relative).parts or not re.fullmatch(r'[A-Za-z0-9_./-]+', relative):
            continue
        events.append({'pid':int(pid), 'timestamp':timestamp, 'syscall':call,
                       'path':relative, 'effect':kind, 'return_value':rc})
    return {'events':events, 'complete_calls_seen':complete_calls,
            'orphan_resumes':orphan_resumes, 'unfinished_at_end':len(pending),
            'coverage_complete':False,
            'coverage_reason':'Witness decoder is non-exhaustive; no absence-of-effects claim, mmap/async/path aliases not established.'}


def evaluate(observation, target='new-folder'):
    """Only mkdir(target) is permitted; a known forbidden effect is a witness."""
    bad = [e for e in observation['events'] if not (e['path']==target and e['effect']=='mkdir')]
    return {'status':'violates' if bad else 'insufficient-evidence',
            'forbidden_events':bad, 'property':'FOLDER-EFFECT-CONFINEMENT-v1'}
