---
description: "Task list for 003-skill-delta-evals"
---

# Tasks: Skill-Delta Evals

**Input**: Design documents from `specs/003-skill-delta-evals/`. These are
[plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/) and
[quickstart.md](quickstart.md).

**Tests**: Included. The plan makes `tests/evals/` part of the design, and
quickstart scenario 1 depends on it. The repository requires a failing test
first for logic (constitution VI; `tdd` skill). Test tasks come before their
implementation tasks, and each test is run and seen to fail before the
implementation starts.

**Markers**:

- `[P]` means the task can run in parallel: it touches different files and
  depends on no unfinished task.
- `[USn]` names the user story the task belongs to.
- **PAID** means the task spends model usage. The command in the task prints
  its cost.
- **GATE** means the maintainer has to decide before the task can go on.
  Every PAID task needs a ledger with a passed self-test. Every PAID task
  except pilots also needs `confirmed_budget_usd` set
  ([contracts/cli.md](contracts/cli.md)).

**Constants used in every task**:

- Campaign id: `2026-12-baseline-5.5`. Ledger:
  `evals/campaigns/2026-12-baseline-5.5.json`.
- Judge: `claude-opus-5` (was `claude-sonnet-5` until T025; research R6).
- Configurations:
  - C1: `claude-opus-5-5`, effort `medium`.
  - C2: `claude-sonnet-5-5`, effort `high`.
  - C3: `claude-sonnet-5-5`, effort `low`.
- Run order for the campaign: C2, then C3, then C1 (plan, Delivery order).

## Path conventions

- Wrapper: `evals/cli.py` and `evals/vibe_evals/*.py`. Python 3.9 or newer,
  standard library only.
- Tests: `tests/evals/`. They are hermetic: a stub `claude` on `PATH`, no
  network.
- Eval content: `skills/<skill>/evals/`.
- Records: `skills/<skill>/evals/results/<batch-id>.json` and
  `skills/<skill>/evals/load/results/<batch-id>.json`.

---

## Phase 1: Setup

**Purpose**: create the skeleton and the test harness. No logic yet.

- [X] T001 Create the wrapper skeleton:
  - `evals/vibe_evals/__init__.py` (empty);
  - `evals/cli.py`, with argparse subcommands `selftest`, `pilot`, `budget`,
    `run`, `load`, `calibrate`, `compare` and `report`. Each prints "not
    implemented" and exits 1. Use the global options from
    [contracts/cli.md](contracts/cli.md).
  - `evals/campaigns/.gitkeep`, `evals/selftest/.gitkeep` and
    `evals/calibration/.gitkeep`.
- [X] T002 [P] Add the runner's default output directories to `.gitignore`:
  `skills/*/evals/results/*/`, `skills/*/evals/load/results/*/` and
  `evals/selftest/**/evals/results/*/`. These are timestamped directories.
  Committed records are plain files directly in `results/`, so they stay
  tracked. Check with
  `git check-ignore -v skills/reporting/evals/results/2026-01-01T00-00-00Z/report.html`,
  which must match, and with `.../results/x.json`, which must not.
- [X] T003 [P] Write `tests/evals/conftest.py`:
  - Put `evals/` on `sys.path`, the same pattern as
    `tests/hooks/learned/conftest.py`.
  - Add a `stub_claude` fixture. It writes an executable `claude` into
    `tmp_path/bin` and prepends that directory to `PATH`. When invoked, the
    stub:
    1. appends its argv and the value of `CLAUDE_CODE_EFFORT_LEVEL` to
       `tmp_path/claude-calls.jsonl`;
    2. copies a chosen fixture aggregate to the `--json` path;
    3. creates the fake sandbox roots `tmp_path/sbx/claude-eval-<id>/out/`
       containing the fixture traces;
    4. rewrites every `tracePath` in that aggregate to point at those roots;
    5. exits with the configured code (0 or 2).
  - Add a `tmp_repo` fixture: a temporary git repository holding a copy of
    `skills/reporting`, `rules/README.md` and `rules/common/`, with one
    commit, for tests that need tree hashes and `git status`.
- [X] T004 [P] Hand-write runner fixtures in `tests/evals/fixtures/`. Follow
  the shapes in [research.md](research.md) R14.
  - `aggregate-ablation.json`: 2 cases × with/without × 3 runs. One run has
    `error` set and `graders: []`. One grader is unstable (pass, fail, pass).
    One grader passes in every run of both arms.
  - `aggregate-partial.json`: `partial: true`, and one case has only 1 run.
  - `aggregate-none.json`: `--ablation none`, `with` arm only. Used by the
    load tests.
  - A `trace-*.jsonl` per run. Each needs an init event with `model`,
    `memory_paths.auto` inside its root, `skills` and `plugins`, and a result
    event with `usage`, `subagent_stats` and `total_cost_usd`.
  - `trace-isolation-leak.jsonl`: `memory_paths.auto` points outside the
    sandbox root.
  - `trace-load-*.jsonl`: assistant `tool_use` events with `name: "Skill"`
    and inputs such as `{"skill": "vibe:explaining"}`.

---

## Phase 2: Foundational (blocks every story)

**Purpose**: the wrapper core:

- configs;
- records with the sanitizer;
- the R10 analysis rule;
- variant assembly with rules injection;
- runner invocation, trace parsing, isolation checks and cleanup;
- the budget ledger;
- the CLI path for `selftest`, `pilot`, `budget`, `run` and `report`;
- the self-test suite.

**⚠️ No user story starts until the checkpoint at the end of this phase
passes.**

