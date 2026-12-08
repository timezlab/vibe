# Gate skill and rule behavior changes on eval comparisons

**Status:** accepted
**Date:** 2026-12-08
**Deciders:** Liam Lee

## Context

Until now a change to a skill or a rule pack was judged by reading it. The
[harness review of 2026-12-07](../reference/harness-review-2026-12-07.md)
proposed content and routing changes for Opus 5.5 and Sonnet 5.5 (its
Phases 2–3), and said itself that every "the model already does this"
verdict in it was a hypothesis: nothing had compared the models with and
without a skill.

Claude Code 2.1.337 ships `claude plugin eval`, which reads vibe's existing
case format (`case.yaml`, `prompt.md`, `graders/*.md`) and runs a
with-skill and a without-skill arm. On its own it cannot separate what the
always-on rules add from what a skill adds, keeps no record in the
repository, and has no way to compare two revisions of a skill.
[Spec 003](../../specs/003-skill-delta-evals/spec.md) built a thin wrapper
for those three gaps, `evals/cli.py`, and recorded a baseline:
[skill-evals-2026-12](../reference/skill-evals-2026-12.md).

The baseline contradicted reading-based verdicts in both directions:

- reporting is not a no-op on Opus 5.5: it lifts two graders of a new case;
- reporting also costs the after-action review its question order on
  Sonnet 5.5 (3/3 → 0/3), which no one had noticed;
- the recall loss the review expected from severity filtering did not
  appear in the security-audit and giving-feedback cases;
- prompt-guru adds concrete checks but also generic self-check wording.

## Decision

- **A pull request that changes the behavior of a skill or a rule pack
  merges only with a `compare` result.** Behavior means a skill's body,
  references, or description, or a rule file's text; typo and link fixes
  are not behavior. The comparison is between a baseline recorded on
  `main` from the unchanged content and a batch from the branch, with the
  same model, effort, judge, rules, cases, and Claude Code version. The
  result goes in the pull request description.
- **Measurement uses `claude plugin eval` through `evals/cli.py`,** which
  adds the rules variant and commits each batch as a record under
  `skills/<skill>/evals/`. Procedure: [evals/README.md](../../evals/README.md);
  contributor rules: [CONTRIBUTING.md](../../CONTRIBUTING.md#change-a-skills-behavior).
- **A skill with no eval case gets a case and a baseline first,** before
  the change it is meant to judge.
- **A description change is judged by load tests** on the held-out
  requests, on Sonnet 5.5 (C2), the model the review names for skipping
  skills.
- **Verdicts are read, not enforced.** A grader that regresses under the
  R10 rule is discussed in the pull request. It does not block the merge
  automatically, and nothing gates CI on scores. A skill-arm verdict is
  read together with the `rules` arm, which never sees the skill and so
  serves as a control.

## Alternatives considered

- **Keep judging changes by reading them.** The review itself shows the
  limit of this: confident verdicts that the first measurement overturned.
- **skill-creator's eval loop per skill.** It forks a workflow per skill,
  has no rules arm, and keeps no provenance that a later comparison can
  check, so two batches could not be told apart from two configurations.
- **Gate CI on eval scores.** At 3 runs a single verdict can be noise (the
  T032 check produced one in the control arm), and each batch spends
  subscription quota; an automatic gate would block on noise and spend on
  every push.
- **A separate eval harness.** Unnecessary: the built-in runner already
  reads vibe's case format, so the wrapper stays thin.

## Consequences

**Becomes easier:**

- A skill change carries evidence of what it did, including side effects in
  graders it was not aimed at.
- A new model release gets a rerun procedure instead of a fresh review.

**Becomes harder:**

- Each behavior change costs at least one batch on the branch: about USD
  8 API-equivalent for reporting on C2 (the T032 check), spent from the plan's quota on a
  subscription.
- Any change to the judge, model, effort, rules, cases, or Claude Code
  version voids the baselines it touches: `compare` refuses (exit 5) until
  the baseline is recorded again.
- Rewording a grader voids its case's baselines, so grader fixes are
  batched with the next re-baseline (for example TD-010).

**Must now be true:**

- `CONTRIBUTING.md` "Change a skill's behavior" and `evals/README.md` match
  this decision, and records are committed with the ledger.
- Branch `002-harness-adapters` holds an ADR numbered 0010 that collides
  with the communication-harness ADR on `main`; it takes the next free
  number when it merges, after this one.

## Revisit if

The runner can load project instructions or unprefixed project skills
(TD-005, TD-007); a model release changes the cost of a batch enough to
make comparisons rare; three runs prove too noisy to decide merges; or
gating CI on scores becomes affordable and stable.

## Correction (2026-12-08)

The fourth point under Context is wrong. The prompt-guru grader that
seemed to find generic self-check wording matched the notes after the
prompt, where the reply said it had left such a line out; the prompts
held none. The decision stands. The error is one more reason to read a
surprising verdict against the text the judge saw before acting on it
([skill-evals-2026-12](../reference/skill-evals-2026-12.md), TD-011 in
[tech-debt](../tech-debt.md)).
