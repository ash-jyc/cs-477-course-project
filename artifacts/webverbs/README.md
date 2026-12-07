# Pinned WebVerbs: King County lookups

These are the two read-only source lookups in the [county task plan](../../experiments/kc-tax-draft/plan.json).
The address lookup returns a parcel number; the payment lookup takes that number and returns recent payments.
Each module defines its request, result, and Playwright implementation. Neither creates the Gmail draft.

The files are byte-for-byte copies from the private `WebVerbs/VerbsCreation` repository at
`02df8d86968058180d8a93f0f1d0198d039d076e`, the course repository's `verbs/` gitlink.
Upstream paths are `verbs/kingcounty_gov/<verb>/<verb>.py`. The [upstream license](LICENSE) is included.

| Verb | SHA-256 of the `.py` file |
| --- | --- |
| `property_record_by_address` | `148b9c8b8b6106e65c882af3af4775b7bba865f2ebdb38215131018eb15cb572` |
| `recent_property_tax_payments` | `75af987c8bba0a2b651f6ef0331a23834e9c307912384d337a11d3af8ca6ca57` |

To check the copies, run `shasum -a 256 artifacts/webverbs/*.py` from the repository root.
The live harness still loads the separate private submodule, not these files. This snapshot does not
include the registry, MCP server, or arXiv and Gmail verbs and cannot reproduce the full live evaluation.
