"""Summarize writable shared file mappings in retained strace streams.

This audit does not infer memory stores. It checks whether the stream contains a
successful mapping/protection sequence that could modify a file through MAP_SHARED.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
from browser_contracts.filebrowser.evaluation.syscall_witnesses import PREFIX
from browser_contracts.paths import PACKAGE_ROOT


HERE = (PACKAGE_ROOT / 'filebrowser')
EVIDENCE = HERE / 'evidence/delete-proxy'
DEFAULT_RAW_DIR = Path('.contracts-local/pair-selection')


def _calls(text):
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
        call = re.fullmatch(r'(\w+)\((.*)\)\s+=\s+(.+)', body)
        if call:
            yield pid, timestamp, call.groups()


def _integer(value):
    try:
        return int(value, 0)
    except ValueError:
        if re.fullmatch(r'[0-9]+', value):
            return int(value, 10)
        raise


def audit(text):
    """Return a sanitized audit of file-backed shared mappings and protections."""
    mappings = []
    counts = {
        'successful_mmaps': 0,
        'file_backed_mmaps': 0,
        'file_backed_mmaps_without_fd_annotation': 0,
        'shared_file_mmaps': 0,
        'initially_writable_shared_file_mmaps': 0,
        'successful_writable_mprotect': 0,
        'writable_mprotect_overlaps_shared_file_map': 0,
        'successful_mremap': 0,
        'mremap_old_range_overlaps_shared_file_map': 0,
        'successful_msync': 0,
    }

    for pid, _, (call, arguments, result) in _calls(text):
        args = [argument.strip() for argument in arguments.split(',')]
        if call == 'mmap' and len(args) >= 6:
            if result.startswith('MAP_FAILED'):
                continue
            try:
                address = _integer(result.split()[0])
                length = _integer(args[1])
                descriptor = args[4]
            except (ValueError, IndexError):
                continue
            counts['successful_mmaps'] += 1
            annotation = re.fullmatch(r'-?\d+<[^<>]+>', descriptor)
            try:
                file_backed = bool(annotation) or _integer(descriptor) >= 0
            except ValueError:
                file_backed = False
            if not file_backed:
                continue
            counts['file_backed_mmaps'] += 1
            if not annotation:
                counts['file_backed_mmaps_without_fd_annotation'] += 1
            flags = set(args[3].split('|'))
            shared = bool({'MAP_SHARED', 'MAP_SHARED_VALIDATE'} & flags)
            if not shared:
                continue
            prot = set(args[2].split('|'))
            counts['shared_file_mmaps'] += 1
            writable = 'PROT_WRITE' in prot
            counts['initially_writable_shared_file_mmaps'] += int(writable)
            mappings.append((pid, address, address + length, writable))
        elif call == 'mprotect' and len(args) >= 3 and result.strip() == '0':
            if 'PROT_WRITE' not in args[2].split('|'):
                continue
            try:
                address, length = _integer(args[0]), _integer(args[1])
            except ValueError:
                continue
            counts['successful_writable_mprotect'] += 1
            if any(address < end and start < address + length
                   for _, start, end, _ in mappings):
                counts['writable_mprotect_overlaps_shared_file_map'] += 1
        elif call == 'mremap' and len(args) >= 3 and not result.startswith(('-1', 'MAP_FAILED')):
            try:
                old_address, old_length = _integer(args[0]), _integer(args[1])
                new_address = _integer(result.split()[0])
                new_length = _integer(args[2])
            except (ValueError, IndexError):
                continue
            counts['successful_mremap'] += 1
            overlapping = any(old_address < end and start < old_address + old_length
                              for _, start, end, _ in mappings)
            if overlapping:
                counts['mremap_old_range_overlaps_shared_file_map'] += 1
                mappings.append((pid, new_address, new_address + new_length, True))
        elif call == 'msync' and result.strip() == '0':
            counts['successful_msync'] += 1
    return counts


def run(raw_dir=DEFAULT_RAW_DIR):
    expected = {}
    for mode in ('clean', 'fault'):
        for interface in ('browser', 'mcp'):
            data = json.loads((EVIDENCE / 'fd-binding-v8' / mode /
                               f'{interface}-effects.json').read_text())
            expected[(mode, interface)] = data['context_trace_sha256']

    streams = {}
    for mode in ('clean', 'fault'):
        raw = (raw_dir / f'delete-proxy-{mode}' / 'raw.trace').read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if any(expected[(mode, interface)] != digest for interface in ('browser', 'mcp')):
            raise ValueError(f'full trace hash mismatch for {mode}')
        streams[mode] = {'sha256': digest,
                         'audit': audit(raw.decode('utf-8', 'replace'))}

    output = {'streams': streams,
              'scope': 'Successful syscall evidence only; MAP_SHARED file mappings are audited for writable protection. Memory stores and unobserved kernel effects are not inferred.',
              'runtime_trials_added': 0}
    destination = EVIDENCE / 'mmap-audit.json'
    destination.write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw-dir', type=Path, default=DEFAULT_RAW_DIR)
    run(parser.parse_args().raw_dir)
