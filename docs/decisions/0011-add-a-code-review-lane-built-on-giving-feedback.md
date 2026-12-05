# Add a general code-review lane built on giving-feedback

**Status:** accepted
**Date:** 2026-12-05
**Deciders:** Liam Lee

## Context

The harness has two dispatchable lanes that read code critically: the
security reviewer ([ADR 0008](0008-adopt-a-layered-security-harness.md))
and the root-cause analyst ([ADR 0009](0009-adopt-a-debugging-rca-harness.md)).
Neither reviews a change for what most reviews are about: does it do what
it was meant to, are the tests real, does it read well in this codebase.
The `parallel-agents` skill already requires that review come from a fresh
agent that did not write the code, so a same-context skill cannot fill the
gap on its own.

Projects using the harness wrote their own `code-reviewer` agents. The one
reviewed for this decision hard-codes a checklist that contradicts the
harness in two places:

1. **"Functions ≤ 20 lines."** `rules/common/coding-style.md` judges a unit
   by its interface, not its line count; splitting a coherent function into
   fragments adds indirection.
2. **Three labels: blocking, suggestion, nit.** `skills/giving-feedback`
   keeps two classes, must fix and advice, on purpose: its baseline failure
   was a flat list in which the author could not tell what blocked
   (its `MAINTENANCE.md` §4).

The discipline such an agent needs already exists in three skills:
`giving-feedback` (which findings to raise and how to word them),
`coding-style` (what good code is here, the repository's conventions
first), and `git-workflow` (a review pinned to `base..head`, pull-request
review mechanics).

## Decision

- **`agents/review/code-reviewer.md`**: a read-only, fresh-context lane
  that preloads `giving-feedback`, `coding-style`, and `git-workflow` and
  holds only its lane, tool guardrails, and output contract — the thin
  shape of [ADR 0006](0006-predefine-research-agents-by-modality.md).
  `model: inherit`, as for the other review lanes: judgement quality
  scales with the model.
- **It is a lens, not a modality.** ADR 0006 splits research lanes by
  modality and asks any other agent to record its reasoning in a new ADR;
  this is that record. Like the security reviewer, it is defined by what
  it judges, so it gets its own folder, `agents/review/`.
- **Two verdicts, two classes.** The report answers whether the change met
  its goal and whether the code is good, and sorts findings into must fix
  and advice only. `coding-style`'s defect and nit map onto those classes;
  no third tier.
- **Pinned scope.** The report names the base and head SHAs it reviewed,
  so a later push cannot silently change what was approved.
- **No checklist in the agent.** What to look for stays in the skills; the
  agent copies none of it, so it cannot drift from them.

## Alternatives considered

- **Adopt an existing project's `code-reviewer` as it is** — rejected: the
  line limit and the third tier contradict `coding-style` and
  `giving-feedback`, and a canonical agent that disagrees with the
  canonical skills teaches both rules at once.
- **A `code-review` skill holding the review protocol** — rejected: it
  would restate the three skills, and the one thing a skill in the same
  context cannot give is a reader who did not write the code.
- **No predefined agent; brief a general-purpose subagent per review** —
  rejected for the reason ADR 0006 gives for research: the brief would
  restate the same discipline every time.

## Consequences

**Better:**

- One dispatchable reviewer whose labels match `giving-feedback` and whose
  style judgement matches `coding-style`.
- Reviews name the exact commits they cover.

**Worse:**

- Preloading three skills costs context on every dispatch.
- The `skills:` link is Claude-specific, as in ADR 0006; other platforms'
  adapters must resolve it.
- The agent has no eval yet; its output contract is checked by reading
  only.

**Must now be true:**

- A change to `giving-feedback`'s classes or reply shape updates the
  agent's output contract in the same change.
- The lane stays read-only — no edits, commits, pushes, or review
  comments posted — so the dispatcher decides what reaches the author.

## Revisit if

Evals show the single lane misses defects that separate lenses (spec
compliance, performance) would catch; `giving-feedback` changes its
classes; or `vibe sync` lands agent adapters.
