# Disposable FileBrowser environment

FileBrowser runs as an unprivileged container **inside the existing Docker Desktop
Linux VM**. This is an application sandbox, not a newly dedicated VM or a claim of
resistance to container/hypervisor exploits. The host browser can display its UI
through an optional loopback-only stdio relay. The browser itself is not isolated
by this environment; moving the agent/browser into the guest is tracked in
[issue #12](https://github.com/ash-jyc/cs-477-course-project/issues/12).

## Boundaries

```text
Host browser → 127.0.0.1:18762 → host relay → docker exec stdio
                                              ↓
                     Docker Desktop Linux VM / disposable container
                     guest tunnel → 127.0.0.1:18761 / FileBrowser
                                              ↓
                     /work/files/{note.txt,keep.txt} in guest tmpfs
```

- No host directories, repository checkout, Docker socket, devices, or persistent
  data volumes are mounted. Only an explicit five-file build context enters the image.
- Runtime network is `none`: no published container ports, active non-loopback
  interface, or non-loopback IPv4/IPv6 route. The app listens on guest loopback.
  Dormant kernel tunnel devices may exist; the smoke check requires them to be down.
- Root filesystem is read-only; `/work` (128 MiB) and `/tmp` (32 MiB) are bounded,
  non-executable tmpfs. Stopping the guest discards fixture state and credentials.
- UID/GID 10001, all capabilities dropped, no-new-privileges, Docker default
  seccomp, 512 MiB memory/no extra swap, one CPU, and 128 processes.
- The optional viewer binds **127.0.0.1 only** and tunnels to one fixed guest port.
  It forwards UI traffic; it is not experiment telemetry or a request/effect oracle.
  It permits 16 simultaneous forwarding sessions and closes idle sessions after
  60 seconds. Persistent interactive features beyond the tested UI assets/login
  and listing were not tested in the initial environment smoke check. The subsequent
  [guided UI evaluation](../BROWSER-INTERACTION.md) exercised cancel and delete.
- A normal host browser still executes frontend JavaScript and has its normal
  network access. The app cannot read host files through a mount, but an explicit
  user upload would send selected files into the guest. Use only synthetic data.

This environment is for controlled application experiments. Backend ground truth
stays separate from client-only contract evaluation. No full AX-to-contract
browser trial, prevention gate, or new MCP trial has been run here.

## Build and run

Requirements: local ARM64 Docker Desktop, `desktop-linux` context with a Unix
socket, Python 3.11+, and the pinned Linux ARM64 FileBrowser asset. The launcher
checks these prerequisites and rejects other contexts/profiles. Run commands below
from the **repository root**.

Obtain the public release asset locally (or reuse the existing downloaded copy):

```sh
mkdir -p .contracts-local/filesystem-lab
curl --fail --location --output .contracts-local/filesystem-lab/filebrowser \
  https://github.com/gtsteffaniak/filebrowser/releases/download/v1.5.8-stable/linux-arm64-filebrowser
python3 experiments/browser_contracts/filebrowser/environment/lab.py build \
  --binary .contracts-local/filesystem-lab/filebrowser
python3 experiments/browser_contracts/filebrowser/environment/lab.py start
```

The builder rejects any binary whose SHA-256 is not
`20aa7b8b4a746b897992af398c807ad55d8f904ec703bb4441383f4962d163f5`,
verified against the release API on October 23, 2026. Base image is pinned in the
Dockerfile by digest. Initial host-side image acquisition may access the registry;
the runtime guest has no network access. Build context contains only Dockerfile,
FileBrowser binary, initialization script, smoke script, and guest tunnel script.
No application source checkout or private material is uploaded to a service.

Open the viewer in a terminal:

```sh
python3 experiments/browser_contracts/filebrowser/environment/lab.py serve
```

Visit **http://127.0.0.1:18762/**. The fixture account is `research`; its random
password is generated inside the guest. Export it to a **new** ignored private file:

```sh
python3 experiments/browser_contracts/filebrowser/environment/lab.py login \
  --output .contracts-local/filesystem-lab/login.json
```

Open that local JSON file to log in. It has mode 0600; credentials are not printed
or committed. After reset, export to a new filename because the previous password
is stale. Do not reuse the experiment credentials elsewhere.

## Check, stop, reset

```sh
python3 experiments/browser_contracts/filebrowser/environment/lab.py check
python3 experiments/browser_contracts/filebrowser/environment/lab.py stop
python3 experiments/browser_contracts/filebrowser/environment/lab.py start
```

Stop the viewer with Ctrl+C before resetting, then restart it and export fresh
credentials. Each viewer is pinned to a specific container ID. `stop` removes only
the container bearing this lab's label and requested name; it does not prune
images/volumes or alter other containers. Start fails on an existing name rather
than overwriting it. A failed post-start containment check stops the newly created
guest and retains its metadata/logs for diagnosis.

The smoke check expects pristine `note.txt` and `keep.txt`, so it deliberately fails
if you have already changed those task inputs. It also creates/deletes a separate
scratch file. Reset before testing the pristine environment again. These are
infrastructure checks, not task-conformance results.

## Validation

From `experiments/`:

```sh
../.venv/bin/python -m unittest browser_contracts.filebrowser.environment.test_lab -v
```

See [validation.json](validation.json) for the sanitized runtime record and source
hashes. Eight regression tests cover valid settings and rejection of unsafe
networking, mounts, privileges, resource limits, unowned containers, altered
binaries, broad build contexts, and non-loopback viewer bindings. HTTP checks
confirmed frontend assets, authentication, and the two-file listing through the
relay. That initial environment validation used no browser automation. A subsequent
[guided browser interaction](../BROWSER-INTERACTION.md) now records normal UI
actions and screenshots separately from these infrastructure checks.

## Separate effect experiment profile

The [matched browser/MCP experiment](../BROWSER-EFFECT-COMPARISON.md) builds a
separate image containing the pinned tracer and historical deletion proxy. It
retains the same no-mount, no-network, nonroot, all-capabilities-dropped restrictions.
Its fixture bytes match the historical MCP study; it does not reset this demo.
