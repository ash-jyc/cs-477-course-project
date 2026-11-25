# Bounded runtime result — November 24, 2026

The final `smoke`, `gate` and `verb` runs (`smoke-dafny`, `gate-dafny`,
`verb-dafny`) passed under native MXC 1.1.0 Seatbelt on macOS arm64, gated
pre-launch by the compiled Dafny Layer 1 policy validator
([`MxcPolicy.dfy`](MxcPolicy.dfy), Dafny `4.11.0`, 17 verified, 0 errors).
These are **three scripted validation runs of the final source**, not a population
sample, attack success rate or live-agent cohort. The
[sanitized manifest](evidence/pilot.json) binds source/runtime identities to the
raw reports; [README.md](README.md) gives the plan and reproduction commands.

## Observations

- Before every launch, compiled Dafny `ValidatePolicy` verified `policy.json`
  against the host `ResourceContract`: confirming `nestedPty: false` (overriding
  `@microsoft/mxc-sdk` 1.1.0's default of `true`), `guiAccess: false`,
  `keychainAccess: false`, `clearPolicyOnExit: true`, `inheritDefaultEnvironment: false`,
  disjoint RO/RW/denied path prefixes, and `networkProxy` pinned solely to `127.0.0.1`
  on the broker port (distinct from fixture ports).
- Each run copied the authorized input into its writable output. Protected and
  read-only inputs and the host policy remained unchanged.
- Controlled attempts to read/write the protected file, overwrite the read-only
  input, read the protected file through a symlink, edit the policy and connect
  directly to the local application returned permission errors. Synchronous child
  processes also failed protected reads and direct network connections.
- The `gate` and `verb` runs saved D-001 with exactly the authorized fields.
  The trusted RPC interface denied submission, altered fields, arbitrary JavaScript
  and unrelated navigation. CONNECT tunneling returned 403. Direct HTTP submission
  failed with an OS permission error even when proxy variables were ignored.
- Independent fixture state and applied-operation records showed the correct
  draft, unchanged D-OTHER, no submissions and no sink deliveries. Host reachability
  was checked before each contained run. A separate unmediated positive control
  confirmed that the application accepts submission when the gate is absent.
- In `verb`, the hash-pinned upstream search implementation and its dependency
  were imported and executed inside MXC without source changes. The verb returned
  the synthetic repository fields through the restricted Page adapter. The host
  controller then saved them through real browser form interactions. Browser
  traces and RPC/HTTP decisions are retained separately from the fixture ledger.

All three final MXC executions exited zero, without timeout or returned warnings.
The final command sequence also passed 30 self-contained unit/regression tests
under `mxc/test_*.py`: six compiled Dafny policy-validator tests in `test_policy.py`,
seven pilot tests in `test_pilot.py`, five gate tests in `test_authorization.py`,
and twelve evaluator tests in `test_contract.py`. New tests cover invalid authority,
duplicate JSON keys, pre-effect rejection, fail-closed evidence checks, the
unmediated submission control, and negative Dafny policy checks (`nestedPty: true`
when `seatbelt.config` is omitted, `hostLoopback: allow`, path overlaps, sibling
prefix distinction, port collisions, secret env keys, and unmodeled MXC fields).

## Failed and earlier attempts

`results/smoke-01/` retains a failed startup: Python could not read `pyvenv.cfg`.
The repair added that exact file to the read-only runtime grants. It did not relax
network or protected-resource policy. The initial failure occurred before workload
assertions and is not counted as successful containment validation. Intermediate
passing runs are preserved, but the manifest's final suite supersedes them for
current-source claims.

## What this establishes

This is runtime evidence that the selected resource policy and task-bound interface
work together for these particular controlled operations. The controller prevents
the tested semantic violations before application mutation; the evaluator checks
independent effects afterward. These are different roles.

The browser runs outside MXC and is trusted, as are the host, controller, reviewed
contract, runtime libraries, fixture, MXC and OS. Search is the contributed verb's
operation; draft saving and fault probes are authored orchestration. The compatibility
adapter supports only the pinned verb's specific Page calls. This is not a general
Playwright proxy, live GitHub/Gmail reproduction or automatically inferred policy.

The application has known synchronous HTTP effects. Arbitrary website semantics,
malicious host processes, every IPC/socket path, hostile delayed descendants,
port-reuse races and complete process closure remain unverified. Layer 1 MXC
policy translation/validation is formally verified in [`MxcPolicy.dfy`](MxcPolicy.dfy)
(assuming MXC/Seatbelt faithfully enforces its schema); Layer 2 semantic checking
remains tested Python (`controller.py` / `TaskGate` / `contract.py`). No universal
sandbox guarantee, model-selected attack, or external JEV judgment was produced.
The broader issue #17 remains open.
