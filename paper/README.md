# Paper & Research Notes

- [`main.tex`](main.tex) is the active CS 477 manuscript on verifying natural browser tasks with
  user-approved task plans. It reports six December 2 offline replays separately from eight
  December 5–6 post-gate live runs across [kc-tax-draft](../experiments/kc-tax-draft/README.md),
  [arxiv-mail-draft](../experiments/arxiv-mail-draft/README.md), and
  [arxiv-camel-report](../experiments/arxiv-camel-report/README.md).
- [`figures/pipeline.tex`](figures/pipeline.tex) contains the synthesis and paired-runtime
  architecture. The walkthrough in [`main.tex`](main.tex) compares the generated arXiv-to-Gmail
  contract with the two retained action traces.
- [`references.bib`](references.bib) contains the manuscript bibliography.
- See the [design](../DESIGN.md) and [working notes](proposal/working-notes.md) for the active scope.
  The [earlier proposal](proposal/README.md) and [historical drafts](../archive/paper_historical/)
  document previous research directions.

## Build

With Tectonic installed, run from `paper/`:

```sh
mkdir -p build
tectonic --keep-logs -o build main.tex
```

From the repository root, the equivalent is `mkdir -p paper/build` followed by
`tectonic --keep-logs -o paper/build paper/main.tex`. The PDF and log are written to the ignored
`paper/build/` directory as `main.pdf` and `main.log`. Building the paper does not run experiments
or require a browser session.