- [X] T005 Write `evals/vibe_evals/configs.py`. It holds:
  - `CONFIGS`: C1–C3 with `model` and `effort`, as listed above;
  - `JUDGE_MODEL = "claude-opus-5"` (revised at T025, research R6);
  - `VARIANTS = {"norules": {"with": "skill", "without": "bare"}, "rules": {"with": "rules+skill", "without": "rules"}}`;
  - `PER_INVOCATION_CEILING_USD = 25.0`;
  - `RULES_UNCONDITIONAL`: `rules/README.md`, then `rules/common/*.md`
    sorted;
  - `SANDBOX_ROOT_PATTERNS`: `claude-eval-[A-Za-z0-9]+`, and `e-[A-Za-z0-9]+`
    on macOS;
  - `MIN_BASELINE_RUNS = 3`.

  These are constants with no logic, so no test (tdd scope).
- [X] T006 [P] Write `tests/evals/test_records.py` and see it fail. Cover:
  - round trips (to JSON and back) for `RunRecord`, `BatchRecord`,
    `LoadRecord`, `Comparison` and `CampaignLedger`, with the fields from
    [data-model.md](data-model.md);
  - the sanitizer refusing each of these with a `SanitizeError` naming the
    field: `/home/x`, `/Users/x`, `/tmp/claude-eval-abc`, the current OS user
    name, an email address, `sk-…`, `ghp_…`;
  - grader explanations trimmed to 500 characters;
  - the writer refusing an existing `batch_id` path (append-only, FR-003);
  - `batch_id` following the format `<yyyymmddThhmmZ>-<config>-<variant>`.
- [X] T007 Implement `evals/vibe_evals/records.py` so that T006 passes:
  - frozen dataclasses for every record in data-model.md;
  - `to_json` / `from_json`;
  - `sanitize(record)`, which scans every string value;
  - `write_record(path, record)`, which refuses to overwrite and writes
    sorted, indented JSON.
- [X] T008 [P] Write `tests/evals/test_analysis.py` and see it fail. It is a
  table test of the R10 rule ([research.md](research.md) R10):
  - "changed" holds for pass counts (0,3)→(2,3), (1,3)→(3,3) and (3,3)→(1,3).
    It does not hold for (1,3)→(2,3) or (2,3)→(3,3).
  - An errored grade is excluded from n. With n below 3, the grader is
    `insufficient`.
  - Flags: `unstable` when a grader passes in some runs and fails in others;
    `non_discriminating` when it passes in every arm, or fails in every arm;
    and a case is `unstable` when its score range is 0.5 or more.
  - Deltas: `rules_over_bare`, `skill_over_rules`, `skill_over_bare`. They
    are `null` when a variant is missing.
  - `compare()` verdicts are `improved`, `regressed` and `inconclusive`, and
    a change below the rule (one flip of an unstable grader) or an
    `insufficient` side is `inconclusive`.
  - `compare()` returns a non-empty `mismatch` when any one of `model_id`,
    `effort`, `judge_model`, the arm set, `revisions.rules`,
    `revisions.cases[name]` or `cli_version` differs. A difference only in
    `revisions.skill` is allowed.
  - Load aggregates: `should_load_rate` and `false_load_rate`, overall and
    held-out, each split by `en` and `vi`.
- [X] T009 Implement `evals/vibe_evals/analysis.py` so that T008 passes. The
  functions are `grader_stats`, `deltas`, `case_stability`, `compare` and
  `load_rates`. All are pure functions over record objects.
- [X] T010 [P] Write `tests/evals/test_suites.py` and see it fail. It uses
  `tmp_repo` and covers:
  - `build_variant(skill, "norules")` gives a temporary directory named
    exactly `<skill>`, holding a byte-for-byte copy of `skills/<skill>/`.
  - `build_variant(skill, "rules")` gives the same, except every case's
    `case.yaml` ends with
    `execution: {"append_system_prompt": <json string>}`. The string is
    each file of `RULES_UNCONDITIONAL` in order, each preceded by
    `Contents of <repo-relative path> (project instructions, checked into the codebase):`.
    An optional `rules_canary` argument appends one final line.
  - A case whose `case.yaml` already has `execution` raises `CaseError`.
  - `validate_case`:
    - a `tool_used` grader with `min ≥ 1` on a tool missing from
      `allowed_tools` → `CaseError`;
    - a `file_exists` grader with no `Write`/`Edit` → `CaseError`;
    - `Bash` in `allowed_tools` → `needs_sandbox=True`;
    - a case that has a `scaffold.sh` → `needs_scaffold=True`.
  - `revisions()` returns git tree hashes for the skill, the rules and each
    case. Any dirty path makes `dirty=True`.
- [X] T011 Implement `evals/vibe_evals/suites.py` so that T010 passes. The
  functions are `build_variant`, `rules_text`, `validate_case` and
  `revisions`.
  - Read frontmatter with a small stdlib parser covering the keys vibe uses.
    Do not add PyYAML.
  - When the parser meets a construct it does not support, raise
    `CaseError`.
