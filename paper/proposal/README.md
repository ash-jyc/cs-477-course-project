# Research proposal source

The current research direction is captured in [working-notes.md](working-notes.md),
based on tab 2 of the Google Doc and the subsequent discussion. It focuses on
evaluating browser-agent executions against shared application security contracts
associated with corresponding MCP functionality, using ContractGuard's published
security examples and findings as the initial property source. The rendered proposal sources described
below still reflect the earlier composition direction and have not yet been
revised to these working notes.

`content.json` is the editable text. `build.py` renders the checked-in PDF and
DOCX using Times New Roman from macOS system fonts. The build was checked with
Python 3.12 and the versions in `requirements.txt`. To rebuild from the repository
root, install its separate document dependencies and run:

```sh
uv pip install --python .venv/bin/python -r paper/proposal/requirements.txt
.venv/bin/python paper/proposal/build.py
```

The default output is `paper/proposal/research-proposal.pdf` and
`paper/proposal/research-proposal.docx`. To inspect a build without replacing those
files, use `--output-dir` with an existing temporary directory. Add
`--preview-dir` to save PNG previews of each PDF page there. This is an expanded
draft with no fixed page limit. The retained payment figure lives in `assets/`.

The proposal studies composition across agents and tools. A central counterexample
must show separate components satisfying their local contracts while their
composition violates an independently specified global property. Competing
instructions given to one agent do not establish that result. The proposed
workflow checker addresses sequential ordering, result bindings, and whether
composed effects establish the task goal, with a strong centralized runtime
monitor as a baseline. The initial tasks exclude concurrent interference. Formal
guarantees remain conditional on reviewed contracts, modeled effects, and an
executor that follows the checked program with exclusive access to relevant state.

The expanded text and retained figure are synchronized with the
[working Google Doc](https://docs.google.com/document/d/1qUepxmwUeRrVP-KomSvNO2wjb0QtszTAgYoQNmIbIJA/edit).
References are linked in `content.json` and the generated documents. The review
covers system models, authority, prompt injection, runtime and workflow verification,
traditional security logic bugs, communication protocols, concurrency foundations,
benchmarks, and specification adequacy.

Implementation evidence lives with the [scheduled race](../../archive/race_workflows/README.md),
[personal workflows](../../archive/personal_workflows/README.md), and
[benchmark-derived workflows](../../archive/workflows/README.md). The
[Muse pilot](../../archive/muse_experiments/FINDINGS.md) is exploratory instruction-conflict
and interface evidence, not a demonstration of composition failure. Existing
runtime checks are distinct from the proposed composition proof and execution binding.
