# Skill-delta evals

This directory measures what each vibe skill, and the always-on rule packs,
change compared with the model's default behavior. It is a thin wrapper
around Claude Code's built-in `claude plugin eval` runner: the wrapper adds
the rules variant, records every batch with its provenance in the repo,
enforces a campaign budget, and compares batches.

- Contract: [specs/003-skill-delta-evals/contracts/cli.md](../specs/003-skill-delta-evals/contracts/cli.md)
- Case format: [contracts/case-conventions.md](../specs/003-skill-delta-evals/contracts/case-conventions.md) and [contracts/request-set.md](../specs/003-skill-delta-evals/contracts/request-set.md)
- Latest results: [docs/reference/skill-evals-2026-12.md](../docs/reference/skill-evals-2026-12.md)
- Changing a skill's behavior in a pull request: [CONTRIBUTING.md](../CONTRIBUTING.md#change-a-skills-behavior)

## What gets measured

| Measure | Command | Record |
|---|---|---|
| What a skill and the rules change in a case's graders, in four arms: `bare`, `skill`, `rules`, `rules+skill` | `pilot`, then `run` | `skills/<skill>/evals/results/<batch>.json` |
| Whether a skill's description gets it loaded, per language | `load` | `skills/<skill>/evals/load/results/<batch>.json` |
| Whether one skill revision differs from another | `compare` | printed (or `--json`) |

The `norules` variant runs the `bare` and `skill` arms; the `rules` variant
runs `rules` and `rules+skill`. `report` joins the two into four arms when
their provenance matches.

The configurations live in [`vibe_evals/configs.py`](vibe_evals/configs.py):

| Config | Model | Effort |
|---|---|---|
| C1 | `claude-opus-5-5` | `medium` |
| C2 | `claude-sonnet-5-5` | `high` |
| C3 | `claude-sonnet-5-5` | `low` |

## Prerequisites

