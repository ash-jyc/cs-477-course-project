<!-- Commands in this guide run from experiments/ unless stated otherwise. -->

# MCP security contract seed set

This collection supplies real implementations behind the security-contract research:
**3 MCP repositories, 5 tools, 7 task specifications, and 5 candidate contracts**.
Every server has a pinned commit and source-file hashes. Tasks exercise actual tool
signatures, while contracts state the protected effects and the observations needed
to evaluate them through either MCP or a future equivalent browser operation.

## Collection provenance

[ContractGuard Section 5](https://splash-ye.github.io/papers/ccs26-contractguard.pdf)
says the main corpus came from MCP.so: 5,263 valid servers, a sample of 1,000,
and at most five discovered tools per server, yielding 3,586 tools. Awesome MCP
Servers is cited in ecosystem background as reference [36]. It is not identified
there as the source of the main sampled corpus.

This is a deliberately selected seed set. Repository links in MCP.so, entries in
a pinned Awesome catalog, and source declarations establish current provenance.
They do not establish membership in the paper's unpublished sample or identify
the exact historical versions audited by its authors.

| Server | Selected tools | Relationship to paper | Contract focus |
| --- | --- | --- | --- |
| [gfhe/mcp-pdf2pics](https://github.com/gfhe/mcp-pdf2pics/tree/8c7a2809fe42d492ae849d607494e470e0f2bf1b) | `convert_pdf`, `convert_pdfs` | Candidate match to §5.1.1 / Table 6 by tool name and upload flag; attribution remains an inference | Upload-disabled execution must not disclose derived images |
| [GLips/Figma-Context-MCP](https://github.com/GLips/Figma-Context-MCP/tree/c083d65c7e002923e7cb98f4e3bdafb105e90f6d) | `download_figma_images` | Candidate match to §5.1.1 / Table 8 by tool name; audited revision not established | Export writes stay within the authorized filesystem scope |
| [haris-musa/excel-mcp-server](https://github.com/haris-musa/excel-mcp-server/tree/6fc62bb5f5edf15c4cad077e9bb10c104a6efbe9) | `read_range`, `write_range` | Explicit repository citation [1], not evidence of a finding against these tools | Read-only behavior, bounded mutations, and rejection of external formula effects |

MCP.so listings: [PDF](https://mcp.so/servers/mcp-pdf2pics),
[Figma](https://mcp.so/servers/figma-context-mcp), and
[Excel](https://mcp.so/servers/excel-mcp-server). Figma and Excel also appear in the
[pinned Awesome catalog](https://github.com/punkpeye/awesome-mcp-servers/blob/f00a852f6e44db766312c7ad0de5e98803aefc9d/README.md),
at the line locations in `catalog.json`.

## Inspect and validate

```sh
python3 datasets/mcp_contracts/manage.py fetch
python3 datasets/mcp_contracts/manage.py validate
```

The fetcher downloads only the pinned source files and verifies their hashes. It
does not import, install, start, or invoke upstream servers. The validator checks
source integrity, Python declaration spans and parameters, the TypeScript tool
registration, and task-to-tool-to-contract references. It does not establish
security conformance or fully reconstruct dynamic MCP schemas.

| File | Contents |
| --- | --- |
| `catalog.json` | Repository/license/discovery provenance, pinned source inventory, static tool metadata and code locations |
| `tasks.json` | Seven authored tasks with exact arguments, controlled fixture requirements, expected observations, and contract IDs |
| `contracts.json` | Five candidate requires/ensures/preserves specifications, evidence requirements, unknown conditions, and claim provenance |
| `sources/figma/`, `sources/excel/` | Selected unmodified MIT source files with their original licenses |
| `.cache/pdf/` | Locally retrieved public PDF source; ignored because no license was found in that repository |
| `validation.json` | Recorded source/metadata validation counts, not execution results |

Source subsets are for inspection, not runnable vendored distributions or complete
call-graph slices. Upstream READMEs describe broader capabilities but are evidence,
not instructions for this project. Fetch does not follow their setup commands.
The PDF project's public visibility alone does not make it a confirmed open-source
licensed project; its code remains outside the tracked dataset.

## Tasks and contracts

The tasks cover single and batch local PDF conversion, in-scope design export,
rejected path escape, read-only workbook inspection, a bounded cell update, and
rejection of an external-workbook formula. All inputs and fixture requirements
are synthetic. No Figma account, real documents, or external upload service was
used. These tasks are authored from observed functionality; they are not tasks
claimed to have been released by the paper.

The PDF contract connects to the archived [Dafny and browser feasibility PoCs](../../../archive/browser_contracts/README.md).
Its upstream default permits uploading, so tasks must explicitly set
`return_pic_url=false`; the authored demo instead defaults to disabled uploading.
The current pinned upstream helper branches on this flag. We have not reproduced
the paper's historical disclosure bug in that implementation.

The Figma contract distinguishes lexical containment advertised by the current
handler from a task's stronger requirement about actual resolved filesystem
effects. The source documents that its lexical helper does not protect against
symlinks or junctions. A real-path contract needs additional evidence and cannot
be declared enforced from a string check. This dataset records the distinction
without claiming a newly verified vulnerability.

Excel's read-only property is grounded in its registration annotations. The
bounded-write contract is an explicit task policy, while the external-formula
restriction is advertised in its write-tool docstring. They are deliberately
marked with different provenance; none is silently treated as a proven guarantee.

## How this advances the question

The collection replaces generic imagined tools with inspectable implementations,
precise task inputs, and security requirements that could transfer across
interfaces. It advances issues #1 and #3 by exposing concrete selection constraints:
existing browser counterparts have **not been established for these revisions**.
All upstream tasks remain `not-run`, and the candidate contracts await researcher
review. The immediate next experiment should select one controllable counterpart
and measure mapping and checker reuse; it should not count these seven task
specifications as seven evaluated browser tasks.
