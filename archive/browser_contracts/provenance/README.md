# Source provenance through modularization

`pre_modularization/` contains exact source bytes captured before the module split,
with `.snapshot` extensions to distinguish them from executable current modules.
The snapshot contains our fixture/harness sources, not downloaded private material.

- `source-map.json`: original source hashes and old-to-new implementation paths.
- `retained-records.json`: hashes of the retained manifests/reports allowed to use
  those historical source identities.
- `identity.py`: containment checks, explicit historical-source resolution, and
  current implementation identity for replay receipts.

Historical source validation and current-code report replay are separate checks.
Original evidence is not relabeled as a run on refactored code. Source identity
hashes are reproducibility checks, not signatures or tamper-proof audit records.