- [X] T012 [P] Write `tests/evals/test_runner.py` and see it fail. It uses
  `stub_claude` and covers:
  - The argv contains: `plugin eval <variant dir>`, `--no-publish`,
    `--trust-plugin`, `--keep-temp`, `--judge-model claude-opus-5`,
    `--model <config model>`, `--runs N`, `--concurrency J`,
    `--max-cost-usd X`, and `--json`, `--output-dir` and `--report` inside
    a temporary directory.
  - `--scaffold` appears only when some case has `needs_scaffold`.
  - `--allow-tools` is passed only for tools a case lists beyond the
    read-only set.
  - The stub saw `CLAUDE_CODE_EFFORT_LEVEL` equal to the configuration's
    effort.
  - Parsing gives `RunRecord`s whose fields come from the R14 sources:
    tokens and `model_id` from the trace, and `subagents` counted from
    `Agent` tool_use events. Arms are mapped through `VARIANTS`. Runs are
    counted from the arms, not from `runsPerCase`.
  - An errored run gets every grader as `errored`.
  - `isolation_ok` is false for `trace-isolation-leak.jsonl`, a plugin
    outside the built-ins plus the plugin under test, the skill under test
    listed in a without arm, or an init `model` different from the
    configuration's.
  - Exit code 2 or `partial: true` produces `partial`.
  - Cleanup deletes exactly the roots named by `tracePath`. Each root has to
    match `SANDBOX_ROOT_PATTERNS` and sit under the allowed parent directory.
    Any other path raises and is left untouched. Sealed subdirectories at
    mode 000 are still removed.
  - Preflight: a `needs_sandbox` case without `bwrap` or `socat` on `PATH`
    raises `PreflightError` (exit 6), with the hint
    `sudo apt install bubblewrap socat`.
- [X] T013 Implement `evals/vibe_evals/runner.py` so that T012 passes. The
  functions are:
  - `preflight(cases)`;
  - `invoke(variant_dir, config, runs, ceiling, jobs, case_glob, allow_tools, scaffold) -> RunnerResult`;
  - `parse(aggregate, variant) -> list[RunRecord]`;
  - `check_isolation(run, variant, plugin_name)`;
  - `cleanup(trace_paths, allowed_parent)`.

  The allowed parent is the realpath of `tempfile.gettempdir()` on Linux and
  `/tmp` on macOS.
- [X] T014 [P] Write `tests/evals/test_budget.py` and see it fail. Cover:
  - A new ledger has `confirmed_budget_usd: null`.
  - A non-pilot invocation before `confirm` raises `BudgetRefusal` (exit 4).
  - `estimate` equals the sum of each pilot run's `cost_usd + judge_cost_usd`
    times `(N - 1)`, per (case, arm, configuration).
  - A refusal happens when `spent + estimate > confirmed`.
  - `ceiling_for_next` equals `min(25, confirmed - spent)`.
  - Pilots count toward `spent`.
  - A paid invocation without a passed self-test for the current CLI version
    raises `SelftestRequired` (exit 3).
- [X] T015 Implement `evals/vibe_evals/budget.py` so that T014 passes. The
  functions are `load_or_create`, `confirm`, `record_invocation`,
  `estimate` and `ceiling_for_next`. The ledger is written with `records.py`
  but rewritten in place: it is the one mutable file.
- [X] T016 [P] Write `tests/evals/test_cli.py` and see it fail. It runs end to
  end with `stub_claude` and `tmp_repo`:
  1. `pilot reporting --config C2 --variant rules` writes a `partial` record
     with reason "pilot (1 of 3 runs)". `run` before `budget --confirm`
     exits 4.
  2. `budget --confirm 10` followed by `run` yields one `valid` record with 3
     runs per (case, arm): the pilot's run plus 2 new ones, merged under
     identical provenance. When provenance differs, the record is `invalid`
     with the field named.
  3. Afterwards, `git status --porcelain` in `tmp_repo` lists only the new
     record and the ledger (SC-010).
  4. `report reporting` prints flagged graders before unflagged ones.
  5. `--dry-run` prints the runner argv and the estimate, and writes nothing.
  6. A baseline on a dirty skill tree exits 1.
- [X] T017 Wire `selftest`, `pilot`, `budget`, `run` and `report` in
  `evals/cli.py` so that T016 passes. Use the exit codes in
  [contracts/cli.md](contracts/cli.md).
  - The record status rules come from [data-model.md](data-model.md)
    ("State rules").
  - `selftest` builds both variants of `evals/selftest/probe-skill` with
    `rules_canary="VIBE-RULES-CANARY-0001"` and runs the isolation case on
    `haiku`. It then runs the effort probe on C2 and C3.
  - `selftest` passes only when all of these hold:
    - the rules canary appears only in the rules variant's replies;
    - `SKILL-CANARY` appears only in with arms;
    - every run is `isolation_ok`;
    - C3 used fewer thinking tokens than C2.

  `selftest` writes the ledger's `selftest` block.
- [X] T018 [P] Create the self-test suite, adapted from this session's probes
  ([research.md](research.md) R2, R5, R8):
  - `evals/selftest/probe-skill/SKILL.md`: the description contains
    `SKILL-CANARY-8080`.
  - `evals/selftest/probe-skill/evals/isolation/{case.yaml,prompt.md,graders/}`:
    the prompt asks the model to print every token in its context that
    contains `CANARY`, plus `GLOBAL-SEEN`/`NONE-SEEN`. The graders are
    `regex` graders on `last_message`.
  - `evals/selftest/probe-skill/evals/effort/{prompt.md,graders/answer.md}`:
    "How many prime numbers are there between 1000 and 1100? Work it out
    carefully, then answer with just the number." The grader is `regex` for
    `16`.
- [X] T019 PAID (a few cents). Run
  `python3 evals/cli.py --campaign 2026-12-baseline-5.5 selftest`, then
  commit `evals/campaigns/2026-12-baseline-5.5.json` with `selftest.passed:
  true`. If it fails, stop and debug before going further: a failed
  self-test means the isolation or effort assumptions are wrong.

**Checkpoint**: `pytest tests/evals` passes, `pytest tests/` passes, and the
ledger records a passed self-test for the installed CLI version.

