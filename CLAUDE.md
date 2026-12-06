# Repository guidance for Claude

For substantive research, implementation, evaluation, writing, or organization
work, read and apply
[`cs-477-research`](.agents/skills/cs-477-research/SKILL.md). The current research
direction lives in [working notes](paper/proposal/working-notes.md); historical
experiments and proposal artifacts retain their original scope. Current user
instructions take precedence.

## Supplemental skill selection

`cs-477-research` is the repository-specific authority for research scope, evidence,
and experiment claims. When the skills are available in the current environment,
use these to support the work:

- `codebase-design` for repository organization and module-boundary work.
- `karpathy-guidelines` to keep changes focused and preserve unrelated work.
- `systematic-debugging` to investigate runner, browser, or evidence-pipeline
  failures.
- `verification-before-completion` to check reported outcomes against actual
  traces, receipts, and other required evidence.
- `writing-plans` for a broad, multi-step reorganization after agreeing on the
  target structure.

These skills supplement, and do not override, this repository's instructions or
the user's requirements. Follow the current host's limits on tools, tests, and
delegation.

## AI-agent experiment evidence

Require live model-selected actions and retain model requests/responses plus actual
MCP/browser execution evidence. Scripted drivers support validation but must not be
presented as live-agent trials. Keep authored fixtures, seeded faults, existing
applications, and original-paper reproductions distinct. Report missing model
access, proofs, or execution evidence explicitly.

## Model restriction

Model rule: never use Mythos or Fable models (e.g. `claude-mythos-*`, `claude-fable-*`) for any agent, delegate, or review. Use Opus, Sonnet, Haiku, or other-family models instead.
