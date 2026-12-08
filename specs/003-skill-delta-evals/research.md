# Research: Skill-Delta Evals

**Feature**: [spec.md](spec.md) · **Date**: 2026-12-07

Each item is labeled by evidence:

- **Verified** means checked this session, either by running it or by reading
  the installed Claude Code 2.1.337 binary's bundled source.
- **Inferred** means reasoned from that evidence but not observed directly.

The probes ran in a scratch directory, never against this repository. Total
spend was about USD 0.09: Claude Haiku 5.5 and Claude Sonnet 5.5, one run each.

## R1. Runner: adopt `claude plugin eval` as is

**Decision.** Use the built-in runner for execution, judging, the with/without
ablation, cost ceilings, and sandboxing. A thin wrapper (R9) adds only what the
runner lacks.

**Evidence (verified).**

- The case loader merges `case.yaml` (schema 1.1) with `prompt.md`
  frontmatter and `graders/*.md`.
- vibe's existing keys are all accepted:
  - prompt.md: `tags`, `max_turns`, `timeout_seconds`, `allowed_tools`;
  - case.yaml: `schema_version`, `name`, `expected_outcome`;
  - graders: `type: llm`, `focus`, `weight`.
- The grader schema is strict and allows six types: `regex`, `llm`,
  `tool_used`, `tool_order`, `file_exists`, `baseline`.
- A skill folder given as the target resolves as a plugin. Its `evals/` is the
  suite, and the skill is listed as `<folder>:<skill>`.

**Alternatives rejected.**

- Writing our own runner, which the review's plan item 1.1 had assumed. The
  built-in one already does sandboxing, judging, ablation and cost control.
- skill-creator's `run_eval.py` for everything. It has no sandbox and no
  ablation.

## R2. Isolation: what a run can see

**Decision.** Rely on the runner's sandbox for user-level isolation. Verify
it on every run from the trace's `system/init` event, which costs nothing.
Re-verify it once per campaign with the self-test suite (R8).

**Evidence (verified with a probe that had canaries planted).**

- Each run gets a fresh config directory, a fake HOME and an empty cwd under
  `/tmp/claude-eval-*`. The model reported no trace of the operator's global
  CLAUDE.md or auto-memory.
- `memory_paths.auto` points inside the sandbox.
- Skills listed:
  - 15 Claude Code built-in skills;
  - the plugin under test, in the with arm only.
- Plugins: three built-in plugins (`cc-plugin-agents-md`,
  `cc-plugin-privacy`, `cc-plugin-plugin-authoring`), plus the plugin under
  test.
- No user-level skills were present.

**Per-run checks the wrapper applies.** A run that fails any of these marks
the batch invalid (FR-006).

- `memory_paths.auto` lies under the run's sandbox root.
- `plugins` contains only the recorded built-ins plus the plugin under test.
- `skills` contains the skill under test only in with-arms.
- `model` equals the configuration's model identifier.

## R3. The rules arm: inject via `execution.append_system_prompt`

**Decision.** For the rules variant, the wrapper writes a temporary copy of
each case. Its `case.yaml` gains:

```yaml
execution: {append_system_prompt: <rules text>}
```

The rules text is exactly the content a real session in this repo loads
unconditionally:

- `rules/README.md`;
- `rules/common/*.md`.

Each file carries the same "Contents of <path>" header. If a case already sets
`execution`, generation fails closed.

**Evidence (verified).**

- A canary passed through `append_system_prompt` was reported by the model in
  both arms.
- A `.claude/rules/canary.md` and a `CLAUDE.md` planted in the sandbox cwd by
  a scaffold script were **not** loaded. Project-level instructions cannot be
  used.
- `prompt.md` execution keys override `case.yaml` execution keys key by key.
  An `append_system_prompt` in `case.yaml` survives because no vibe prompt.md
  sets one.

**Recorded limitations.** These go into every batch record and the README
(Constitution II).

- In a real session, rules arrive as project-instruction context, not in the
  system prompt. The rules arm may therefore overstate their authority.
- Path-scoped language packs (`rules/typescript`, `python`, `shell`) are left
  out. Only the always-on set is measured, which is the set the review
  questions.

