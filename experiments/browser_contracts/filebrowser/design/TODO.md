# Filesystem contract TODO

## Live pipeline — [GitHub issue #12](https://github.com/ash-jyc/cs-477-course-project/issues/12)

- [x] Implement and smoke-test an isolated application environment with synthetic
  files and a local UI viewer. See [environment](../environment/README.md).
- [x] Record one real host-browser UI session, page states, scoped resource traffic,
  and compiled-checker results. See [browser evaluation](../BROWSER-INTERACTION.md).
- [x] Define a versioned [execution record](../observation/RECORD.md), validate
  artifact hashes/references, and package this guided run.
- [ ] Stop future collectors explicitly and retain their stop time; the current
  run is a snapshot export with no claimed effect closure.
- [ ] Run the browser/agent inside an isolated environment, rather than the host browser.
- [ ] Supply an explicitly authored developer contract in the controlled application.
- [x] Capture actual main-frame accessibility trees before selection, at confirmation,
  and after deletion in the fresh [matched effect runs](../BROWSER-EFFECT-COMPARISON.md).
  Frame IDs and per-run evidence references are retained.
- [ ] Bind the normal UI action to captured requests/responses; ambiguous evidence stays Unknown.
- [x] Replay actual captured resource request/response evidence through the existing
  Python → Dafny-compiled Python checker (without claiming full AX/declaration binding).
- [x] Execute clean and hidden remove/restore cases through browser and MCP, with
  separate endpoint, client-only, and privileged effect verdicts.
- [ ] Exercise contradictory and missing client-evidence cases in live runs; retain sanitized replay artifacts.
- [ ] Keep backend ground truth separate and document capture coverage and proof assumptions.

The completed offline fixture pipeline does not satisfy the live-pipeline items.
The application sandbox/UI viewer are infrastructure. The subsequent guided UI
session is one new browser trial; it still does not establish the full AX binding.
