# Contract: `evals/cli.py`

`evals/cli.py` is the maintainer's single entry point for skill evals. It wraps
`claude plugin eval` and adds the steps the runner does not do itself:

- running the two variants;
- appending the rules;
- setting effort;
- recording runs and their provenance;
- enforcing the budget;
- comparing batches.

Requirements:

- Python 3.9 or newer, standard library only.
- Claude Code with `plugin eval` on `PATH`. The version is recorded in every
  batch.
- For cases that grant Bash: `bwrap` and `socat` (research R12).

Every subcommand that spends money:

- passes `--no-publish`, `--trust-plugin`, `--keep-temp`,
  `--judge-model <judge>`, `--max-cost-usd`, and an `--output-dir` and
  `--report` in a temporary directory;
- sets `CLAUDE_CODE_EFFORT_LEVEL` for the configuration;
- cleans up the sandbox roots it kept;
- leaves the repository's tracked files untouched, except for the record
  and ledger files listed under each subcommand (SC-010).

## Global options

| Option | Default | Meaning |
|---|---|---|
| `--campaign <id>` | required for paid subcommands | ledger at `evals/campaigns/<id>.json` |
| `--config C1\|C2\|C3` (repeatable) | all three | model configurations |
| `-j <n>` | 4 (behavior), 8 (load) | passed to the runner as `--concurrency` |
| `--dry-run` | off | print the runner commands and the cost estimate; spend nothing |
| `--case <glob>` | all | limit `pilot`/`run` to matching case names |
| `--save-aggregates <dir>` | off | copy each runner aggregate, including `evidence` (the text each judge saw), to `<dir>` before cleanup, for spot-checking verdicts (T028). Refused inside the repository: the copy holds absolute paths and whole replies |

## Subcommands

### `selftest`

Runs `evals/selftest/` on Haiku in both variants: the isolation case, plus
the effort probe on C2 and C3.

It writes the `selftest` block into the ledger. It fails, with exit code 3,
when any of these is not true:

- the rules canary is present only in the rules variant;
- the probe skill appears only in the with arms;
- every run passes `isolation_ok`;
- C3 used fewer thinking tokens than C2.

Every paid subcommand below refuses to start unless the ledger has a passed
self-test for the current CLI version.

### `pilot <skill>... [--variant norules|rules|both]`

Runs each case of each named skill once per variant and configuration. The
runs are recorded as run 1 of the batch they start.

- Prints a per-skill estimate for the remaining runs (research R11).
- Writes: partial batch records, marked `partial` with reason
  `pilot (1 of N runs)`, and the ledger.
- Allowed before `confirmed_budget_usd` is set.

### `budget --confirm <usd>`

Sets `confirmed_budget_usd` in the ledger. The maintainer runs it after
reading the pilot estimates. It is the only command that changes the budget.

### `run <skill>... [--variant ...] [--runs N]`

Completes the batches that pilot started, up to N runs per case (default 3).

- Refuses with exit code 4 if `spent + estimate > confirmed_budget_usd`.
- Each runner invocation's `--max-cost-usd` is
  `min(per_invocation_ceiling, remaining budget)`.
- The runner returns exit code 2 when it hits that ceiling. The batch is then
  recorded `partial`, and the command exits 2.
- Any other non-zero runner exit (at `--threshold 0`, only runs that could
  not complete cause one) writes no batch, records the spend as `failed`,
  stops the remaining invocations, and exits 7. `pilot` behaves the same.
- Writes: `skills/<skill>/evals/results/<batch-id>.json` and the ledger.

### `load [<skill>...|--all] [--held-out-only] [--runs N]`

Builds the generated `vibe` plugin from all 16 skills and runs the request
sets with the rules appended, under `--ablation none` (research R7).

- Uses the same pilot, budget and ceiling rules as `run`. The pilot is
  `load --runs 1`; `load` with the default 3 runs completes each skill's
  latest pilot on that configuration, priced at the pilot's mean cost per
  run. All skills in one invocation share it, so their batches must need
  the same number of runs.
- Every request set in scope is checked against
  [request-set.md](request-set.md) rules 1–4 before anything is built
  (exit 1, naming the rule). A paid load also refuses uncommitted changes to
  any skill, the rules, or a request set in scope (exit 1).