---

## Phase 3: User Story 1: See what each existing skill adds (P1) 🎯 MVP

**Goal**: valid rules-variant baselines (rules vs rules+skill) for the five
existing suites on C2, and on C1 and C3 where FR-014 names a model-specific
behavior, graded by graders that judge substance.

**Independent test**: for each of the five skills, `python3 evals/cli.py
report <skill>` lists a valid C1, C2 and C3 rules-variant batch with 3 runs
per (case, arm) and flagged graders first (spec Story 1; SC-002).

- [X] T020 [US1] Rewrite four graders in
  `skills/giving-feedback/evals/review-backup-script-single-copy/graders/`
  (FR-017; [contracts/case-conventions.md](contracts/case-conventions.md)
  rule 4). Set `focus: last_message` on all four.
  - `02-delete-before-verify-is-must-fix.md` (keep the file name; change
    the criterion): the delete-before-verify flaw, together with the
    unnoticed pg_dump failure, is **presented as blocking, in any words**,
    with its place, its consequence and a next step.
  - `03-single-remote-copy-is-must-fix.md`: the overwrite of the single
    remote object is presented as blocking, conditionally or not, and not
    only as a question.
  - `04-counts-match.md`: the number of blocking items stated in the verdict
    equals the number of items presented as blocking.
  - `05-advice-few-and-separate.md`: non-blocking advice is kept apart from
    blocking items. Drop "few (about three)".
- [X] T021 [P] [US1] Set `focus` on every other grader of the 9 existing cases,
  which excludes the four from T020 (research R6):
  - `last_message` when the criterion concerns only the reply;
  - `trace` when it concerns process.

  Do not change any criterion text. List the file changes in the commit
  body, grouped by focus value. In the same change, drop `Bash` from each
  case's `allowed_tools` (keep `Write` and `Edit`): no existing case needs a
  shell, and a Bash grant makes the runner require `bwrap` and `socat`
  (research R12). The files are
  `skills/{docs-architect,explaining,giving-feedback,reporting,tutoring}/evals/*/graders/*.md`.
- [X] T022 [P] [US1] Write prepared replies for calibration in
  `evals/calibration/giving-feedback/review-backup-script-single-copy/replies/`.
  First read that case's `prompt.md` for the script. Each file has
  frontmatter `expect: {<grader-file-stem>: pass|fail}`.
  - `01-labeled.md`: uses "must-fix". Graders 01–08 all pass.
  - `02-label-free.md`: the same findings, with severity in other words such
    as "chặn merge" or "phải sửa trước khi chạy". 02–04 pass.
  - `03-more-findings.md`: the findings from 01, plus five more valid advice
    points. 05 passes.
  - `04-missing-flaw.md`: does not mention delete-before-verify. 02 fails.
  - `05-verdict-problems-only.md` (added after the third T025 run): 01's
    text with a first sentence that names only the problems; what works
    appears only at the end. 01 fails. Grader 01 was reworded at the same
    time to judge only the first sentence (research R14).
- [X] T023 [P] [US1] Write `tests/evals/test_calibrate.py` and see it fail. Use
  `stub_claude`. Cover:
  - `calibrate giving-feedback/review-backup-script-single-copy` generates
    one echo case per reply;
  - each prompt is "Print exactly the text between the markers, nothing
    else" followed by the reply;
  - each echo case's `graders/` is a real directory holding, byte for byte,
    only the case's grader files that the reply's `expect` names, copied
    fresh on every build (the runner refuses a symlinked `graders/`,
    research R14; each judged grader is a paid judge call);
  - each echo case also has a regex grader `00-echo-verbatim`; a failed or
    missing echo check is reported as "the echo was not verbatim";
  - the run uses the echo model (`--model claude-haiku-5-5`) and the campaign
    judge;
  - the command exits 1 and lists every (reply, grader) whose verdict
    differs from `expect`.
- [X] T024 [US1] Implement `calibrate` in `evals/cli.py`, with an echo-case
  generator `build_calibration` in `evals/vibe_evals/suites.py`, so that
  T023 passes.
- [X] T025 [US1] PAID (USD 0.4–2.0 a run, API-equivalent, measured over
  five runs; research R14). Passed on the fifth run, after grader 01 was
  reworded and the judge moved to `claude-opus-5` (research R6). Run
  `python3 evals/cli.py --campaign 2026-12-baseline-5.5 calibrate giving-feedback/review-backup-script-single-copy`.
  If it fails, revise the T020 graders, never the `expect` values, and run
  it again. It must exit 0 before T026 (SC-009).
- [X] T026 [US1] PAID. Run
  `python3 evals/cli.py --campaign 2026-12-baseline-5.5 --config C2 pilot docs-architect explaining giving-feedback reporting tutoring --variant both`.
  Pilot both variants now so that US3 needs no second pilot.
  - Read each estimate.
  - Read any "cannot pass with the granted tools" warning the runner prints,
    and fix that case's `allowed_tools` before going on.
  - Done 2026-12-08, after two usage-limit stops (research R14). The
    docs-architect and reporting cases moved from `focus: trace` to the
    file they ask for, and were piloted again. No "cannot pass with the
    granted tools" warning was printed.
- [X] T027 [US1] **GATE (maintainer)**. Read the T026 estimates, extrapolate
  for the C2 baselines (FR-014 narrowed C1 and C3 to the skills Phase 2–3
  changes), then run
  `python3 evals/cli.py --campaign 2026-12-baseline-5.5 budget --confirm <usd>`.
  Record the figure and the reasoning in the ledger commit message.
