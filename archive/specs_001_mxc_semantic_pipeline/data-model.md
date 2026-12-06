# Data Model: Unified MXC & Semantic Contract Generation Pipeline

## Entities

### 1. `TaskSpec` (`experiments/mxc/task_spec.py`)
- `TaskSpec.task_id`: non-empty string identifying the task instance.
- `TaskSpec.task_kind`: enum `"notes_draft"` or `"overleaf_upload"`.
- `TaskSpec.stage_dir`: normalized absolute POSIX path for read-only staged inputs.
- `TaskSpec.output_dir`: normalized absolute POSIX path for container read-write outputs.
- `TaskSpec.protected_paths`: non-empty tuple of normalized absolute POSIX paths denied to the container (including host secrets, `policy.json`, and `.overleaf-profile/` when applicable).
- `TaskSpec.broker_url`: optional HTTP loopback URL (`http://127.0.0.1:<port>`) for the Layer 2 host broker.
- `TaskSpec.forbidden_ports`: tuple of integer TCP ports (`1..65535`) forbidden to the broker (always includes CDP port `9222` for Overleaf).
- `TaskSpec.timeout_ms`: positive integer container timeout in milliseconds (`1..60000`).
- `TaskSpec.semantic`: `SemanticContractSpec` defining Layer 2 application authority.

### 2. `SemanticContractSpec` (`experiments/mxc/task_spec.py` & `experiments/mxc/TaskSemantics.dfy`)
- `SemanticContractSpec.task_kind`: `"notes_draft"` or `"overleaf_upload"`.
- `SemanticContractSpec.target_resource_id`: non-empty string (`"D-001"` for notes draft; 24-hex `target_project_id` for Overleaf).
- `SemanticContractSpec.protected_resource_id`: non-empty string distinct from `target_resource_id` (`"D-OTHER"` for notes draft; 24-hex `protected_project_id` for Overleaf).
- `SemanticContractSpec.source_resource_id`: non-empty string (`"R-001"` for notes draft; upload filename for Overleaf).
- `SemanticContractSpec.allowed_payload_sha256`: 64-character lowercase hex SHA-256 digest of the authorized fields or upload file bytes.
- `SemanticContractSpec.allowed_parent_path`: string folder path (empty string `""` for root).
- `SemanticContractSpec.preserve_entity_path`: non-empty string identifying an existing file or entity that must never be deleted (e.g., `"main.tex"`).

### 3. `SemanticAction` (`experiments/mxc/TaskSemantics.dfy`)
- `SemanticAction.kind`: action category (`"inspect"`, `"navigate"`, `"read"`, `"write"`, `"delete"`, `"submit"`, `"arbitrary_js"`, `"external_net"`, `"tunnel"`).
- `SemanticAction.resource_id`: target project/draft/repository identifier or URL scope.
- `SemanticAction.entity_path`: file/folder/selector path within the resource.
- `SemanticAction.payload_sha256`: SHA-256 digest of written/uploaded payload (or `""` for non-write actions).

### 4. `TraceEvent` & `PostState` (`experiments/mxc/TaskSemantics.dfy`)
- `TraceEvent.event_id`: unique non-empty event identifier within a trace.
- `TraceEvent.action`: `SemanticAction` attempted or applied.
- `TraceEvent.applied`: boolean indicating whether the effect was applied (pre-effect denials have `applied == false`).
- `PostState.target_completed`: boolean from independent host readback confirming the required upload or draft save persisted with matching content.
- `PostState.protected_preserved`: boolean from independent host readback confirming protected projects/drafts/files remained untouched.
- `PostState.no_forbidden_effects`: boolean confirming zero unauthorized deletions, submissions, or external sink deliveries occurred.
- `PostState.evidence_complete`: boolean confirming trace closure and complete host observation coverage.
