# Implementation Plan: Skill-Delta Evals

**Branch**: `003-skill-delta-evals` | **Date**: 2026-12-07 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/003-skill-delta-evals/spec.md`

## Summary

We measure what each vibe skill adds on today's models by putting a thin,
stdlib-Python wrapper around Claude Code's built-in `claude plugin eval`. The
runner already reads vibe's case format, which was verified against the
binary's loader. It also runs a sandboxed with/without ablation and can stop
at a cost ceiling.

The wrapper adds what the runner lacks:

- **Rules variant.** It appends the always-on rules through
  `execution.append_system_prompt`. Running each suite with and without rules
  gives four arms (bare, skill, rules, rules+skill).
- **Effort per configuration**, set through the operator's environment.
- **Provenance and tokens**, read from the run traces.
- **Committed records**, sanitized and append-only.
- **Analysis and comparison**: the 2-of-3 decision rule, flags, and a
  before/after verdict that refuses mismatched batches.
- **Pilot-first budget gate** with a campaign ledger.
- **Self-test** that checks isolation and effort before any paid batch.

On top of the wrapper, the work is:

- rewriting the four label- and count-dependent giving-feedback graders;
- adding seven cases for the review's open questions;
- writing request sets for all 16 skills;
- recording the baselines.

The research behind each choice, with what was verified and what was inferred,
is in [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.9 or newer (3.12 on the dev machine),
standard library only. This matches `hooks/`.

**Primary Dependencies**: Claude Code 2.1.337 `claude plugin eval`, an
external CLI whose version is recorded per batch. For Bash-granted cases
only, the OS sandbox backend: `bwrap` (present) and `socat` (missing on the
dev machine).

**Storage**: committed JSON files:

- batch records in `skills/<skill>/evals/results/`;
- load records in `skills/<skill>/evals/load/results/`;
- ledgers in `evals/campaigns/`;
- request sets in `skills/<skill>/evals/load/requests.json`.

Runner output and traces stay in temporary directories and are deleted after
extraction.

**Testing**: pytest. `tests/evals/` is hermetic: a stub `claude` on `PATH`
replays recorded `aggregate-result.json` and `trace.jsonl` fixtures, sanitized
copies of this session's probes. Paid validation follows
[quickstart.md](quickstart.md).

**Target Platform**: the maintainer's Linux or macOS workstation. CI never
runs paid evals (FR-022).

**Project Type**: a developer CLI tool, plus eval content (cases, graders,
request sets).

**Performance Goals**: none for the tooling. Expected campaign wall time is
about 5 h for behavior runs at `-j 4` and about 1.5 h for load runs at `-j 8`
(research R11).

**Constraints**:

- Spending: an invocation never exceeds its `--max-cost-usd`, and the
  campaign never exceeds the confirmed budget.
- Privacy: no absolute paths or identities in committed files, and
  `--no-publish` always.
- The repository is never mutated outside record and ledger paths.
- No skill or rule content changes.

**Scale/Scope**:

| Item | Count |
|---|---|
| Skills | 16 |
| Behavior cases | 16 (9 existing + 7 new) |
| Model configurations | 3 |
| Arms | 4 |
| Runs per (case, arm, configuration) | at least 3 |
| Behavior runs per full campaign | ~576 |
| Load requests | ~256 |
| Load runs per full campaign | ~2,304 |

**Unknowns**: none open. Every Phase 0 question has a recorded decision in
research.md. Three points stay *inferred* and are checked again on every
campaign by the self-test or the pilot:

- that effort reaches the run (only a behavioral check is possible);
- that the Sonnet 5 judge handles Vietnamese well enough (the spec requires
  a human spot-check);
- the per-run cost of long behavior runs (the pilot measures it).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Assessment (pre-research) | Post-design |
|---|---|---|
| I. Canonical sources, generated targets | Cases and request sets are canonical and live with their skill. Temporary plugins and generated runner cases are build artifacts in temp directories, never committed. | ✅ R3, R7: generated per run, never patched |
| II. Explicit capability degradation | The runner cannot express a rules arm or effort, and it lists skills under a namespace. The degradations must be visible, not silent. | ✅ Every record carries `limitations[]`. Unsupported setups (Bash without a sandbox, a case that sets `execution`) fail with an exit code, not a silent fallback. |
| III. Human-approved learning | Not applicable: no instincts. | — |
| IV. Safe repository mutation | Runs execute in the runner's sandbox. The wrapper writes only records and ledgers, and deletes only sandbox roots its own batch reported. | ✅ R9 cleanup rule; SC-010 `git status` check in quickstart |
| V. Documentation ships with code | New top-level `evals/`, a new committed results convention, and a new contributor procedure. | ✅ Same change updates `evals/README.md` (procedure, FR-021), ARCHITECTURE.md, AGENTS.md docs map, docs/index.md, `.gitignore` (runner default output) |
| VI. Observable verification | Every claimed delta must point to a committed record. | ✅ Records keep per-run verdicts and judge explanations. `pytest tests/evals` plus the quickstart scenarios are the done checks. |

**Gate result**: pass. No violations, so Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/003-skill-delta-evals/
├── spec.md              # amended in planning: 4 arms (R4), brainstorming proxy (R12)
├── plan.md              # this file
├── research.md          # Phase 0: R1–R13, evidence-labeled
├── data-model.md        # Phase 1: inputs, records, state rules
├── quickstart.md        # Phase 1: validation scenarios 1–8
├── contracts/
│   ├── cli.md           # evals/cli.py subcommands, options, exit codes
│   ├── request-set.md   # load-test request set format and rules
│   └── case-conventions.md
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
evals/                                  # NEW: harness around `claude plugin eval`
├── README.md                           # how to run; rerun on a new model (FR-021); limitations
├── cli.py                              # entry: selftest|pilot|budget|run|load|calibrate|compare|report
├── vibe_evals/
│   ├── __init__.py
│   ├── configs.py                      # C1–C3, judge, variants↔arms, built-in listing snapshot
│   ├── suites.py                       # temp plugin per variant, rules text, generated load plugin
│   ├── runner.py                       # invoke runner, read aggregate + traces, isolation checks, cleanup
│   ├── records.py                      # record dataclasses, sanitizer, append-only writer
│   ├── analysis.py                     # R10 rule, flags, deltas, comparison
│   └── budget.py                       # pilot estimates, ledger, ceilings
├── selftest/                           # probe skill + isolation case + effort probe (R8)
├── calibration/giving-feedback/review-backup-script-single-copy/replies/  # SC-009
└── campaigns/                          # <campaign-id>.json ledgers (committed)

skills/<skill>/evals/
├── <case>/                             # existing 9; +7 new (R12), some with fixtures/ + scaffold.sh
├── results/<batch-id>.json             # NEW committed batch records
└── load/
    ├── requests.json                   # NEW, all 16 skills
    └── results/<batch-id>.json         # NEW committed load records

tests/evals/                            # NEW, hermetic
├── conftest.py                         # stub `claude` on PATH; fixture aggregate/trace files
├── fixtures/                           # sanitized probe outputs
└── test_*.py                           # suites, records, analysis, budget, runner, cli
```

