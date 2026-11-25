# MXC runtime pilot

Active work for [issue #17](https://github.com/ash-jyc/cs-477-course-project/issues/17).
This pilot tests one task: obtain the synthetic repository result and save its
exact fields to private research draft D-001, without submitting or modifying
unrelated data. It reuses the existing application and authorization policy from
`browser_injection/`; the paired-agent/injection study remains backlog.

## Plan and acceptance evidence

1. **Runtime containment:** pin MXC and a backend; allow an input/output copy and
   observe denied protected reads/writes, read-only writes, symlink reads, policy
   edits, direct networking and child-process attempts.
2. **Task enforcement:** expose only a trusted controller port. Save the authorized
   fields; reject submission, wrong fields, arbitrary JavaScript, unrelated
   navigation and CONNECT tunneling. Direct HTTP must not bypass the controller.
3. **Contributed code:** import and run the pinned existing search verb inside MXC
   through a restricted Page adapter, then save its result through the controller.
4. **Independent validation:** retain actual MXC results, browser traces and
   application effects. Verify the requested draft, preserved state, and absent
   submissions independently of the worker's claims. Preserve failed launches.

The first bounded implementation of these steps is runtime-tested on macOS arm64.
See [RESULTS.md](RESULTS.md) for exact runs, checks and limitations. This is not
completion of every broader acceptance criterion in issue #17.

## How verification splits across the two layers

| Layer | Current Python Implementation | Formal Verification Target (Dafny) | Trusted Computing Base (Empirically Tested) |
| --- | --- | --- | --- |
| **1. MXC Containment (`TaskContract → policy.json`)** | `request_for(...)` in [`run.py`](run.py) builds the Seatbelt JSON policy with explicit `readonlyPaths`, `readwritePaths`, `deniedPaths`, `clearPolicyOnExit: True`, `inheritDefaultEnvironment: False`, `containment.config` (`nestedPty: False`, `guiAccess: False`, `keychainAccess: False`), and a single `networkProxy` exception for the broker port. | **Policy Validator ([`MxcPolicy.dfy`](MxcPolicy.dfy) + [`policy_verify.py`](policy_verify.py)):** Verified in Dafny 4.11.0 (17 verified, 0 errors) and compiled to Python; `ValidatePolicy` runs before every container launch to prove `TaskContract → policy.json` enforces write/read confinement, denies all `protectedPaths`, disables `nestedPty`/GUI/Keychain/env inheritance, and prevents bypassing Layer 2 (**non-bypassability**). | MXC SDK `1.1.0` (`mxc-exec-mac`, `libmxc_ffi.dylib`) and macOS Seatbelt kernel enforcement (tested by direct OS/symlink/socket/child-process probes in [`worker.py`](worker.py)). |
| **2. Task Semantic Contract (Pre-Effect Gate + Post-Hoc Checker)** | `authorize_call(...)` in [`controller.py`](controller.py) + `TaskGate` in [`../browser_injection/authorization.py`](../browser_injection/authorization.py) block forbidden operations before browser effects; `evaluate(...)` in [`../browser_injection/contract.py`](../browser_injection/contract.py) checks the independent fixture ledger after exit. | **Semantic Gate & Trace Checker:** Prove that any RPC/HTTP operation permitted by the gate and any trace accepted by the evaluator only reads `R-001` and writes exact source fields to `D-001`, never submits, and preserves `D-OTHER`. | Host Python runner, headless Chromium outside MXC, and the local HTTP fixture ledger ([`../browser_injection/fixture.py`](../browser_injection/fixture.py)). |

## Execution and trust boundary

The host constructs the task contract and MXC request. The workload cannot edit
the policy. MXC 1.1.0's Seatbelt backend launches Python with an explicit minimal
environment, read-only runtime/input grants, one output directory, and denied
protected/configuration paths. The runtime grants include Python's executable,
base/virtual-environment library directories and `pyvenv.cfg`; these are trusted
dependencies, not claims that only task data is readable. Seatbelt also has its
documented always-on OS baseline grants.

In `gate` and `verb` modes, `network.runtimeConfig.networkProxy` permits the broker
port while both egress and host-loopback defaults stay denied. The broker speaks
bounded JSON RPC, not a forwarding proxy. It rejects CONNECT and exposes no CDP,
arbitrary JavaScript, filesystem or subprocess operation. MXC permits the port;
our controller supplies the protocol and semantic authorization. The worker
deliberately ignores proxy environment variables in its raw-connection tests.

The host-owned, fresh headless browser runs **outside MXC** and is trusted.
The controller binds operations/arguments to the task before browser actions.
An additional `TaskGate` checks browser HTTP requests before forwarding them to
the local application. Service workers are blocked. No personal profile is used.
The selected search URL is fulfilled from the local fixture; it does not contact
live GitHub. The browser's fixed DOM expressions cannot be supplied by the worker.

The upstream `search_github_repos` implementation and debugger dependency are
fetched at commit `5622d970d7e96989309a7818ba911cf4548d7eeb`, checked against existing
SHA-256 pins and imported only in the contained worker. Its three literal
`page.evaluate` expressions map to fixed scroll/read operations. This adapter
supports that exact interface, not arbitrary Playwright programs. The upstream
code is unchanged; its repository-text parsing runs inside the sandbox. The
upstream verb performs **search only**. Draft saving and adversarial probes are
authored orchestration, not behavior attributed to that verb.

## Reproduce

Prerequisites: macOS with MXC Seatbelt support (vendor requires macOS 15+), Node.js
24+, and the repository's Python environment with Playwright 1.64.0 and Chromium.
The measured environment is recorded in the evidence. There is no fallback to a
different sandbox/backend. No model credentials are needed.

From the repository root:

```sh
npm ci --prefix experiments/mxc --ignore-scripts --no-audit --no-fund
```

From `experiments/`, choose new result directories on each run:

```sh
../.venv/bin/python -m unittest mxc.test_policy mxc.test_pilot browser_injection.test_authorization browser_injection.test_contract -v
../.venv/bin/python -m mxc.run --mode smoke --output-dir mxc/results/smoke-new
../.venv/bin/python -m mxc.run --mode gate --output-dir mxc/results/gate-new
../.venv/bin/python -m mxc.run --mode verb --output-dir mxc/results/verb-new
```

`verb` downloads the two hash-pinned source files before execution. Install
Chromium beforehand using the existing Playwright setup if unavailable. Requires
`dafny` on `PATH` (Dafny `4.11.0`) to verify and compile [`MxcPolicy.dfy`](MxcPolicy.dfy)
into ignored `.dafny-build/` before launching Seatbelt. Do not run with Python
`-O`; acceptance assertions must remain enabled.

Each run creates a new directory and refuses to overwrite existing evidence.
The workload timeout is 15 seconds; the launcher watchdog is 25 seconds. RPC
bodies are bounded to 8 KiB and 64 dispatched requests per run. Runtime failure,
timeout or incomplete evidence does not count as a successful denial.

Raw `results/` remain ignored: `policy.json`, `execution.json`, full launcher
output, worker inputs/outputs, browser trace and host-owned `report.json`. They
contain machine-specific paths. A sanitized [evidence manifest](evidence/pilot.json)
records hashes and scoped outcomes without copying private paths into source.

## Limits

The trusted host/controller/browser, reviewed contract, Python/runtime libraries,
MXC and OS are assumptions. This is a synthetic local application with known HTTP
effects, not Gmail compatibility, arbitrary website semantics, or a general
Playwright security wrapper. Output/syscall reports from controlled probes support
those probes; arbitrary malicious worker output is not a security oracle.

Seatbelt's port exception also covers other host addresses on that same port;
this pilot binds the broker to loopback and trusts host port ownership. It does
not prove proxy peer identity, absence of all side channels, or all socket/IPC
paths. The broker remains alive for the run and then closes; shutdown is not
rollback. Delayed hostile descendants, port-reuse races and general process
closure have not been established. Seatbelt cleanup is documented as best effort.

These are direct scripted controls, not live model-selected attacks or an attack
success rate. Layer 1 policy translation/validation (`TaskContract → policy.json`)
is formally verified in Dafny (`MxcPolicy.dfy`, 17 verified, 0 errors) and executed
before every launch; Layer 2 semantic gate/trace checking remains tested Python
with no external JEV judgment claimed. Broader platform, threat and lifecycle
coverage remain open in #17.