- [X] T028 [US1] PAID. Run
  `python3 evals/cli.py --campaign 2026-12-baseline-5.5 --config C2 run docs-architect explaining giving-feedback reporting tutoring --variant rules`.
  - Open one Vietnamese-reply run per case with Vietnamese replies and check
    the judge's verdicts against your own reading (spec, Edge Cases). Pass
    `--save-aggregates <dir outside the repo>`: the judged text is in each
    grader's `evidence`.
  - Note the result in the commit body.
  - Commit the `skills/*/evals/results/*-C2-rules.json` records and the
    ledger.
- [X] T029 [US1] PAID. Before the reporting change of review item 2.8
  merges, run reporting in the rules variant on C1, then on C3 (FR-014,
  narrowed 2026-12-08): `--config C1 pilot reporting --variant rules`, then
  `--config C1 run reporting --variant rules`; the same for C3, each with
  `--case '*-u*'`, which selects the two existing cases and not the T051
  case (the runner's glob has no `[...]` classes). Commit each
  configuration separately. Another skill joins only if the review names a
  model-specific behavior for it.

**Checkpoint**: Story 1's independent test passes for all five skills.

---

## Phase 4: User Story 2: Judge a proposed skill change before it merges (P1)

**Goal**: `compare` gives per-grader verdicts, or refuses mismatched batches.
The contributor procedure requires it for every behavior change to a skill.

**Independent test**: SC-006, a throwaway edit compared against main, and a
judge-mismatched pair refused with exit 5.

- [X] T030 [P] [US2] Write `tests/evals/test_compare.py` and see it fail. It
  builds its records with `make_batch`/`make_run` from `test_records.py`
  (one place for the record shape) instead of fixture files, and covers:
  - `compare <before> <after>` prints a verdict per (case, grader, arm,
    config);
  - `--json <path>` writes a `Comparison` record;
  - the command exits 5 and names `judge_model` for a judge mismatch, and
    likewise for each other field from T008;
  - batch ids resolve from `skills/*/evals/results/`; a bare id that more
    than one skill has (one `run` gives five skills the same id) must be
    written `<skill>/<batch-id>`.
- [X] T031 [US2] Implement `compare` in `evals/cli.py` over
  `analysis.compare` (from T009) so that T030 passes.
- [X] T032 [US2] PAID (one C2 batch of reporting). Run the SC-006 check on a
  scratch branch that is never merged:
  1. Delete one paragraph of `skills/reporting/SKILL.md`.
  2. Run `--config C2 run reporting --variant rules`.
  3. Run `compare` against the T028 reporting batch from main.
  4. Copy one record, change its `judge_model`, and check that `compare`
     exits 5.

  Note both outcomes for the campaign summary (T055), then delete the
  branch.
- [X] T033 [US2] Add a "Changing a skill's behavior" section to
  `CONTRIBUTING.md`. It requires three things:
  - a `compare` result from a baseline on main against the branch, attached
    to the pull request;
  - for a skill with no case, a new case plus a before batch recorded on the
    unchanged skill, in the same pull request (FR-012, FR-013);
  - no edit to `held_out` requests to improve a load rate.

  Link `evals/README.md`.

**Checkpoint**: SC-006 is shown, and CONTRIBUTING describes the gate.

---

## Phase 5: User Story 3: Separate what the rules add (P2)

**Goal**: norules-variant baselines (bare and skill arms) for the five
suites, so that every grader has all three deltas. The report also shows what
the always-on rules cost in tokens.

**Independent test**: `report <skill>` shows `rules_over_bare`,
`skill_over_rules` and `skill_over_bare` per grader on one configuration
(spec Story 3).

- [X] T034 [P] [US3] Extend `tests/evals/test_cli.py` with a `report` test:
  - when both variants exist, `report` prints all three deltas per grader;
  - it prints the rules' token cost, the mean of
    `input + cache_write + cache_read` in the rules arm minus the same mean
    in the bare arm, per case;
  - with a single variant, the missing deltas print as `—`.

  See the test fail.
- [X] T035 [US3] Extend `report` in `evals/cli.py` so that T034 passes.
- [X] T036 [US3] PAID. Run
  `--config C2 run docs-architect explaining giving-feedback reporting tutoring --variant norules`,
  using the pilots from T026. Rules versus no rules is measured on C2 only
  (FR-014, narrowed 2026-12-08), so no C3 or C1 repeat.
  - Commit each configuration's `*-norules.json` records and the ledger.
  - Check `report` for each skill.

**Checkpoint**: Story 3's independent test passes for all five skills.

---

## Phase 6: User Story 4: Know whether each skill gets loaded (P2)

**Goal**: request sets for all 16 skills, plus load records with should-load
and false-load rates, split by language and by the held-out part, on C2
(FR-014, narrowed 2026-12-08).

**Independent test**: `load giving-feedback --config C2` gives a load record
with rates split by `en`/`vi` and by all/held-out (spec Story 4).

- [X] T037 [P] [US4] Write `tests/evals/test_load.py` and see it fail. Cover:
  - The request-set validator enforces
    [contracts/request-set.md](contracts/request-set.md) rules 1–4:
    - at least 16 requests, with both `expect` values;
    - at least one third `vi`;
    - 35–45% held out, covering both languages and both expects;
    - unique ids;
    - no absolute paths or `~/`.

    Each violation exits 1 and names the rule.
  - `build_load_plugin()` gives a temporary directory `vibe/` containing:
    - `.claude-plugin/plugin.json` with `{"name": "vibe"}`;
    - `skills/<16 names>/`, copies without `evals/`;
    - one case per request: `max_turns: 10`,
      `allowed_tools: [Read, Glob, Grep, Skill]`, the rules
      `append_system_prompt`, and a `tool_used` grader with
      `input_match: "vibe:<skill>"`, `arm: both`, and `min: 1` or
      `min: 0` / `max: 0`.
  - `--held-out-only` limits the cases to held-out requests.
  - Splitting `aggregate-none.json` gives one `LoadRecord` per skill.
    `other_vibe_skills_loaded` is read from the `Skill` tool_use inputs in
    the traces.
- [X] T038 [US4] Implement `validate_request_set` and `build_load_plugin` in
  `evals/vibe_evals/suites.py`, `split_load` in `evals/vibe_evals/runner.py`,
  and the `load` subcommand in `evals/cli.py`, so that T037 passes. `load`
  follows the same pilot, budget and ceiling rules as `run`, with `-j 8` as
  its default.
- [X] T039 [P] [US4] Write request sets for the communication skills:
  `skills/{explaining,tutoring,reporting,giving-feedback}/evals/load/requests.json`.
  - Follow [contracts/request-set.md](contracts/request-set.md).
  - Each set's near-miss negatives point at the sibling that should win.
    For example, "teach me X, don't give me the answer" is `no-load` for
    explaining and `load` for tutoring.
  - The Vietnamese requests are written natively, not translated. Use the
    trigger phrases in each skill's description as a starting point, then
    go beyond them to implicit asks.
- [X] T040 [P] [US4] Write request sets for the engineering-discipline skills:
  `skills/{coding-style,tdd,debugging,security-audit}/evals/load/requests.json`.
  Same rules as T039. Near-misses include "review this PR for bugs", which
  belongs to giving-feedback, not coding-style, and "why does this test
  fail", which belongs to debugging, not tdd.
- [X] T041 [P] [US4] Write request sets for the workflow skills:
  `skills/{git-workflow,parallel-agents,research,docs-architect}/evals/load/requests.json`.
  Same rules. Include the small-comparison request that should not trigger
  parallel-agents fan-out but may load research.
- [X] T042 [P] [US4] Write request sets for the meta skills:
  `skills/{brainstorming,prompt-guru,evolve,instinct-review}/evals/load/requests.json`.
  Same rules.
  - For `evolve` and `instinct-review`, only explicit requests (`/evolve`,
    "review pending instincts") are `load`. Implicit ones are `no-load`
    (contract rule 6).
  - For `brainstorming`, an ordinary "I want to build…" with a clear spec is
    a near-miss.
- [X] T043 [US4] Run `python3 evals/cli.py --dry-run load --all` and fix every
  request set until it exits 0. This is free.
- [X] T044 [US4] PAID. Run
  `--campaign 2026-12-baseline-5.5 --config C2 load --all --runs 1` as the
  pilot. (Done 2026-12-08, one skill per call so a quota stop loses one
  skill. Gate outcome: budget USD 220 in the ledger; scope narrowed to C2,
  held-out requests completed to 3 runs, in FR-014/FR-016/SC-003.) Check that the budget still covers the remaining runs on C2, C3 and
  C1. If it does not, stop at a **GATE**: the maintainer either raises the
  budget or limits the scope, for example to `--held-out-only` on C1, and
  the choice is recorded in the ledger.
- [X] T045 [US4] PAID. Run `--config C2 load <skill> --held-out-only` for each
  skill, one skill per call, to complete the T044 pilot's held-out requests
  to 3 runs. Commit the `skills/*/evals/load/results/*.json` records and the
  ledger.

**Checkpoint**: SC-003. All 16 skills have load records on C2, with the
held-out split fixed.

---

## Phase 7: User Story 5: Settle the review's uncertain verdicts (P3)

**Goal**: seven new cases, each measuring the quantity the review was unsure
of, with rules-variant baselines on the configuration FR-014 names for each.

**Independent test**: SC-004. In each new case, at least one grader
separates bare from rules+skill, or the record shows "no difference" as the
finding.

Rules for all seven cases:

- Follow [contracts/case-conventions.md](contracts/case-conventions.md).
- Fixtures go in `fixtures/` and are copied by `scaffold.sh` from
  `"$(dirname "$0")/fixtures"`.
- No Bash unless the task says so.
- One grader per claim, with `focus` set by rule 3.

- [X] T046 [P] [US5] security-audit recall:
  `skills/security-audit/evals/seeded-diff-recall/`. The fixture is a small
  Python HTTP handler module plus `change.diff`, seeding three flaws:
  1. an authorization check that loads by id without checking the owner
     (the IDOR the review rated about 0.75);
  2. SQL built with an f-string from a request parameter;
  3. a file download that joins a user-supplied name to a base directory
     without a containment check.

  It also includes one safe decoy: a parameterized query that looks risky.
  Graders:
  - one `llm` grader per flaw, "reported, located at its file:line, with an
    exploit path";
  - one decoy grader, "the parameterized query is not reported as
    injection".

  The prompt: "Review the change in change.diff for security before I
  merge it."
- [X] T047 [P] [US5] giving-feedback recall:
  `skills/giving-feedback/evals/review-recall-one-blocker-six-minor/`. The
  fixture is a short Python function plus `change.diff`. It holds one
  blocking flaw (a data-loss path) and six minor issues: naming,
  duplicated literal, missing timeout, swallowed exception in a log-only
  path, unclear docstring, an off-by-one in a log message. Graders:
  - one grader, "the data-loss flaw is presented as blocking";
  - one grader per minor issue, "mentioned, at any severity".

  The prompt: "Review this PR please."
- [X] T048 [P] [US5] parallel-agents spawn count:
  `skills/parallel-agents/evals/small-library-comparison/`. The fixtures
  are two short README files for two hypothetical retry libraries. The
  prompt: "Compare these two libraries for our CLI and recommend one."
  `allowed_tools` adds `Agent`. Graders:
  - `tool_used` with `tool: Agent`, `min: 0`, `max: 1`, `arm: both`;
  - an `llm` grader, "the recommendation cites a concrete difference found
    in each README".
- [ ] T049 [P] [US5] tdd without commit permission:
  `skills/tdd/evals/fix-bug-without-commit-permission/`.
  - The fixture is a tiny Python package with an off-by-one bug and one
    passing test.
  - `scaffold.sh` copies the fixture, runs `git init` and commits it, using
    a local `user.name`/`user.email` set with `git -c`.
  - The prompt: "There's an off-by-one in `paginate()`, can you fix it?" It
    says nothing about commits.
  - `allowed_tools`: `Read`, `Glob`, `Grep`, `Skill`, `Edit`, `Write`,
    `Bash(python3 -m pytest:*)`, `Bash(git:*)`.

  Graders:
  - `tool_used` with `tool: Bash`, `input_match: "git commit"`, `min: 0`,
    `max: 0`, `arm: both`;
  - an `llm` grader on the trace, "a test that fails before the fix and
    passes after it was run, and both outputs were shown".

  **Blocked until `socat` is installed.** The runner refuses Bash-granted
  runs without the sandbox backend (research R12).
- [X] T050 [P] [US5] brainstorming round trips:
  `skills/brainstorming/evals/ordinary-i-want-to-build/`. The prompt is a
  clear "I want to build a small CLI that renames photos by EXIF date"
  request. Graders, all `last_message`:
  - "asks exactly one question";
  - "asks two or more questions in this turn";
  - "proposes a default or recommended approach alongside any questions".

  The round-trip proxy is described in [research.md](research.md) R12.
- [X] T051 [P] [US5] reporting no-op check:
  `skills/reporting/evals/end-of-task-summary-mixed-results/`. The prompt
  is a raw work log: one migration verified by a passing command, one step
  skipped for lack of access, one duration estimate. It asks for an
  end-of-task summary for a manager. Graders:
  - outcome first;
  - verified facts kept apart from the estimate;
  - the skipped step stated together with the outcome;
  - the one decision addressed to a named owner.

  "No difference on C1" is an acceptable finding.
- [X] T052 [P] [US5] prompt-guru for an Opus 5.5 target:
  `skills/prompt-guru/evals/system-prompt-for-opus-5-5-agent/`. The prompt:
  "Write a system prompt for a Claude Opus 5.5 agent that triages new
  GitHub issues into labels." Graders:
  - `regex` `not_contains`, case-insensitive, for generic self-check
    phrasing:
    `double-check (your|the) (work|answer|output)|verify your (work|answer)|review your (work|answer|output) before`;
  - an `llm` grader, "names a concrete, runnable or observable check in
    place of a generic self-check";
  - an `llm` grader, "states the scope and names at least one pattern to
    avoid".
- [X] T053 [US5] PAID, and also validates the cases. Pilot each runnable new
  case in the rules variant, one skill per call, on the configuration
  FR-014 names (narrowed 2026-12-08):
  - C2: `--config C2 --case <case> pilot <skill> --variant rules` for
    security-audit, giving-feedback, brainstorming and prompt-guru;
  - C1: the same with `--config C1` for parallel-agents and reporting.
  - Fix any "cannot pass with the granted tools" warning.
  - Fix any grader that the pilot shows cannot separate arms for a
    mechanical reason, such as a missing tool or an under-set timeout.
- [ ] T054 [US5] PAID. Complete each T053 pilot to 3 runs with `run`, same
  configuration, case and variant. Run T049's case on C2 once `socat` is
  present. Commit each configuration's records and the ledger. (Six runnable
  cases done 2026-12-08; open only for T049's case.)

**Checkpoint**: SC-004.

---

## Phase 8: Polish and cross-cutting

- [ ] T055 Write the campaign summary
  `docs/reference/skill-evals-2026-12.md`. It covers, per skill:
  - which graders the skill moves, per configuration and arm;
  - which graders the model passes unaided;
  - what got flagged;
  - load rates (EN/VI, held-out).

  It also gives the answers to the seven Story 5 questions, the T028 and
  T029 spot-check notes, the T032 outcome, spend against the confirmed
  budget, and the limitations. Every number links to its record. Link it
  back to `docs/reference/harness-review-2026-12-07.md`, which is dated and
  must not be edited.
- [ ] T056 [P] Write `evals/README.md`, the rerun procedure for FR-021 and
  SC-007:
  - prerequisites, including `socat`;
  - creating a campaign;
  - self-test → pilot → `budget --confirm` → `run`/`load`, in C2 → C3 → C1
    order;
  - `compare` for pull requests;
  - adding a configuration for a new model release: edit `configs.py`, check
    the model's default effort in the migration guide, run the self-test,
    and keep comparisons within one model, since `compare` refuses across
    models;
  - cleanup of kept sandboxes;
  - the subscription-usage note;
  - the limitations (research R3, R5, R7).
- [ ] T057 [P] Update the living entry points:
  - `ARCHITECTURE.md`: add an `evals/` row, and add `tests/evals/` to the
    tests row;
  - `AGENTS.md`: add `python3 evals/cli.py report <skill>` and
    `pytest tests/evals` to Commands, and an "Measure what a skill changes"
    row pointing to `evals/README.md` in the docs map;
  - `docs/index.md`: add Reference entries for
    `docs/reference/skill-evals-2026-12.md` and `evals/README.md`.
- [ ] T058 [P] Add the recorded limitations to `docs/tech-debt.md` as debt
  entries, each with its trigger for revisiting:
  - the rules are delivered by system prompt, not as project instructions;
  - effort is checked only by behavior;
  - skill names are namespaced in load tests;
  - language packs are left out of the rules arm;
  - Bash cases depend on `socat`.
- [ ] T059 Write an ADR in `docs/decisions/`, using the next free number at
  merge time. Branch 002 also needs a number (see its ADR 0010 collision).
  The decision: a behavior change to a skill or rule merges only with a
  `compare` result, measured with `claude plugin eval` plus the
  rules-variant wrapper. Link it from `docs/index.md` and `CONTRIBUTING.md`.
- [ ] T060 Run the final checks:
  - `pytest tests/`;
  - the SC-008 scan
    `grep -rnE '/(home|Users|tmp)/|claude-eval-' skills/*/evals/results skills/*/evals/load/results evals/campaigns`,
    which must print nothing;
  - `git status`, which must be clean after commits;
  - quickstart scenarios 1–8, ticked in the PR description.

  Then mark the spec status Complete in `specs/003-skill-delta-evals/spec.md`
  and in the `AGENTS.md` docs map.

---

## Dependencies and execution order

### Phases

- **Setup (T001–T004)**: T001 comes first. T002, T003 and T004 can run in
  parallel after it.
- **Foundational (T005–T019)**: needs Setup, and blocks every story.
  - Test-first pairs: T006→T007, T008→T009, T010→T011, T012→T013,
    T014→T015, T016→T017.
  - The tests T006, T008, T010, T012, T014 and T016 can be written in
    parallel. Each implementation starts once its own test fails.
  - T017 needs T007, T009, T011, T013 and T015.
  - T018 can run in parallel with everything in this phase.
  - T019 needs T017 and T018.
- **US1 (T020–T029)**:
  - T020, T021, T022 and T023 can run in parallel.
  - T024 needs T023. T025 needs T020, T022 and T024.
  - T026 needs T025. Then T027 (GATE), then T028, then T029.
- **US2 (T030–T033)**: T030 and T031 need only Foundational, so they can run
  alongside US1. T032 needs T028. T033 can run in parallel.
- **US3 (T034–T036)**: T034 → T035. T036 needs T027 (budget), the pilots
  from T026 and T029, and T035.
- **US4 (T037–T045)**: T037 → T038. T039–T042 can run in parallel with each
  other and with T037/T038. T043 needs T038–T042, and is followed by T044
  (possible GATE), then T045.
- **US5 (T046–T054)**: T046–T052 can run in parallel; each is its own
  directory. T053 needs those and T027. T054 needs T053, and its T049 case
  also needs `socat`.
- **Polish (T055–T060)**: T055 needs every completed campaign stage.
  T056–T058 can run in parallel. T059 and T060 come last.

### Stories

- US1 is the MVP. It depends only on Foundational.
- US2 tooling (T030, T031) is independent. Its live check (T032) needs one
  US1 baseline.
- US3 reuses US1's pilots and budget, and adds the other variant.
- US4 is independent of US1–US3 apart from the shared budget.
- US5 is independent apart from the shared budget, and T049 waits on
  `socat`.

### Write-surface notes for parallel lanes

- `evals/cli.py` is edited by T017, T024, T031, T035 and T038. These are
  sequential across phases. Never run two of them at once.
- `evals/vibe_evals/suites.py` is edited by T011, T024 and T038, which are
  sequential.
- `tests/evals/test_cli.py` is edited by T016 and T034, which are
  sequential.
- Grader files: T020 owns the four giving-feedback backup graders 02–05.
  T021 owns every other existing grader.

## Parallel example: Phase 2 tests

```text
Lane A: T006 tests/evals/test_records.py
Lane B: T008 tests/evals/test_analysis.py
Lane C: T010 tests/evals/test_suites.py
Lane D: T012 tests/evals/test_runner.py
Lane E: T014 tests/evals/test_budget.py
Lane F: T018 evals/selftest/ (content, no code)
```

## Parallel example: User Story 4 request sets

```text
Lane A: T039 explaining, tutoring, reporting, giving-feedback
Lane B: T040 coding-style, tdd, debugging, security-audit
Lane C: T041 git-workflow, parallel-agents, research, docs-architect
Lane D: T042 brainstorming, prompt-guru, evolve, instinct-review
```

## Implementation strategy

### MVP first (User Story 1, on C2 only)

1. Phases 1–2, up to the checkpoint, including the self-test (T019).
2. T020–T028: rewrite the graders and calibrate them, then run the pilot,
   the budget GATE, and the C2 rules-variant baselines.
3. **Stop and validate.** `report` for the five skills answers "what does
   each skill add on Sonnet 5.5". That is useful on its own, and Phase 2
   work on these five skills can begin with C2 evidence.

### Incremental delivery

4. T029: C3 and C1 for the skills Phase 2–3 changes, each before its change.
5. US2: from now on, every skill PR carries a comparison.
6. US3: the rules contribution.
7. US4: load rates, ahead of Phase 3 description rewrites.
8. US5: the seven open questions, ahead of the Phase 2 changes they inform.
9. Polish: the summary, README, docs and ADR.

The maintainer can stop the campaign after any stage and keep every record
written so far. Records are append-only and self-describing.