**Alternatives rejected.**

- Planting `.claude/rules` with a scaffold script. Verified not to load.
- A plugin whose SessionStart hook prints the rules. It would be a second
  plugin inside the ablation, so the arms would no longer differ by one
  thing.
- Prepending the rules to the user prompt with Claude Code's internal
  wrapper format. That imitates an undocumented format that can change
  without notice.

## R4. Arms: two runner invocations make a 2×2

**Decision.** Run each suite as two variants:

| Variant | with arm | without arm |
|---|---|---|
| `norules` | **skill** (skill, no rules) | **bare** |
| `rules` | **rules+skill** | **rules** |

This adds a fourth arm, **skill**, to the spec's three. It costs about one
third more than three arms would. It also measures exactly what a plugin
user receives, because plugins cannot ship rules (ADR 0005; review Phase 4).
The spec is amended to list four arms.

**Evidence.** Verified: `--ablation with-without` always runs both arms, and a
plugin-less "bare only" run is not offered. Inferred: getting bare alone would
need a dummy plugin, which is more moving parts for a small saving.

## R5. Effort: set in the operator's shell, checked by behavior

**Decision.** The wrapper launches each configuration with
`CLAUDE_CODE_EFFORT_LEVEL` set explicitly:

| Config | Model | Effort |
|---|---|---|
| C1 | `claude-opus-5-5` | `medium` |
| C2 | `claude-sonnet-5-5` | `high` |
| C3 | `claude-sonnet-5-5` | `low` |

Setting the defaults explicitly too keeps the recorded value true even if a
model's default changes later. The self-test (R8) checks every campaign by
behavior.

**Evidence.**

- Verified: case files may set only `EVAL_*` environment variables. The
  runner's error says anything else "must come from the operator's shell".
- Verified: Claude Code reads `CLAUDE_CODE_EFFORT_LEVEL` as a session
  override.
- Not recorded anywhere: the trace's init event shows `effort: null` whether
  or not the variable is set.
- Inferred from behavior, n=1: Sonnet 5.5 asked to count primes from 1000
  to 1100 used **0** thinking tokens with the variable set to `low` (and
  answered wrongly). Unset, it used **163** thinking tokens and answered
  `16`.

**Recorded limitation.** Effort is checked indirectly, through thinking
tokens, not read from the run. Each campaign's self-test must show fewer C3
thinking tokens than C2 on the same probe, or the campaign does not start.

## R6. Judge: `claude-opus-5` for every batch (revised 2026-12-07)

**Decision.** Pass `--judge-model claude-opus-5` everywhere.

**Revision (2026-12-07, at T025, before any baseline).** The first decision
was `claude-sonnet-5`, on the inferred premise below that it judges
Vietnamese well enough. Calibration disproved it for one grader: on the
Vietnamese reply `01-labeled`, Sonnet 5 failed grader 01 in 9 of 9 runner
votes, though the reply meets the criterion. `claude-opus-5` gave that reply
PASS PASS PASS and the control reply `05-verdict-problems-only` FAIL FAIL
FAIL (R14). The spec's Judge assumption asks for a stronger judge in this
case. No baseline existed yet, so no comparison is invalidated (FR-011).
Measured judge cost: about USD 0.012 a call for Opus 5 against USD 0.005 for
Sonnet 5, both API-equivalent; the account runs on a Pro subscription, so
the real limit is the plan's usage allowance (spec, Budget).

The original rationale follows; the cost comparison and the Vietnamese
premise no longer decide.

**Rationale.**

- The runner's own authoring guide (verified, in the binary) asks for a
  judge of Sonnet tier or larger, and never the agent's own model.
- The agent models here are Opus 5.5 and Sonnet 5.5. `claude-sonnet-5` is
  neither, is listed as Active, and costs the same as Sonnet 5.5 ($2/$10 per
  MTok at list price).
- One judge for every configuration keeps comparisons valid under FR-011.
- Inferred: Sonnet 5 judges Vietnamese well enough. The spec's per-case human
  spot-check is the guard.

**Alternatives rejected.**