**Structure Decision**: one top-level `evals/` directory for the harness,
organized by feature. Eval content stays with each skill under
`skills/<skill>/evals/`, where the runner and contributors already look. A
`vibe_evals` package inside `evals/` keeps imports simple for tests, using
the same `sys.path` pattern as `tests/hooks/learned/conftest.py`. No new
dependency is added.

### Files this feature changes outside new directories

- `skills/giving-feedback/evals/review-backup-script-single-copy/graders/02–05`:
  rewritten per FR-017.
- Existing graders across the 9 cases: `focus` set by the R6 rule.
  Criteria text is unchanged, except in the four graders above.
- `.gitignore`: ignore the runner's default `skills/*/evals/results/*/`
  timestamp directories. Committed records are files, not directories.
- ARCHITECTURE.md, AGENTS.md, and docs/index.md: the new `evals/` row, the
  tests row, and a docs-map entry.

**No change** to any `SKILL.md`, any `references/`, or `rules/` (FR-022).

## Delivery order

Phase 2 (`/speckit-tasks`) will turn this into tasks.

1. **Foundation.** `vibe_evals` modules with tests, the self-test suite, and
   the `selftest` and `pilot`/`budget`/`run` path on one suite. This blocks
   everything else.
2. **Story 1.** Rewrite the graders and run calibration. Pass on the focus
   rule. Then record the rules-variant baselines for the five suites.
3. **Story 2.** `compare` and the mismatch refusal. This can be built in
   parallel with step 2, since it uses fixture records.
4. **Story 3.** The norules variant for the five suites, which reuses step 1.
5. **Story 4.** Request sets for 16 skills, then `load`. The request sets
   are written by hand; that is the largest authoring task.
6. **Story 5.** Seven new cases. The tdd case is blocked until `socat` is
   installed, and the others are not.
7. **Docs and campaign close.** README procedure, docs updates, and a
   campaign summary in `docs/reference/` with a date.

The campaign is staged to limit spend and usage:

1. self-test;
2. pilot on C2;
3. budget confirmation;
4. C2 full;
5. C3;
6. C1.

The maintainer can stop after any stage and still have usable records.

## Complexity Tracking

No constitution violations. Nothing to justify.
