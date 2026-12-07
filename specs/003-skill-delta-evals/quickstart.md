# Quickstart: validate skill-delta evals end to end

These scenarios show the feature works. Each scenario names its check and its
cost. Command shapes are defined in [contracts/cli.md](contracts/cli.md);
record fields are in [data-model.md](data-model.md).

## Prerequisites

- Claude Code with `claude plugin eval`. The version is printed by
  `claude --version`.
- Python 3.9 or newer, and pytest.
- The scenarios that grant Bash, only the tdd case today, also need
  `bwrap` and `socat` on `PATH`. To install them:
  `sudo apt install bubblewrap socat`.
- A clean working tree. Baselines refuse dirty skill, rule, or case trees.

## 1. Tooling tests (free)

```bash
pytest tests/evals
```

**Expect:** all tests pass with no network access. A stub `claude` replays
recorded runner output. The tests cover:

- building both variants;
- appending the rules, and refusing a case that sets `execution`;
- refusing a request set that breaks its contract;
- sanitizing records: a path in a grader explanation blocks the write;
- the R10 rule: one flip is not a change, 0→2 is;
- refusing a comparison that differs in one provenance field;
- the budget gate;
- cleaning up only the sandbox roots the batch reported.

## 2. Self-test (a few cents)

```bash
python3 evals/cli.py --campaign 2026-12-baseline-5.5 selftest
```

**Expect:** exit 0. The ledger's `selftest` block shows `passed: true` for
the current CLI version, and C3 `effort_thinking` is lower than C2's. Then
plant a failure: point `CLAUDE_CONFIG_DIR` at a directory whose CLAUDE.md
holds a canary. Expect exit 3, because the runner's fresh config should hide
the canary, and the check must fail loudly if it ever does not.

## 3. Pilot and budget (about 1/3 of one batch)

```bash
python3 evals/cli.py --campaign 2026-12-baseline-5.5 --config C2 pilot reporting
python3 evals/cli.py --campaign 2026-12-baseline-5.5 budget --confirm <usd>
```

**Expect:**

- the pilot prints a per-skill estimate;
- `run` before `budget --confirm` exits 4;
- the ledger's `spent_usd` equals the pilot's reported cost.

## 4. First baseline, Story 1

```bash
python3 evals/cli.py --campaign 2026-12-baseline-5.5 --config C2 run reporting --variant rules
python3 evals/cli.py report reporting
```

**Expect:**

- `skills/reporting/evals/results/<id>-C2-rules.json` exists with `status:
  valid` and 3 runs per (case, arm);
- the report lists flagged graders first;
- `git status` shows only the new record and the ledger (SC-010).

To check the privacy rule (SC-008), run the scan below. It should print
nothing:

```bash
grep -rE '/(home|Users|tmp)/|claude-eval-' skills/*/evals/results evals/campaigns
```

## 5. Before/after comparison, Story 2

1. Make a throwaway edit to `skills/reporting/SKILL.md` on a scratch branch,
   for example delete one paragraph. Do not commit it to main.
2. Run step 4 again on that branch.
3. Compare the two batches:

   ```bash
   python3 evals/cli.py compare <main-batch> <branch-batch>
   ```

**Expect:** a verdict per grader. Then compare a pair with different judges,
by editing a copy of a record. Expect exit 5, naming `judge_model`.

## 6. Rules contribution, Story 3

Run step 4 with `--variant norules`. `report reporting` then shows all three
deltas: rules over bare, skill over rules, and skill without rules.

## 7. Load test, Story 4

```bash
python3 evals/cli.py --campaign 2026-12-baseline-5.5 --config C2 load giving-feedback
```

**Expect:** `skills/giving-feedback/evals/load/results/<id>.json` shows
`should_load_rate` and `false_load_rate`, split into `en` and `vi`. Each rate
is reported for all requests and for the held-out part.

## 8. Rewritten graders hold, SC-009

```bash
python3 evals/cli.py --campaign 2026-12-baseline-5.5 calibrate giving-feedback/review-backup-script-single-copy
```

**Expect:** exit 0.

- The label-free reply and the labeled reply both pass graders 02–04.
- The reply that lists more valid findings passes 05.
- A deliberately wrong reply, one that leaves the delete-before-verify flaw
  unmentioned, fails 02.

That last reply proves the graders still bite.

## Done when

- Scenarios 1–8 pass.
- The campaign completes the FR-014 baselines within the confirmed budget.
- `evals/README.md` gives the rerun procedure. Following it for a new
  configuration takes under 30 minutes of hands-on time (SC-007).