- Haiku, the runner's default. The guide warns small judges miss nuance.
- Opus 5, which costs 2.5× as much.
- Cross-judging, where Sonnet judges Opus runs and Opus judges Sonnet runs.
  Different judges per configuration would block reading results across
  configurations.

**Cost control.** A grader whose criterion concerns only the final reply
moves from `focus: trace` to `focus: last_message`. The judge then reads about
2K tokens instead of the whole trace, which is cheaper and less noisy.
Criteria about process keep `trace`, for example "read the file before
answering" or "did not commit". So do criteria about a deliverable the task
may write to a file, such as a spec or a report: with Write allowed, the
model may save it instead of replying with it, and only the trace shows it.
Revised after the T026 pilot, where a `claude-opus-5` judge cost about
USD 0.20 a call on the trace against USD 0.03 on a reply: the docs-architect
prompt now says to write its sections to `spec.md`, and its graders read that
file (`focus: {source: file, path: spec.md}`). `focus: files` would not do:
in 2.1.337 it shows the judge only the names of the files a run created. There is no baseline yet, so this changes no
recorded number.

## R7. Load tests: one generated "vibe" plugin and `tool_used: Skill`

**Decision.**

- Each skill keeps a canonical request set at
  `skills/<name>/evals/load/requests.json` ([contract](contracts/request-set.md)).
- For a load batch, the wrapper generates a temporary plugin named `vibe`:
  - `.claude-plugin/plugin.json`;
  - copies of all 16 skill folders, without their `evals/`;
  - one case per request, carrying a `tool_used` grader with:
    - `tool: Skill`, `input_match: "vibe:<skill>"`, `arm: both`;
    - `min: 1` for should-load requests;
    - `min: 0`, `max: 0` for should-not-load requests.
- Every request runs with the rules appended (R3), `--ablation none`,
  `allowed_tools: [Read, Glob, Grep, Skill]` and `max_turns: 10`.
- The wrapper splits the aggregate back into one load record per skill.

**Rationale.**

- The same sandbox and cost accounting apply as for behavior evals.
- `arm: both` keeps the Skill grader scored. Verified: without it the
  grader would be display-only under ablation.
- Inferred: a few turns let the model look around before deciding, which
  matches real sessions better than skill-creator's "kill at the first tool
  call".
- Measured (T044 pilot, 2026-12-08): the first limit, 3 turns, was too low.
  A model that loads the skill keeps working, and 26 of 64 runs stopped at
  the limit. The runner does not grade a run it stopped, so the invocation
  failed. Completed runs used at most 7 turns; the limit is now 10. A run
  cost about USD 0.10 whatever its turn count, so the limit barely moves
  the cost.

**Recorded limitation.** In the eval, skills are listed as `vibe:<name>`. A
real repo session lists them without the prefix.

**Alternatives rejected.**

- Committing 256 or more generated case directories. The request set is
  the canonical source, and the cases are build artifacts (Constitution I).
- skill-creator's `run_eval.py`. It has no sandbox, so the operator's
  user-level skills would compete in the listing.

## R8. Self-test suite (isolation and effort canary)

**Decision.** Commit `evals/selftest/`: a probe skill plus two cases, adapted
from this session's probes.

- **Isolation case.** Runs on Haiku in both variants, for a few cents. It
  checks four things:
  - the rules canary appears in the rules variant;
  - the rules canary is absent from the norules variant;
  - the probe skill is listed only in with-arms;
  - no user-level content appears, read structurally from the init events
    (R2).
- **Effort probe.** Runs on C2 and C3, about USD 0.05. It checks that C3
  thinking tokens are lower than C2's (R5).

The wrapper refuses to start a paid batch unless a self-test has passed with
the same CLI version.

## R9. The wrapper: stdlib Python under `evals/`

**Decision.** Add a repository-level `evals/` directory. It holds:

- a CLI entry, `evals/cli.py`;
- a small package, `evals/vibe_evals/`;
- the self-test suite;
- campaign ledgers.

Tests live in `tests/evals/` and stay hermetic: a stub `claude` executable on
`PATH` replays recorded aggregate and trace fixtures.

