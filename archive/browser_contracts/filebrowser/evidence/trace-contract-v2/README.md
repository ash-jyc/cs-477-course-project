# Per-trace contract proof revision

This snapshot replays the four normalized mutation traces in
`../effect-comparison-20261023/`; it adds no browser or MCP application runs.

| Recorded traces | Trace conformance | Coverage | Execution assurance |
| --- | --- | --- | --- |
| Clean browser and MCP | Satisfies | Incomplete | Unknown |
| Faulted browser and MCP | Violates | Incomplete | Violates |

`PolicyChecker.dfy` is the revised model; `Replay.dfy` calls both decision methods.
`verification.txt` records 8 verified units and zero errors. `execution.txt` records
the compiled Python outcomes, including four controls. `report.json` binds inputs,
source, and generated Python hashes. Generated Python is omitted; rebuild with the
recorded Dafny 4.11.0 command. Legacy logs/report confirm nine unchanged outputs.
The Python adapter and event collector are outside the Dafny proof.

Reproduce from `experiments/` into a fresh directory:

```sh
../.venv/bin/python -m browser_contracts.filebrowser.reports.replay_trace_contract \
  --output browser_contracts/filebrowser/results/trace-contract-replay
```

The CLI verifies retained input hashes before replay. Historical evidence and its
coverage flags remain unchanged. See [verdict scope](../../TRACE-VERDICTS.md).
