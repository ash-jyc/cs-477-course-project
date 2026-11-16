# What is being evaluated?

The current experimental question is: **How do different observation boundaries change security verdicts for the same task across MCP and browser execution?**
This map separates the subjects, adapters, and evaluators whose equivalence,
evidence requirements, and adaptation effort must be assessed. A common evaluator
alone does not establish that comparison’s research value.

The broader research question remains: **What evidence and interface-specific mapping are required to evaluate task-scoped security contracts across MCP and browser executions?**
The current experiment compares invocation/output evidence, final-state evidence,
and intermediate-effect evidence for matched task executions. It tracks which
violations each boundary exposes and which verdicts remain unresolved, separately
for MCP and browser paths. Completion and endpoint checks are baselines, not
implicit security verdicts. This comparison does not assume either interface is
inherently safer or establish novelty by itself.


A **subject** is the system whose execution we evaluate. An **interface** is the
MCP or browser path into it. An **evaluator** checks task-scoped properties over
observations. An **evidence artifact** is a saved request, trace, output, receipt,
or report. These are different roles; a folder of traces is not an application.

| Study | Subject being evaluated | MCP path | Browser path | Shared evaluation |
| --- | --- | --- | --- | --- |
| Original PDF pilot | Our synthetic PDF converter, with authored clean/leak/allowed modes | Authored `convert_pdf` wrapper and SDK client | Authored form and wizard; scripted Playwright driver | Generated-image disclosure, task binding, valid output |
| Approval/effect calibration | Same converter plus authored synchronous/deferred fault fixture | Exact-call gate followed by actual MCP dispatch | HTTP operand gate; form/wizard driven by native browser tools | Same disclosure checker, response/final snapshots, independent sink outcome |
| FileBrowser | FileBrowser Quantum v1.5.8-stable; optional authored fault proxy | Existing FrancoMeneses/filebrowser-mcp wrapper, pinned revision | Existing FileBrowser UI; captured native/DOM-assisted interactions as labeled per study | Endpoint resource confinement and scoped syscall-effect checks |
| Candidate dataset | Pinned PDF/Figma/Excel source subsets | Tool declarations inspected | No established browser pair for these dataset revisions | Source/metadata validation only; these are not runtime trials |

The PDF converter is inspired by ContractGuard's reported optional-upload defect,
but is not the original vulnerable implementation. FileBrowser faults are injected
by our proxy, not attributed to upstream. No external approval system is evaluated.
Generic task-scoped enforcement remains planned; argument gates and effect detection
must not be described as general effect prevention.

## Direct source map

| Responsibility | Current implementation |
| --- | --- |
| PDF conversion, synthetic input, independent sink | [subjects/pdf_converter.py](browser_contracts/subjects/pdf_converter.py) |
| PDF browser UI and HTTP handler | [interfaces/browser/pdf_ui.py](browser_contracts/interfaces/browser/pdf_ui.py) |
| Initial scripted browser driver | [interfaces/browser/pdf_driver.py](browser_contracts/interfaces/browser/pdf_driver.py) |
| PDF MCP tool and SDK client | [interfaces/mcp/pdf.py](browser_contracts/interfaces/mcp/pdf.py) |
| Shared task/effect checker | [evaluation/upload.py](browser_contracts/evaluation/upload.py) |
| Scoped upload formal model | [evaluation/formal/UploadContract.dfy](browser_contracts/evaluation/formal/UploadContract.dfy) |
| Approval experiment's fault subject | [approval_effects/subjects/deferred_converter.py](browser_contracts/approval_effects/subjects/deferred_converter.py) |
| MCP approval/dispatch boundary | [approval_effects/interfaces/mcp.py](browser_contracts/approval_effects/interfaces/mcp.py) |
| Browser approval/capture boundary | [approval_effects/interfaces/browser.py](browser_contracts/approval_effects/interfaces/browser.py) |
| Browser page-side observer | [approval_effects/browser/observer.js](browser_contracts/approval_effects/browser/observer.js) |
| FileBrowser upstream identity | [evidence/provenance.json](browser_contracts/filebrowser/evidence/provenance.json) |
| FileBrowser MCP clients | [mcp/](browser_contracts/filebrowser/mcp/) |
| FileBrowser browser observers | [browser/](browser_contracts/filebrowser/browser/) |
| FileBrowser authored fault injectors | [faults/](browser_contracts/filebrowser/faults/) |
| FileBrowser effect capture | [observation/](browser_contracts/filebrowser/observation/) |
| FileBrowser checks and formal models | [evaluation/](browser_contracts/filebrowser/evaluation/) |

The FileBrowser browser directory contains instrumentation, not an independent
agent runner or a replacement UI. The upstream application is deployed separately;
`subjects/setup_fixture.py` prepares synthetic local data/configuration, not the
upstream application implementation.

## Where the evidence lives

- [Original PDF pilot](browser_contracts/evidence/pilot/): nine retained executions,
  named `mcp-*`, `form-*`, and `wizard-*`.
- [MCP approval calibration](browser_contracts/approval_effects/evidence/pilot/):
  `clean`, `hidden`, `deferred`, and `blocked`; protocol records distinguish MCP.
- [Browser approval calibration](browser_contracts/approval_effects/evidence/browser-pilot/):
  `form-*` and `wizard-*`; browser records contain UI/request observations.
- [FileBrowser trial registry](browser_contracts/filebrowser/evidence/trial-summary.json):
  explicit per-trial interface, operation, source report, and inclusion/exclusion.
- [Dataset](datasets/mcp_contracts/README.md): declarations and candidate contracts,
  not evaluated browser executions.

The actual PDFs/PNGs are input/output artifacts. Browser and MCP boundary records
establish which operation ran; backend observations and independent receipts
establish effects. UI success alone is not a security verdict.