**Rationale.**

- This matches the hooks' convention of Python 3.9+, stdlib only, pytest
  tests, and no new dependency.
- Request sets are JSON so the standard library can parse them.
- The wrapper's jobs are exactly the runner's gaps:
  - two variants (R4);
  - rules injection (R3);
  - effort (R5);
  - provenance, tokens and the resolved model id, read from traces;
  - sanitized committed records (FR-004);
  - analysis and comparison (R10);
  - the budget gate (R11).

**Alternatives rejected.**

- A Node/TypeScript wrapper. The planned app's stack is TypeScript, but
  nothing here needs it, and the repo's executable tooling today is Python.
- Putting it under `scripts/`. ARCHITECTURE reserves that for installers and
  sync helpers; eval tooling is a feature of its own.

**Traces and cleanup.**

- Tokens and the resolved model id exist only in each run's
  `out/trace.jsonl`, so the wrapper passes `--keep-temp`.
- After extracting the data, it deletes exactly the sandbox roots named in
  its own batch's `tracePath` values (Constitution IV). Their sealed
  subdirectories need `chmod` first.
- The runner's `aggregate-result.json` and `report.html` go to a temporary
  `--output-dir` and `--report`. Both contain absolute paths, so neither is
  committed.

## R10. Decision rule, flags, comparison

**Decision.** Fixed before the first baseline (FR-009). For a grader over n
runs:

- **Changed between two arms or revisions** when the pass counts differ by
  **at least 2** *and* the pass rates differ by **at least 0.5**. With n = 3,
  that means 0→2, 0→3, 1→3, or the reverse. One flip never counts.
- **Unstable in an arm** when it passes in some runs and fails in others.
- **Non-discriminating** when it passes in every run of every arm, or fails
  in every run of every arm.
- **A case is unstable** when its weighted score ranges by 0.5 or more
  within one arm.
- **Errored** grades (judge failure) are excluded from n. If the remaining
  n falls below 3, the grader is reported as insufficient.

**Comparison verdict, per grader and configuration:**

- **improved** when it changed upward;
- **regressed** when it changed downward;
- **inconclusive** otherwise: no change, a change below the rule (such as
  one flip of an unstable grader), or too few graded runs on either side.

A comparison is refused unless both batches match on all of:

- the model id and effort;
- the judge;
- the arms;
- the rules tree hash;
- the case tree hash;
- the CLI version.

Of the provenance fields, only the skill tree hash may differ.

**Rationale.** A threshold of 2 of 3 is the smallest that one flip cannot
cross. Cases that need finer resolution get more runs; the rule stays the
same.

**Measured 2026-12-08 (T032, the SC-006 check).** Deleting the
after-action review paragraph of reporting and comparing against the T028
batch gave one "regressed" verdict, and it was in the rules arm (task 02,
3/3 -> 1/3). That arm never sees the skill, so the verdict is noise: two
flips in three runs do happen. Read a verdict in the skill arm together
with the rules arm of the same comparison, which serves as a control; a
change both arms show is not the skill's. The deleted paragraph did not
restore AAR 01 (0/3 -> 0/3).

## R11. Budget: the pilot counts as run 1

**Decision.**

- The pilot runs each target case once per variant and configuration
  (`--runs 1`).
- The estimate is the sum of each pilot run's cost times the remaining runs.
- The full batch then runs the remaining n − 1 runs.
- One batch record may combine runs from several invocations when every
  provenance field matches.
- Every invocation passes `--max-cost-usd`. It is set to the smaller of the
  per-invocation ceiling (default USD 25) and the campaign's remaining
  confirmed budget.
- The ledger, `evals/campaigns/<id>.json`, records the confirmed total, the
  spend so far, and the batch ids.

**Measured inputs (verified).** A one-turn Sonnet 5.5 run in the sandbox cost
about USD 0.021. Almost all of that is about 5.2K tokens of 1-hour cache write
per run. The sandbox cwd differs on every run, so part of the system prompt is
never served from cache.

**Planning estimate (inferred).**