- Claude Code with `claude plugin eval` (the campaign of 2026-12 used
  2.1.337), signed in. A subscription works; see
  [Cost and usage](#cost-and-usage).
- Python 3.9 or newer; `pytest` for the wrapper's own tests.
- `socat`, for any case that grants Bash: the runner refuses to run one
  without its sandbox backend. On Debian or Ubuntu:
  `sudo apt install socat`.

## Command shape

Global options go **before** the subcommand:

```bash
python3 evals/cli.py --campaign <id> --config C2 [--case '<glob>'] [--dry-run] <subcommand> ...
```

- `--dry-run` validates and prints the runner command and estimate without
  spending. It needs no campaign.
- `--case` takes the runner's name glob, which supports `*` but not
  `[...]` classes.
- `--save-aggregates DIR` copies each runner aggregate, with the text each
  judge saw, to a directory outside the repo for spot-checks.

## Run a campaign

A campaign is one budgeted measurement pass, kept in
`evals/campaigns/<id>.json`. The first command that names a new
`--campaign` id creates its ledger.

1. **Self-test** the installed Claude Code version (a few cents). It checks
   sandbox isolation, rules injection, and that effort changes behavior:

   ```bash
   python3 evals/cli.py --campaign 2027-01-baseline-<model> selftest
   ```

   Every paid command refuses to start without a passed self-test for the
   installed version.
2. **Pilot**: one run per case and arm, to start each batch and price it:

   ```bash
   python3 evals/cli.py --campaign <id> --config C2 pilot docs-architect explaining giving-feedback reporting tutoring --variant both
   python3 evals/cli.py --campaign <id> --config C2 load <skill> --runs 1   # once per skill
   ```

3. **Confirm the budget.** Read the estimates the pilots printed, then the
   maintainer confirms a total:

   ```bash
   python3 evals/cli.py --campaign <id> budget              # show the ledger
   python3 evals/cli.py --campaign <id> budget --confirm 220
   ```

   Each invocation also stops at a ceiling: the per-invocation cap or the
   budget left, whichever is lower.
4. **Complete** the batches to 3 runs:

   ```bash
   python3 evals/cli.py --campaign <id> --config C2 run docs-architect explaining giving-feedback reporting tutoring --variant both
   python3 evals/cli.py --campaign <id> --config C2 load <skill> --held-out-only   # once per skill
   ```

5. **Read** the results and commit the records with the ledger:

   ```bash
   python3 evals/cli.py report reporting
   git add skills/*/evals/results skills/*/evals/load/results evals/campaigns
   ```

Run C2 first, then C3, then C1, and only the configurations the change
needs (FR-014 in the spec lists the scope used in 2026-12).

Lessons from the 2026-12 campaign:

- **Run `load` one skill per call.** The runner records nothing for an
  invocation that hits a usage limit, so one call per skill loses at most
  that skill's runs.
- **Never run two paid commands at once.** Both write the same ledger.
- **Wait a minute between two commands on the same skill.** Batch ids have
  minute precision, so a `load --held-out-only` that starts in the minute
  its pilot ended is refused (nothing is spent; run it again).
- **A load verdict reads the held-out requests.** `--held-out-only`
  completes the held-out part of a pilot that ran every request; the other
  requests stay at one run and are for iterating on the wording.

## Compare two revisions of a skill

A skill or rule change merges with a comparison against a baseline recorded
on `main` from the unchanged skill:

```bash
python3 evals/cli.py --campaign <id> --config C2 pilot reporting --variant rules
python3 evals/cli.py --campaign <id> --config C2 run reporting --variant rules
python3 evals/cli.py compare reporting/<main-batch-id> reporting/<branch-batch-id>
```

- `compare` gives a verdict per grader and arm: `improved`, `regressed`, or
  `inconclusive`. A change needs at least 2 more (or fewer) passing runs
  **and** a pass-rate change of at least 0.5 (research R10).
- It exits 5 when anything other than the skill revision differs (judge,
  model, effort, rules, cases, Claude Code version), naming the field.
  Re-record the baseline then.
- Read a verdict in the skill arm together with the `rules` arm, which never
  sees the skill. Two flips in three runs happen; a change both arms show is
  noise, not the skill (found in the T032 check).
- Limit a run to some cases with `--case`, and give both batches the same
  cases, or `compare` refuses.

## Add a configuration for a new model release

1. Add a `ModelConfig` to [`vibe_evals/configs.py`](vibe_evals/configs.py)
   with the model id and its default effort. Take the default effort from the
   model migration guide (`claude-api` skill, `shared/model-migration.md`),
   not from memory.
2. Start a new campaign and run the self-test, which checks that the effort
   setting changes behavior on that model.
3. Pilot, confirm a budget, and run as above.
4. Compare only within one model: `compare` refuses batches whose model or
   effort differ. To see a new model's effect, read its `report` next to the
   old model's; to judge a skill change on the new model, record a new
   baseline on it first.

## Sandboxes and cleanup

Each run executes in a sandbox root under the system temp directory
(`claude-eval-*`). The runner keeps some roots and seals the parts the
plugin under test wrote. The wrapper deletes every root its invocation kept
when the invocation ends, after checking each path; there is nothing to do
after a normal run.

If a run is interrupted (for example with Ctrl-C), roots can stay behind.
List them with `ls -d /tmp/claude-eval-*`.

> **Warning:** the next command deletes every `claude-eval-*` root in
> `/tmp`. Run it only when no eval is running, or you delete the sandbox of
> a live run.
>
> ```bash
> chmod -R u+rwx /tmp/claude-eval-* && rm -rf /tmp/claude-eval-*
> ```

Never run `git`, or anything else that loads configuration from its working
directory, inside a kept root: the plugin under test wrote it.

## Cost and usage

- The runner reports cost in USD at API prices. On a claude.ai subscription
  nothing is charged; read those figures as API-equivalent. The real limit
  is the plan's usage allowance, and the runs share it with your own
  sessions.
- In 2026-12, one load pass on C2 (16 skills × 18 requests, one run each)
  cost USD 30.89 API-equivalent and took 2% or more of a weekly Max 20x
  quota. Most of a load run's cost is the session's opening prompt, not its
  turns (research R11).
- LLM graders cost a judge call per run; a grader whose `focus` is the trace
  costs several times one that reads the last message or a file. Price
  `judge calls = llm graders × runs × arms` into every estimate.

## Limitations

- **Rules arm (research R3).** The rules reach the model through
  `append_system_prompt`, not as project instructions, and only
  `rules/README.md` and `rules/common/` are included, without the language
  packs.
- **Effort (research R5).** The runner takes effort from the operator's
  shell; the self-test checks it only by its effect on behavior.
- **Load tests (research R7).** Skills are listed as `vibe:<name>`; a real
  session in this repository lists them without the prefix.
- **Bash cases** need `socat`; without it they cannot run.
- **Three runs per case.** A single verdict can be noise, and the judge
  (`claude-opus-5`) misjudges some replies. Check flagged or surprising
  verdicts against the text the judge saw (`--save-aggregates`).

## Tests

```bash
pytest tests/evals
```

The tests are hermetic: a stub stands in for `claude`, and nothing is spent.