- `--held-out-only` runs only the held-out requests. A pilot over every
  request can be completed with `--held-out-only`: the new record holds the
  held-out requests only, at the full run count, and the pilot stays as the
  one-run record of the others. A held-out-only batch cannot be completed
  over every request (exit 1).
- `--dry-run` needs no campaign: it validates, then prints each skill's
  request count and the runner command. With no pilot yet, it shows the
  pilot.
- A load record is `invalid` when any run fails isolation, a run's listing
  lacks one of the plugin's skills, or the runs resolve to different
  models.
- Writes: `skills/<skill>/evals/load/results/<batch-id>.json` for each skill
  in scope, and the ledger.

### `calibrate <skill>/<case>`

Checks that a case's graders judge substance (SC-009). Prepared replies live
in `evals/calibration/<skill>/<case>/replies/*.md`. Each reply's frontmatter
names the verdict every grader should give it (`expect: {<grader>: pass|fail}`).

The command generates one echo case per reply: Haiku prints the reply
verbatim. Each echo case is graded by the case's **own** grader files, copied
fresh from the case into a temporary suite on every run and never committed,
so the two cannot drift apart. (The runner refuses a symlinked `graders/`.)
An echo case holds only the graders its reply's `expect` names, because each
judged llm grader is a paid judge call. The campaign judge does the grading.

Each echo case also gets a generated regex grader, `00-echo-verbatim`. It
passes only when the reply starts and ends exactly as the prepared reply
does. If Haiku adds a preface or a closing line, the other verdicts judge
text the reply never had, so they are not evidence about the graders.

- Exits 1 and lists every grader that disagrees with its `expect`, each with
  the judge's votes (the runner keeps no reason; research R14), and every
  echo that was not verbatim.
- Prints the cost split between the echo runs and the judge.
- Cost: measured USD 0.43 for the giving-feedback case (13 judged graders):
  USD 0.22 for the four echo runs and USD 0.21 for the judge (research R14).
  Writes the ledger only.

### `compare <before-batch> <after-batch>`

Compares two behavior batches of the same skill. Each batch is named as
`<skill>/<batch-id>`, as a bare batch id when only one skill has it, or as the
path of a record file. Batch ids are resolved under `skills/*/evals/results/`;
one `run` over several skills gives each the same id, so a shared bare id is
refused with the matching `<skill>/<batch-id>` names (exit 1).

- Prints a verdict per grader, per arm and per configuration, using the R10
  rule.
- Exits with code 5 and lists the mismatched provenance fields when the
  batches differ in anything but the skill revision (FR-011).
- `--json <path>` writes the comparison for a pull request to attach.
- Free: it reads records only.

### `report [<skill>...]`

Prints the latest valid batch per configuration and variant, with flagged
graders first (SC-002). Free.

- When a configuration has a valid batch of both variants, it reads them as
  one four-arm result: each grader line shows `bare`, `skill`, `rules` and
  `rules+skill` with all three deltas. It also prints the rules' token cost
  per case: the mean `input + cache_write + cache_read` in the rules arm
  minus the same mean in the bare arm.
- The two batches are read together only when they match on skill, model,
  effort, judge, CLI version and case revisions. The skill and rules
  revisions may differ, because `rules_over_bare`, the one delta that spans
  both batches, compares arms that see no skill. Otherwise each batch prints
  on its own, with a line naming the fields that differ.
- A delta or token cost that needs the missing variant prints as `—`.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | success |
| 1 | usage or input error, e.g. a case fails validation, a request set breaks its contract, or a dirty tree for a baseline |
| 2 | ceiling reached; partial batch recorded |
| 3 | self-test failed or missing, or a batch was recorded `invalid` (isolation failed, or a run's provenance differs from the pilot it completes) |
| 4 | budget refusal |
| 5 | comparison refused because of a provenance mismatch |
| 6 | preflight failed: runner missing, sandbox tools missing for a Bash-granted case, or unsupported CLI version |
| 7 | the runner reported runs that could not complete (an API or usage-limit error, say); nothing recorded, the spend is in the ledger as `failed`, and later invocations of the command were not started |

## Out of scope

- Publishing anything.
- Gating CI on scores (FR-022).
- Editing any skill or rule.