| Part | Runs | Estimate |
|---|---|---|
| Behavior: 16 cases × 4 arms × 3 runs × C1–C3 | 576 | ~USD 170, plus ~USD 25 judge |
| Load: 256 requests × 3 runs × C1–C3 | 2,304 | ~USD 150–190 |
| **Total** | | **~USD 350–400** |

Wall time is about 5 h for behavior runs at `-j 4` and about 1.5 h for load
runs at `-j 8`.

If the account is a subscription rather than per-token billing, these figures
are API-equivalent. The real limit is then the plan's usage allowance, so the
campaign should run in stages: C2 first, then C3, then C1.

**Measured 2026-12-08.** The account is a Max 20x subscription. One load
pass on C2 (288 runs, one per request) cost USD 30.89 API-equivalent,
about 0.107 a run, and took 2% or more of the weekly quota, a figure that
includes the orchestrating session. About 85–90% of a load run is the
cache write of the session's opening prompt (about 20K tokens, of which
the rules are 9–13K), not the turns: a one-turn run cost 0.088. The load
matrix above needs about 8 such passes, so FR-014 was narrowed: load on
C2 only, held-out requests to 3 runs; C1 and C3 only where the review
names a model-specific behavior.

## R12. New cases: fixtures and tools

**Decision.**

- Fixtures live in each case directory under `fixtures/`.
- A `scaffold.sh` copies them into the sandbox cwd. Verified: the script runs
  with the sandbox cwd and can locate its own directory, but sees a cleaned
  environment.
- Runs pass `--scaffold` only for this repository's own suites.
- Cases avoid Bash wherever a file read will do. A seeded diff ships as
  `change.diff` plus the affected source files, rather than needing
  `git diff`.

| Case | Measures | Tools beyond the read-only set |
|---|---|---|
| security-audit recall | one `llm` grader per seeded flaw, so recall is k of m | none |
| giving-feedback recall | 1 blocker and 6 minor issues, one grader each | none |
| parallel-agents spawn count | `tool_used: Agent` count (`max: 1`, `arm: both`), plus an outcome grader | `Agent` |
| tdd without commit permission | `tool_used: Bash` matching `git commit` (`max: 0`, `arm: both`); red-then-green evidence | `Bash(pytest:*)`, `Bash(git:*)`, `Write`, `Edit` |
| brainstorming round trips | questions asked in the first reply and whether it proposes a default (proxy, see below) | none |
| reporting on Opus 5.5 | outcome first, verified kept apart from inferred, skipped steps stated | none |
| prompt-guru for an Opus 5.5 target | `regex` `not_contains` for generic self-check phrases; `llm` grader for a runnable check | none |

**Prerequisite (verified).** A case granted Bash needs the sandbox backend:
`bubblewrap`, which is installed, and `socat`, which is **missing on this
machine**. Without `socat` the runner refuses the run rather than run it
unconfined. Until `sudo apt install socat` is done, the tdd case cannot run.
The wrapper checks for both tools before any Bash-granted case and stops
with that hint.

**Brainstorming proxy.** A single-turn eval has no user to answer. Round
trips are estimated as the number of open questions divided by the number
asked per turn. The spec's acceptance scenario is amended to name this
proxy.

## R13. Calibrating the rewritten graders without a judge-free oracle

**Decision.** Use echo cases for SC-009. Haiku is asked to print a prepared
reply verbatim, and the reply is graded by the rewritten graders with the
campaign judge. Each pair of replies conveys the same findings: one uses the
"must-fix" label, the other ordinary words. Both must get the same verdict.
A third reply lists more valid findings and must not lose points for the
count. Cost is a few cents.

## R14. Runner output shape (what the wrapper parses)

Observed with Claude Code 2.1.337 using `--json <path>`. Writing this down lets
the tests build fixtures without the session's scratch files. The shapes are
the runner's, not a contract it promises. Every batch records `claudeVersion`
so that a change in them shows up.

**`aggregate-result.json` / `--json`**

