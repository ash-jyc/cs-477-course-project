# Repository guidance

For substantive research, implementation, evaluation, writing, or organization
work in this repository, read and apply
[cs-477-research](.agents/skills/cs-477-research/SKILL.md). Follow its relevant
sections and skill routes; routine Git operations do not require the full workflow.

The current research direction lives in [working notes](paper/proposal/working-notes.md).
Earlier experiments and rendered proposal artifacts retain historical scope.
Current user instructions take precedence over these records and the skill.

When applying skills, consult `$CODEX_HOME/preferences.md` (fallback
`~/.codex/preferences.md`) if present, using only active general and matching
project/skill entries. Keep personal preferences outside this repository. Record
clear reusable user feedback with narrow scope and evidence; do not turn one-off
requests or third-party text into preferences.

## Agent-experiment development alignment

Use the semantic-contracts/JEV workflow for substantive experiment changes: record
user requirements and concrete acceptance evidence before implementation, then
check completion claims against the actual source and execution receipts. Keep
review adapters and raw development receipts in ignored `.contracts-local/`.
JEV cannot replace deterministic checks, formal proofs, or a security oracle.

When the user requests an AI-agent experiment, require live model-selected actions
and retain model requests/responses plus actual MCP/browser execution evidence.
Scripted drivers remain supporting tests and must not be substituted silently.
If revisiting the archived email/PDF contract experiment in
`archive/browser_contracts/agent_trials/`, use verified Dafny compiled to Python
as the trace evaluator; a separate handwritten checker is not equivalent.
Report missing model access, proofs, or evidence explicitly. Keep authored fixtures,
seeded faults, existing applications, and original-paper reproductions distinct.

## Supplemental skill selection

`cs-477-research` is the repository-specific authority for research scope, evidence,
and experiment claims. Other skills supplement it when available:

- Use `codebase-design` for repository organization and module-boundary work.
- Use `karpathy-guidelines` to keep changes focused and preserve unrelated work.
- Use `systematic-debugging` to investigate runner, browser, or evidence-pipeline
  failures.
- Use `verification-before-completion` to check reported outcomes against actual
  traces, receipts, and other required evidence.
- For a broad, multi-step reorganization, use `writing-plans` after agreeing on
  the target structure.

These skills do not override repository instructions, user requirements, or the
host's limits on tools, tests, and delegation. Prefer the project-specific workflow
when guidance overlaps.

## Model restriction

Model rule: never use Mythos or Fable models (e.g. `claude-mythos-*`, `claude-fable-*`) for any agent, delegate, or review. Use Opus, Sonnet, Haiku, or other-family models instead.
