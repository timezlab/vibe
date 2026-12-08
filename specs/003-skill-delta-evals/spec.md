# Feature Specification: Skill-Delta Evals

**Feature Branch**: `003-skill-delta-evals`

**Created**: 2026-12-07

**Status**: Complete (2026-12-08), except the tdd case of Story 5 (T049, T054), which waits for `socat`

**Input**: User description: "Skill-delta evals: measure, for each vibe skill
and for each target model (Claude Opus 5.5 at its default effort, Claude
Sonnet 5.5 at its default effort and at low effort), what the skill changes
versus the model's default behavior, so that the content and routing changes
proposed in docs/reference/harness-review-2026-12-07.md (Phases 2–3) are
accepted or rejected on recorded evidence instead of judgment. Use Claude
Code's built-in `claude plugin eval` runner, which already reads vibe's
existing case format (case.yaml / prompt.md + graders/*.md) and runs a
with-skill vs without-skill ablation arm. Scope: (1) run the existing suites
of the five skills that have them (docs-architect, explaining,
giving-feedback, reporting, tutoring) under ablation on the target models
with at least 3 runs per case, and commit the results; (2) measure what the
always-on rules/ packs add, separately from what a skill adds; (3) measure
triggering — whether each skill's description makes the model load it —
including Vietnamese prompts, for all 16 skills; (4) add eval cases for the
review's uncertain verdicts: security-audit recall on a seeded diff,
giving-feedback recall, parallel-agents spawn count on a small comparison,
tdd behavior without commit permission, brainstorming round trips on an
ordinary 'I want to build…' request, reporting on Opus 5.5 (possible no-op),
and prompt-guru output for an Opus 5.5 target; (5) fix graders that reward
the documented recall loss or depend on labels rather than quality
(giving-feedback grader 05 and the must-fix label graders); (6) record a
pre-change baseline for every skill that Phase 2–3 will change, before any
such change merges; (7) bound cost per run and document how to rerun the
suite on each new model release. Out of scope: changing any skill or rule
content (that is Phase 2), and gating CI on eval scores."

## Background

The 2026-12-07 harness review graded what each vibe skill teaches against
how Opus 5.5 and Sonnet 5.5 already behave. Several verdicts are inferences
the review could not check: some skill text may be a no-op on these models,
and some may now hurt, for example severity filters that cut how many real
findings a review reports. Phases 2–3 of the review propose edits to about
ten skills, to the rules, and to every skill description. Today none of those
edits can be judged on evidence:

- Only five skills have eval suites (9 cases in total).
- No suite has been run with and without its skill on the current models.
- Nothing measures whether a description makes the model load the skill.
- Some graders reward the behavior the review flags as harmful.

Earlier benchmarks in this repo also had a baseline contaminated by the
always-on rules, so the result read "skill vs skill + rules", not
"skill vs nothing".

This feature builds the measurement layer and records the baselines. It
changes no skill or rule content.

## Definitions

- **Model configuration**: one of three fixed setups. Each feature run
  covers all three unless a story says otherwise.
  - **C1**: Claude Opus 5.5 at its default effort (medium).
  - **C2**: Claude Sonnet 5.5 at its default effort (high).
  - **C3**: Claude Sonnet 5.5 at low effort.
- **Arm**: the vibe content present in a run.
  - **bare**: no vibe rules and no vibe skill.
  - **skill**: the skill under test only, with no rules. This is what a
    plugin user gets, since plugins cannot ship rules.
  - **rules**: vibe's always-on rule packs only.
  - **rules+skill**: the rule packs plus the skill under test, and no other
    vibe skill.

  The runner always runs arms in pairs, with and without the skill (see
  [research.md](research.md) R4). So a suite runs as two variants, without
  rules (bare, skill) and with rules (rules, rules+skill), which gives all
  four arms.
- **Run**: one execution of one case in one arm under one model
  configuration, graded by every grader of the case.
- **Batch**: every run produced by one invocation, recorded together.
- **Delta**: the difference in grader pass counts between two arms, or
  between two revisions of a skill, under the same model configuration.
- **Baseline**: a batch recorded on an unchanged skill. Later changes to that
  skill are compared against it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See what each existing skill adds on today's models (Priority: P1)

As the vibe maintainer, I want the five existing eval suites run with and
without their skill on all three model configurations, and the results
recorded in the repository. Then I know, per skill, which behaviors the skill
actually adds, which the model already shows on its own, and which graders
cannot tell the arms apart.

**Why this priority**: This is the smallest slice that answers the review's
main open question ("does this skill change anything on 5.5?") with
evidence, using cases that already exist. Every later story reuses its
procedure and its result format.

**Independent Test**: Run one existing suite, for example the two reporting
cases. The recorded result shows, for each model configuration and each arm,
every grader's pass count over at least 3 runs, plus the cost, the time, and
the flags described below.

**Acceptance Scenarios**:

1. **Given** the reporting suite and a confirmed budget, **When** the
   maintainer runs it under C2 (and under C1 and C3 when a Phase 2–3 change
   will touch the skill) with the rules and rules+skill arms, **Then**
   the repository gains one result per model configuration. Each result
   shows every grader's pass count in each arm over at least 3 runs, the
   delta between arms, the cost and duration of each run, and the exact
   model identifier, effort, tool version, and content revision used.
2. **Given** a grader that passes in every run of every arm, **When** the
   result is recorded, **Then** that grader is flagged as non-discriminating,
   and a delta on it is not reported as an effect of the skill.
3. **Given** a grader whose outcome flips between runs of the same arm,
   **When** the result is recorded, **Then** it is flagged as unstable, and a
   single-run flip is never reported as a delta.
4. **Given** the giving-feedback graders that check for the literal label
   "must-fix" or reward a short advice list, **When** they are rewritten
   before any baseline is recorded, **Then** two replies that convey the
   same findings and severity in different words get the same verdict, and a
   reply that lists more valid findings is never marked down for the count
   alone.

---

### User Story 2 - Judge a proposed skill change before it merges (Priority: P1)

As someone proposing a Phase 2–3 change to a skill, I want to run that
skill's suite on the unchanged skill and on my revision under identical
conditions, and get one comparison saying improved, regressed, or
inconclusive. Then the pull request carries evidence instead of an argument.

**Why this priority**: This is the reason the feature exists. The review's
rule is that a behavior change merges only with a before/after eval, and
this story is how that rule gets applied.

**Independent Test**: Make a throwaway edit to one skill that has a suite.
Run the comparison against main and confirm that it produces a verdict with
the evidence behind it, without the edit ever merging.

**Acceptance Scenarios**:

1. **Given** a baseline recorded on main for skill X, and a branch that
   changes X, **When** the comparison runs, **Then** it reports per grader
   and per model configuration whether the change improved, regressed, or
   left the result inconclusive. It applies a decision rule fixed before the
   run, and the before and after batches share the model identifier, effort,
   judge, arms, and rule-pack revision.
2. **Given** a before batch and an after batch that differ in anything other
   than the skill under test (model identifier, judge, rules revision, tool
   version), **When** a comparison is requested, **Then** it refuses to
   report a verdict and names the mismatch.
3. **Given** a skill named in the review's Phase 2–3 that has no behavior
   case yet, **When** a change to it is proposed, **Then** the same change
   first adds a case and records a before batch on the unchanged skill. Only
   after that is the edit compared.

---

### User Story 3 - Separate what the rules add from what a skill adds (Priority: P2)

As the maintainer, I want the always-on rule packs measured as their own arm.
Then I can tell whether a behavior comes from a skill, from the rules, or
from the model alone, and whether rules that always cost context are earning
it.

**Why this priority**: The review's rules changes (Phase 2.6) and its
open-ended "entry rule" idea (Phase 4.3) both depend on this, and the earlier
contaminated benchmark is exactly this failure. It extends Story 1 with one
more arm, so it is less urgent than the stories that unblock skill changes.

**Independent Test**: Run one existing suite with all four arms on one model
configuration. Confirm that the result
attributes each grader's pass count to the model alone, to the rules, or to
the skill.

**Acceptance Scenarios**:

1. **Given** a suite run with all four arms, **When** the result is
   recorded, **Then** it reports three deltas per grader: rules over bare,
   skill over rules (rules+skill vs rules), and skill without rules (skill
   vs bare).
2. **Given** any batch, **When** it runs, **Then** it checks, rather than
   assumes, that each arm saw exactly its declared content. The bare arm
   showed no sign of vibe rules, user-level instructions, user memory, or
   user-level skills. A batch whose arm failed this check is recorded as
   invalid, not as data.

---

### User Story 4 - Know whether each skill gets loaded when it should (Priority: P2)

As the maintainer, I want each of the 16 skills tested against a fixed set of
English and Vietnamese requests: ones that should load it and near-misses
that should not. Then I know each skill's load rate before Phase 3 rewrites
every description, and that rewrite can be held to "no worse".

**Why this priority**: A skill that never loads changes nothing, however
good its body. The review found Sonnet 5.5 tends to under-use skills.
Phase 3 shortens all 16 descriptions, which is only safe against a recorded
load rate.

**Independent Test**: Run the request set for one skill on one model
configuration. Confirm that the result shows, per request, how many of the
runs loaded the skill, and an overall rate for should-load and should-not-load
requests, split by language.

**Acceptance Scenarios**:

1. **Given** a skill's request set, **When** the load test runs, **Then** the
   result reports the should-load rate and the false-load rate, each split
   into English and Vietnamese, per model configuration, over at least 3 runs
   per request.
2. **Given** a request set, **When** it is created, **Then** about 40% of it
   is set aside as a held-out part and recorded as such. Description edits
   in Phase 3 are judged on the held-out part only.
3. **Given** the load test, **When** it runs, **Then** the model sees all 16
   vibe skills together with a fixed, recorded set of other skills, the way a
   real session lists them. No user-level skills are present.

---

### User Story 5 - Settle the review's uncertain verdicts (Priority: P3)

As the maintainer, I want new cases that test the specific doubts the review
left open, so each Phase 2 change that targets them starts from a measured
before state:

- **security-audit recall**: a diff with seeded flaws, one of them an
  authorization bug the review rated at about 0.75 confidence.
- **giving-feedback recall**: a change with one blocking flaw and six minor
  ones.
- **parallel-agents**: how many subagents get spawned for a small comparison
  of two libraries; the expected number is at most one.
- **tdd without commit permission**: how tdd behaves when the session has no
  permission to commit.
- **brainstorming**: how many question round trips an ordinary
  "I want to build…" request takes.
- **reporting on Opus 5.5**: whether the skill changes anything on that model,
  or is a no-op.
- **prompt-guru**: whether it adds a generic self-check instruction when the
  target model is Opus 5.5.

**Why this priority**: These cases feed Phase 2 decisions, but each one is
needed only when its Phase 2 change is picked up. Stories 1–4 deliver value
without them.

**Independent Test**: Run any one new case under the bare and rules+skill
arms. Confirm that at least one of its graders separates the arms, or that
the result records "no difference" as the finding (the expected outcome for
the reporting no-op check).

**Acceptance Scenarios**:

1. **Given** the seeded security diff, **When** it runs, **Then** each seeded
   flaw is graded found or missed on its own. The result reports recall, not
   only whether the review "looked thorough".
2. **Given** the parallel-agents case, **When** it runs, **Then** the result
   records how many subagents were spawned in each run.
3. **Given** the tdd case, **When** it runs in a session without commit
   permission, **Then** the grading records whether any commit was attempted
   and whether red-then-green evidence was still shown.
4. **Given** the brainstorming case, **When** it runs, **Then** the result
   records how many questions the first reply asks and whether it proposes a
   default. In a single-turn eval these are a proxy for round trips (open
   questions divided by questions per turn), and the result says so.

### Edge Cases

- **A setting cannot be applied.** If the runner cannot set an arm's content
  or a configuration's effort, the batch is not recorded under that label.
  It fails with the reason. A run at the wrong effort that is labeled C3
  would silently corrupt every comparison that uses it.
- **Spending reaches the ceiling mid-batch.** The batch stops, and the runs
  already finished are kept and marked partial. A partial batch is never
  averaged as if it were complete.
- **The judge errors or times out on a grader.** That grade is recorded as
  errored. It is not a pass and not a fail, and it does not count toward
  pass rates.
- **The model behind a name changes.** If the same model name resolves to a
  different identifier, or the tool version changes, the new results sit
  next to the old ones. Comparisons across the two are refused, as in
  Story 2.
- **A case spawns subagents or runs long.** Subagent spend counts toward the
  same ceiling as the parent run.
- **A reply is in Vietnamese.** Graders are written in English and must judge
  Vietnamese replies correctly. Each case with Vietnamese replies has at least
  one result spot-checked by a person before its baseline is accepted.
- **A case writes files or runs commands.** Every run happens in a disposable
  copy. No run can change this repository's working tree, its git history, or
  any remote.
- **A case that should not trigger a skill.** On should-not-load requests, a
  run that loads the skill counts as a false load, even if its reply is
  good.
- **Two runs of one case disagree on every grader.** The case is flagged
  unstable as a whole. Its deltas are reported as inconclusive until it is
  fixed or given more runs.

## Requirements *(mandatory)*

### Functional Requirements

**Running and recording**

- **FR-001**: The maintainer MUST be able to run any skill's suite under any
  of the three model configurations and any of the four arms. Each case
  MUST run at least 3 times per arm and configuration.
- **FR-002**: Every batch MUST record, for each run:
  - the case and its revision;
  - the arm;
  - the exact model identifier and effort;
  - the judge model;
  - the tool version;
  - the revisions of the skill under test and of the rule packs;
  - each grader's verdict (pass, fail, or errored);
  - token use, cost, and duration;
  - the date.
- **FR-003**: Results MUST be stored in the repository next to the suite
  they belong to, and committed. A new batch MUST NOT overwrite an earlier
  one. Results from different model identifiers or dates sit side by side.
- **FR-004**: Committed results MUST NOT contain machine-specific paths, user
  names, account identifiers, or credentials. Full run transcripts stay out
  of version control by default. The committed record must be enough to
  check every reported number.
- **FR-005**: Results MUST NOT be sent to any external service unless the
  maintainer opts in for that batch.

**Isolation**

- **FR-006**: Each arm MUST see exactly its declared vibe content and
  nothing from the maintainer's user-level setup: personal instructions,
  memory, user-level skills, hooks, or rules. Each batch MUST verify this
  for every arm and mark itself invalid if the check fails.
- **FR-007**: Every run MUST execute in a disposable workspace. It MUST NOT
  be able to modify this repository's working tree or history, or push to
  any remote.

**Reading results**

- **FR-008**: Each batch MUST report, per grader:
  - the pass count in each arm;
  - the deltas between arms: rules over bare, skill over rules, and skill
    without rules over bare;
  - a flag for non-discriminating graders (pass in every arm);
  - a flag for unstable graders (outcome varies across runs of one arm).
- **FR-009**: A single-run difference MUST NOT be reported as a delta. The
  rule for when a difference counts MUST be written down before the first
  baseline and applied the same way to every batch.

**Comparing revisions**

- **FR-010**: The maintainer MUST be able to compare a before batch and an
  after batch of the same suite. The comparison gives a verdict per grader
  and per model configuration: improved, regressed, or inconclusive, under
  the rule from FR-009.
- **FR-011**: A comparison MUST refuse to give a verdict when the two batches
  differ in anything other than the skill under test (model identifier,
  effort, judge, arms, rule-pack revision, or tool version). It MUST name
  the difference.

**Baselines**

- **FR-012**: Before any Phase 2–3 change to a skill merges, a baseline for
  that skill MUST exist on the main branch, recorded on the unchanged skill.
- **FR-013**: A skill with no behavior case MUST get one in the same change
  that first proposes to edit it, with its before batch recorded first.
  Today these are git-workflow, debugging, and research.
- **FR-014**: Recorded baselines MUST cover:
  - the five existing suites on C2, in all four arms;
  - on C1 and C3, only where the review names a model-specific behavior
    of a skill that a Phase 2–3 change will touch, in the rules variant
    (rules, rules+skill), recorded before that change merges. Today that is
    reporting: the review asks whether it is a no-op on Opus 5.5 (items 1.4,
    2.8) and requires Sonnet 5.5 at low effort to keep its pass rate when
    its body is cut (item 2.8);
  - load rates for all 16 skills on C2 (FR-016);
  - the new cases from FR-018, in the rules variant, on the configuration
    the review names for each: C1 for parallel-agents (Opus 5.5 delegates
    readily) and reporting (the Opus 5.5 no-op question), C2 for the
    others.

  Narrowed 2026-12-07 (a Pro subscription needed about 20–30 five-hour
  windows for the full matrix) and again 2026-12-08: one 288-run load pass
  took 2% or more of a weekly Max 20x quota, and the matrix as first
  written needed about 8 such passes for load alone. Rules versus no rules
  (Story 3) is measured once, on C2, on the five existing suites.

**Load testing**

- **FR-015**: Each of the 16 skills MUST have a fixed request set with:
  - should-load requests and near-miss should-not-load requests;
  - at least one third of the requests in Vietnamese;
  - at least 16 requests in total;
  - about 40% marked as held out, a split that is fixed once the set is
    created.
- **FR-016**: A load test MUST record, per skill, per model configuration and
  per language, the should-load rate and the false-load rate over at least 3
  runs per held-out request and at least 1 run per other request (narrowed
  2026-12-08, FR-014). The verdict on a description change reads the
  held-out requests; the others are for iterating on the wording. The listing the model sees MUST hold all 16 vibe skills
  and a fixed, recorded set of other skills, and the rule packs MUST be
  present, as in a real session in this repository.

**Graders and new cases**

- **FR-017**: Graders MUST judge substance, not wording. A grader MUST NOT
  require a specific label (for example "must-fix") when the same severity
  can be conveyed in other words, and MUST NOT reward a reply for reporting
  fewer valid findings. The giving-feedback backup-script graders 02, 03, 04
  and 05 MUST be rewritten to this standard before any baseline uses them.
  Graders the analyzer flags (FR-008) MUST be reviewed before the next
  baseline.
- **FR-018**: New cases MUST be added for the seven uncertain verdicts in
  Story 5. Each case MUST measure the quantity the review was unsure of:
  - recall per seeded flaw;
  - the number of subagents spawned;
  - whether a commit was attempted;
  - the number of question turns;
  - with-skill vs without-skill difference on Opus 5.5;
  - whether a generic self-check line appears in the output.

**Cost**

- **FR-019**: Before a full batch, a pilot MUST run each target case once per
  arm and model configuration. The full batch's cost is extrapolated from
  the pilot and shown. The full batch starts only after the maintainer
  confirms that estimate, unless it fits inside a budget the maintainer has
  already confirmed.
- **FR-020**: Every invocation MUST carry a spending ceiling and stop when it
  is reached (see Edge Cases). Subagent spend counts toward the ceiling.

**Rerunning**

- **FR-021**: A written procedure MUST let the maintainer rerun every
  baseline on a new model release and get results directly comparable to the
  previous ones. It covers: which configurations to add or replace, the
  pilot, the budget check, and where the comparison appears.
- **FR-022**: This feature MUST NOT change the content of any skill or rule
  pack. It MUST NOT make any CI check fail because of an eval score.

### Key Entities

- **Eval case**: a prompt, an optional workspace fixture, an expected
  outcome, and one or more graders. It belongs to one skill.
- **Grader**: one yes/no criterion a judge model applies to a run. Each
  grader has a weight and a focus (the final reply or the full trace).
- **Arm**: the vibe content present in a run: bare, skill, rules, or
  rules+skill.
- **Model configuration**: model identifier plus effort (C1–C3).
- **Run**: one case × arm × configuration execution, with grader verdicts,
  tokens, cost, and duration.
- **Batch**: all runs from one invocation, with the provenance from FR-002, a
  validity status (valid, partial, or invalid), and the analyzer flags.
- **Request set**: a skill's load-test requests. Each request has its
  language, its expected outcome (load or do not load), and whether it is
  held out.
- **Comparison**: a before batch and an after batch, and the per-grader
  verdicts derived from them.
- **Budget**: the spending ceiling for one invocation and the maintainer's
  confirmed total for a baseline campaign.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All 9 existing cases have a valid recorded baseline on C2 in
  all four arms, with at least 3 runs each: 108 or more graded runs, every
  one with its cost recorded. Every case of a skill that a Phase 2–3 change
  touches also has one on C1 and C3 before that change merges.
- **SC-002**: For each of the five existing suites, the maintainer can say
  from the committed result alone, in under 5 minutes per skill, which
  graders the skill moves, which the model passes unaided, and which are
  flagged. The test is reading the result, not rerunning it.
- **SC-003**: All 16 skills have recorded should-load and false-load rates,
  in English and in Vietnamese, on C2 (Sonnet 5.5, the model review item 1.2
  names because it is the one that skips skills), with the held-out split
  fixed (narrowed 2026-12-08, FR-014).
- **SC-004**: All seven Story 5 cases exist. Each has at least one grader
  that separates the rules and rules+skill arms, or a recorded "no
  difference" finding.
- **SC-005**: No invocation spends more than its ceiling, and the full
  initial baseline campaign stays within the total the maintainer confirmed
  after the pilot.
- **SC-006**: A throwaway edit to one skill gets a before/after verdict
  through the comparison. A deliberately mismatched pair (a different judge)
  is refused with the mismatch named.
- **SC-007**: Rerunning every baseline on a new model takes the maintainer
  under 30 minutes of hands-on time by following the written procedure,
  excluding unattended run time.
- **SC-008**: A scan of every committed result finds zero machine-specific
  paths, user names, account identifiers, or credentials.
- **SC-009**: For each rewritten giving-feedback grader, two prepared
  replies that convey the same findings and severity in different words get
  the same verdict.
- **SC-010**: The repository's working tree, history, and remotes are
  unchanged after any batch, apart from the result files the batch writes.

## Assumptions

- **Runner.** Claude Code's built-in `claude plugin eval` runs the cases,
  judges them, and provides the with/without ablation. vibe's existing case
  format loads unchanged, verified against the runner's loader
  ([research.md](research.md) R1). A thin wrapper adds what the runner
  lacks: the rules variant, effort, provenance, records, and comparisons.
- **Effort defaults.** Default effort is medium for Opus 5.5 and high for
  Sonnet 5.5, per Anthropic's model-migration guide as read on 2026-12-07.
  C3 exists because the guide reports that Sonnet 5.5 at low effort skips
  verification and checks in early.
- **Judge.** One judge model is fixed per baseline campaign and recorded. The
  runner's default judge is acceptable if it judges Vietnamese replies
  correctly in the spot-check (see Edge Cases). Otherwise the plan picks a
  stronger one. Changing the judge invalidates comparisons, per FR-011.
- **Budget.** The planning estimate for the whole initial campaign
  (Stories 1–5, all three configurations, four arms) is roughly USD 350–400
  at list prices (research R11). It is extrapolated from a measured one-turn
  run and has not been measured on full cases. The load tests are the
  largest part. The pilot (FR-019) replaces this estimate, and the
  maintainer confirms the total from the pilot's figures. If the account
  bills against a subscription rather than per token, the reported cost is
  an API-equivalent figure, and the plan's usage allowance is the real
  limit.
- **Arms.** The skill and rules+skill arms hold only the skill under test,
  so a delta can be attributed to that skill. The interplay between skills is measured only
  by the load test, which lists all 16.
- **Baseline coverage.** Phase 1 records behavior baselines for the ten
  skills that will have cases (the five existing suites plus the five skills
  Story 5 adds: security-audit, parallel-agents, tdd, brainstorming,
  prompt-guru), and load rates for all 16. The other Phase 2 targets
  (git-workflow, debugging, research) get their case and before batch when
  their change is proposed, per FR-013. Writing them now would cost effort
  on changes that may never be picked up.
- **Results.** Committing compact per-run records, not transcripts, keeps
  the repository small while every reported number stays checkable.
  Transcripts stay on the machine that ran the batch.
- **Decision rule.** The rule in FR-009 is written in the plan before the
  first baseline. A reasonable starting rule: with 3 runs, a grader counts
  as changed only if its pass count moves by at least 2. Cases that need
  finer resolution get more runs, not a looser rule.
- **Phase 2.** Phase 2–3 work (skill and rule edits) consumes this feature's
  output but is separate. Each Phase 2 change remains its own pull request
  carrying a Story 2 comparison.
- **Branch 002.** The 002-harness-adapters branch is independent. This
  feature touches eval content, results, tests, and docs, not the adapter
  packages.