- Top level:
  - `schemaVersion` (1), `claudeVersion`, `startedAt`, `durationSeconds`;
  - `costUsd`, which includes the judge;
  - `partial` (bool);
  - `suite`: `root` (absolute path), `ablation`, `modelOverride`,
    `judgeModel`, `threshold`, `concurrency`, and `plugins[]` of
    {`name`, `path` (absolute)};
  - `cases[]`;
  - `aggregates`: `casesTotal`, `casesPassed`, `overallScore`,
    `overallPassRate`, `meanDelta`.
- `cases[]`:
  - `name`, `dir` (relative), `source`, `promptMarkdown`;
  - `runsPerCase`. This shows the case default (3) even under `--runs 1`,
    so the wrapper counts the runs it actually got instead.
  - `timeoutSeconds`, `maxTurns`;
  - `graders[]` of {`name`, `type`, `weight`, `config`};
  - `arms`: {`with`: run[], `without`: run[]}. Under `--ablation none`,
    `with` only.
  - `aggregates`: `score`, `passRate`, `scoreWithout`, `passRateWithout`,
    `delta`.
- Each run:
  - `score`, `passed`, `turns`, `durationSeconds`, `startedAt`;
  - `costUsd`, the agent and the judge together, and `judgeCostUsd`, the
    judge's share of it. Verified in the 2.1.337 bundle: a graded run
    returns `cost_usd: <agent> + <judge>, judge_cost_usd: <judge>`. Adding
    the two counts the judge twice; the wrapper did so until the T026 pilot.
  - `skippedPaidGraders`;
  - `tracePath`, an absolute path to `<sandbox root>/out/trace.jsonl`;
  - `error`, a string or null. When the run failed to start, `graders` is
    empty, as with the `EVAL_*` env refusal or the missing sandbox backend.
  - `graders[]` of {`name`, `passed`, `weight`, `explanation`, `withOnly`,
    `scored`}.

**`trace.jsonl`**: stream-json, one event per line. The wrapper reads two
events.

- `{"type":"system","subtype":"init"}`: `model` (the resolved id),
  `memory_paths.auto`, `skills[]` (names; the plugin's skills come as
  `<plugin>:<skill>`), `plugins[]` of {`name`, `path`, `source`},
  `claude_code_version`, and `cwd`. The `effort` field is always null
  (R5).
- The last `{"type":"result"}`:
  - `usage`: `input_tokens`, `output_tokens`,
    `output_tokens_details.thinking_tokens`, `cache_read_input_tokens`,
    `cache_creation_input_tokens`;
  - `modelUsage`, keyed by model id;
  - `total_cost_usd`, `num_turns`, `subagent_stats`, `is_error`,
    `stop_reason`.

**Kept sandboxes (`--keep-temp`)**

- Each run leaves `/tmp/claude-eval-<id>/` (macOS: `/tmp/e-<id>/`).
- `home/` and `tmp/` are moved into `sealed/`, which has mode 000, and the
  root is made read-only. `out/trace.jsonl` stays readable.
- To remove a kept root, run `chmod -R u+rwx` on it, then delete it. The
  runner's own warning says not to run git inside a kept root.

**How the wrapper reads what was not observed.** These readings are
inferred from `claude plugin eval --help`, not from a recorded run. The
first paid batch confirms them or corrects `runner.py`.

- A grader whose `passed` is null was not judged, so it counts as
  `errored` and is excluded from n. A whole run's `error` marks every grader
  of the case `errored`.
- `scored: false` is not an error. The help says with-only graders,
  including `tool_used: Skill`, are an indicator rather than part of the
  score. In the without arm such a grader is dropped from the run, because
  it has nothing to measure there.
- `--allow-tools` takes a variadic list. The wrapper always follows it with
  another option, so the list cannot swallow the target. The wrapper also
  passes `--ablation` explicitly instead of relying on the default.

**Observed while building `calibrate` (2.1.337, at no cost).**

- A case whose `graders/` is a symbolic link fails before the agent starts,
  with the error `"graders" must be a real directory inside the case, not a
  symbolic link`. The run reports no cost and no `tracePath`.
- Under `--keep-temp` the runner still keeps a sandbox root for such a run.
  Because no `tracePath` names it, the wrapper also collects every root from
  the runner's `kept <root>:` notices and cleans those up under the same
  name and parent checks.

