# Pinned WebVerbs used by the three task plans

These are the five verbs the three task plans call: the two King County lookups in
[kc-tax-draft](../../experiments/kc-tax-draft/plan.json), arXiv `get_paper_details` in
[arxiv-camel-report](../../experiments/arxiv-camel-report/plan.json) and
[arxiv-mail-draft](../../experiments/arxiv-mail-draft/plan.json), and Gmail `create_draft`
(upstream file `create_gmail_draft.py`) in the two Gmail-draft plans. Each module defines its request,
result, and Playwright implementation.

The files are byte-for-byte copies from the private `WebVerbs/VerbsCreation` repository at
`02df8d86968058180d8a93f0f1d0198d039d076e`, the course repository's `verbs/` gitlink.
Upstream paths are `verbs/<site>/<verb>/<file>.py`. The [upstream license](LICENSE) is included.

| Verb | SHA-256 of the `.py` file |
| --- | --- |
| `property_record_by_address` | `148b9c8b8b6106e65c882af3af4775b7bba865f2ebdb38215131018eb15cb572` |
| `recent_property_tax_payments` | `75af987c8bba0a2b651f6ef0331a23834e9c307912384d337a11d3af8ca6ca57` |
| `get_paper_details` | `d6e8a70da348755b88f5ab83c35c41dc480f1ebd6db20bd707a2d91ae466c39a` |
| `create_gmail_draft` | `f376cc7b8b3648351c4f67da0fa1d346c31f234d768f42e9059247b498eceedb` |

To check the copies, run `shasum -a 256 artifacts/webverbs/*.py` from the repository root.
The live harness still loads the separate private submodule, not these files. This snapshot does not
include the registry or MCP server and cannot reproduce the full live evaluation.
