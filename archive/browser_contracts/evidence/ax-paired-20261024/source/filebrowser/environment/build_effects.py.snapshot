"""Build a no-mount trace image using explicit, pinned local inputs."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import tarfile
from .lab import docker, preflight, BINARY_SHA256, HERE

IMAGE = 'cs477-filesystem-effects:v1'
TRACER = {
    'usr/bin/strace': ('strace', '0e69fa123b3d9732645ce1ac8c89819d100f83cdc9e52a80565d9ad8e7d8cf28'),
    'usr/lib/aarch64-linux-gnu/libunwind-ptrace.so.0.0.0': ('libunwind-ptrace.so.0', '4fd238f2c31f07d5d0c328a6fca79fadc306b39dad94125e569b3dd36b5101a2'),
    'usr/lib/aarch64-linux-gnu/libunwind-aarch64.so.8.0.1': ('libunwind-aarch64.so.8', '66664e02b6905e7ba822423b559da50f7fc0c12a2e5aebbce3b3aa218c063f7d'),
    'usr/lib/aarch64-linux-gnu/libunwind.so.8.0.1': ('libunwind.so.8', 'a8347c4c628d0e738e84967c1b7bd7cbbd0ae29b7f98cb1e9470692cb13ced58'),
}
DOCKERFILE = '''FROM python:3.11-slim@sha256:baf89808ec37adeaab83cec287adb4a2afa4a11c1d51e961c7ec737877e61af6
LABEL org.cs477.environment="filesystem-lab-v1" org.cs477.experiment="deletion-effects-v1"
COPY --chmod=0555 filebrowser /filebrowser
COPY --chmod=0555 tracer/ /opt/tracer/
COPY --chmod=0555 code/ /opt/lab/
USER 10001:10001
WORKDIR /work
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/work LD_LIBRARY_PATH=/opt/tracer
ENTRYPOINT ["python", "/opt/lab/initialize_effects.py"]
'''


def build(binary, tracer):
    entries = {'Dockerfile': DOCKERFILE.encode()}
    for name, path, expected in [('filebrowser', binary, BINARY_SHA256)] + [
            ('tracer/'+name, tracer/source, digest) for source, (name,digest) in TRACER.items()]:
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f'Pinned input hash mismatch: {name}')
        entries[name] = data
    for name, path in {
        'initialize_effects.py':HERE/'initialize_effects.py',
        'effect_window.py':HERE/'effect_window.py', 'tunnel.py':HERE/'tunnel.py',
        'deletion_fault_proxy.py':HERE.parent/'faults/deletion_fault_proxy.py',
        'folder_contract.py':HERE.parent/'evaluation/folder_contract.py',
    }.items():
        entries['code/'+name] = path.read_bytes()
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode='w') as stream:
        for name, data in sorted(entries.items()):
            info = tarfile.TarInfo(name); info.size = len(data); info.mode = 0o644
            stream.addfile(info, io.BytesIO(data))
    docker('build','--network=none','-t',IMAGE,'-',data=archive.getvalue(),timeout=180)
    return {'image_id':docker('image','inspect',IMAGE,'--format','{{.Id}}').strip(),
            'input_sha256':{name:hashlib.sha256(data).hexdigest() for name,data in entries.items()}}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',type=Path,required=True)
    parser.add_argument('--tracer',type=Path,required=True)
    parser.add_argument('--receipt',type=Path,required=True)
    args=parser.parse_args(); preflight()
    if args.receipt.exists():raise ValueError('Receipt must be new')
    result=build(args.binary,args.tracer)
    args.receipt.parent.mkdir(parents=True,exist_ok=True)
    args.receipt.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(result['image_id'])


if __name__=='__main__':main()