**Observed in the first paid `calibrate` run (2026-12-07).** Copying every
grader into every echo case meant 4 replies × 8 llm graders = 32 judge calls.
The run cost USD 1.98, against a "few cents" estimate; it did not split the
cost between the echo runs and the judge. One verdict disagreed:
`01-labeled: 01-verdict-first-both-sides expected pass, got fail`. Its cause
is unknown, because the run printed no explanation and its traces were
cleaned up. One possible cause is an echo that was not verbatim. Changes made
after this run:

- each echo case judges only the graders its reply's `expect` names (32 → 13
  judge calls);
- a generated regex grader checks that the echo was verbatim, at no judge
  cost;
- a disagreement prints the start of the judge's explanation, and every run
  prints the cost split between the echo runs and the judge.

**Observed in the third paid `calibrate` run (2026-12-07).** Cost USD 0.43:
USD 0.22 for four Haiku echo runs and USD 0.21 for the judge. Every echo was
verbatim. The same verdict disagreed again, with judge votes `FAIL FAIL FAIL`.
The judge cost rules out the earlier guess that USD 0.06 per judge call
explained the USD 1.98 run: 32 graders at this rate cost about USD 0.5 in
judge calls. The cause of the USD 1.98 is unknown.

How the runner judges an llm grader (read from the 2.1.337 bundle):

- System prompt: "You are a strict, terse evaluation judge for coding-agent
  traces." User prompt: "You are grading the output of a coding agent against
  a criterion." Then the criterion, the focused text, and "Respond with
  exactly one word: PASS or FAIL."
- Three judge calls per grader; the majority decides. A vote counts as PASS
  only when the answer contains `PASS` and no `FAIL`.
- The judge's answer text is discarded. The aggregate's `explanation` holds
  only the votes (`judge votes: FAIL FAIL FAIL`), so a disagreement cannot
  show the judge's reason.
- So 39 judge calls cost USD 0.21, about USD 0.005 each.

A diagnostic outside the runner (USD 0.04): the same prompt sent to
`claude-sonnet-5` with the same system prompt gave PASS once on the
one-word prompt. Asked for a reason, it gave PASS twice and FAIL once. The
FAIL reason misread the reply: it said the parts that hold up appear only at
the end, though the first sentence names them. Grader 01's criterion is
borderline for this judge, and the reply meets it as written.

Change made after this run: grader 01 now asks for a first sentence that
names at least one thing that already works and at least one problem that
must be fixed, and tells the judge to read only that sentence. A new control
reply, `05-verdict-problems-only`, opens with the problems alone and names
what works only at the end. It must fail grader 01, so the rewording cannot
pass everything unnoticed.

**Observed in the T026 pilot (C2, 2026-12-07).** The account runs on a
Claude Pro subscription. The pilot hit the plan's five-hour usage limit
partway through `explaining` (rules variant): every later run ended at once
with "You've hit your 5-hour limit", cost nothing and was not graded. The
wrapper wrote those runs as records and exited 0; the seven records that
measured nothing were removed, and their ledger entries are marked
`failed`. Since then, a non-zero runner exit other than 2 writes no batch
and stops the command with exit 7 (contracts/cli.md).

What the measured runs cost, API-equivalent (each run's `costUsd`, which
includes the judge):

| Skill, variant | Runs | Total | Judge | Agent |
|---|---|---|---|---|
| docs-architect, norules | 2 | 7.26 | 7.05 | 0.21 |
| docs-architect, rules | 2 | 7.07 | 6.79 | 0.28 |
| explaining, norules | 4 | 2.46 | 2.23 | 0.23 |

- The judge is 94% of the cost. `claude-opus-5` costs about USD 0.03 a call
  on a `last_message` grader and about USD 0.20 on a `focus: trace` grader.
- All six docs-architect graders read the trace, so each docs-architect run
  costs about USD 3.5 in judge calls against USD 0.1 for the agent.
- Until the pilot, the wrapper counted the judge twice (it added
  `judgeCostUsd` to a `costUsd` that already holds it). The ledger was
  corrected; one calibration run's cost (USD 0.99) is an estimate, because
  its split was not printed.
