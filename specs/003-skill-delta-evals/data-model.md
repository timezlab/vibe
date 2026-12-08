# Data Model: Skill-Delta Evals

**Feature**: [spec.md](spec.md) · **Research**: [research.md](research.md)

There are two kinds of data:

- **Canonical inputs**, committed and edited by hand: cases, graders and
  request sets.
- **Derived records**, committed and written only by the wrapper: batch
  records, load records and campaign ledgers.

The runner's raw output (`aggregate-result.json`, `report.html`, traces) is
transient and never committed (FR-004).

In code, each record shape is defined once, as a dataclass in
`evals/vibe_evals/records.py`. The [contracts](contracts/) describe the same
shapes for readers.

## Canonical inputs

### ModelConfiguration (fixed in code, `configs.py`)

| Field | Type | Values |
|---|---|---|
| `id` | str | `C1`, `C2`, `C3` |
| `model` | str | `claude-opus-5-5` (C1), `claude-sonnet-5-5` (C2, C3) |
| `effort` | str | `medium` (C1), `high` (C2), `low` (C3) |

Adding a configuration for a new model release is a code change. It is
reviewed like any other, and the rerun procedure in `evals/README.md` gives
the steps.

### Variant and Arm

| Variant | Rules appended | with arm | without arm |
|---|---|---|---|
| `norules` | no | `skill` | `bare` |
| `rules` | yes, R3 | `rules+skill` | `rules` |

Each arm maps to exactly one (variant, runner arm) pair.

### EvalCase (existing format, unchanged)

`skills/<skill>/evals/<case>/` holds the following.

- `case.yaml`: `schema_version: "1.1"`, `name`, `expected_outcome`.
  - Optional `context.scaffold_script: scaffold.sh` for cases with
    fixtures.
  - MUST NOT set `execution`. The rules variant writes it (R3).
- `prompt.md`: frontmatter `tags`, `max_turns`, `timeout_seconds`,
  `allowed_tools`, then the prompt body.
- `graders/NN-<slug>.md`: one grader per file, with frontmatter `type` and
  optionally `focus`/`target`, `weight`, `min`/`max`, `arm`.
- `fixtures/` and `scaffold.sh`: optional. The scaffold only copies fixtures
  into its cwd and writes nothing outside it.

**Validation**, enforced before a batch starts:

- the case loads under the runner's schema;
- no `execution` key in `case.yaml`;
- every tool a grader depends on is in `allowed_tools` (the runner's "tools
  follow graders" rule);
- a case whose `allowed_tools` includes Bash triggers the sandbox preflight
  (`bwrap`, `socat`).

**Identity.** The case tree hash is `git rev-parse HEAD:<case dir>` plus a
dirty flag. A dirty tree cannot produce a baseline.

### Grader conventions (FR-017)

- `focus: last_message` when the criterion concerns only the reply.
  `trace` only when it concerns process, such as which files were read,
  what was committed, or what was spawned.
- Criteria judge substance:
  - a severity may be conveyed in any words;
  - a count limit never applies to valid findings;
  - one checkable claim per grader.

### RequestSet (`skills/<skill>/evals/load/requests.json`)

| Field | Type | Rule |
|---|---|---|
| `skill` | str | equals the folder name |
| `requests[]` | list | at least 16 entries |
| `requests[].id` | str | unique within the set; stable forever |
| `requests[].text` | str | the user turn, verbatim |
| `requests[].lang` | `en` \| `vi` | at least one third `vi` |
| `requests[].expect` | `load` \| `no-load` | both values present |
| `requests[].held_out` | bool | about 40% true; never edited once set |
| `requests[].note` | str? | why it is a near-miss, or which sibling skill should win |

The full contract is in [contracts/request-set.md](contracts/request-set.md).

## Derived records

### RunRecord (one per run, inside a BatchRecord)

| Field | Type | Source |
|---|---|---|
| `case` | str | aggregate |
| `arm` | `bare` \| `skill` \| `rules` \| `rules+skill` | variant + runner arm |
| `run_index` | int | assigned per (case, arm) across invocations |
| `invocation` | str | id of the runner invocation that produced it |
| `graders[]` | list of {`name`, `verdict`: `pass`\|`fail`\|`errored`, `weight`, `explanation`?} | aggregate |
| `score` | float 0..1 | aggregate |
| `turns` | int | aggregate |
| `duration_s` | float | aggregate |
| `cost_usd` | float | aggregate: agent and judge together (research R14) |
| `judge_cost_usd` | float | aggregate: the judge's share of `cost_usd` |
| `tokens` | {`input`, `output`, `thinking`, `cache_read`, `cache_write`} | trace `result.usage` |
| `subagents` | int | trace `result.subagent_stats` (or a count of Agent tool uses) |
| `error` | str? | aggregate; when set, all graders are `errored` |
| `isolation_ok` | bool | R2 checks on the trace init event |

Grader explanations are kept, trimmed to 500 characters and with paths
scrubbed. They make spot-checks possible without the transcripts.

### BatchRecord (`skills/<skill>/evals/results/<batch-id>.json`)

| Field | Type | Rule |
|---|---|---|
| `schema` | int | `1` |
| `batch_id` | str | `<UTC yyyymmddThhmmZ>-<config>-<variant>`; never reused |
| `kind` | `behavior` | |
| `skill` | str | |
| `config` | ModelConfiguration | including the resolved `model_id` from the traces |
| `variant` | `norules` \| `rules` | |
| `judge_model` | str | |
| `cli_version` | str | |
| `revisions` | {`skill`, `rules`, `cases`: {name: hash}} | tree hashes |
| `builtins` | {`skills[]`, `plugins[]`} | from the init event; recorded, not asserted |
| `runs_per_case` | int | at least 3 for a baseline |
| `runs[]` | RunRecord[] | |
| `status` | `valid` \| `partial` \| `invalid` | see the state rules below |
| `status_reason` | str? | required unless `valid` |
| `analysis` | Analysis | computed at write time; recomputable |
| `limitations[]` | str[] | e.g. "rules via system prompt", "effort checked by behavior" |
| `ledger` | str | the campaign id |
| `invocations[]` | str[] | ledger ids of the runner invocations whose runs this record combines |
| `supersedes` | str? | the pilot batch id whose run this record merged; the pilot record stays on disk |
| `created_at` | str | UTC, ISO-8601 |

**Sanitizing.** Before writing, every string is checked against the patterns
for absolute paths, home-directory names, account ids, and credential shapes.
If any matches, the write is refused and nothing is replaced silently (SC-008).
Any field that would hold a path holds a repo-relative path or nothing.

### Analysis (embedded, derived by `analysis.py`)

Per grader, per arm: `passes`, `n`, `rate`, plus these flags:

- `unstable`;
- `non_discriminating`;
- `insufficient`, when fewer than 3 non-errored grades remain.

Per grader, three deltas, each with `changed` under the R10 rule (`null`
when either arm is `insufficient`) and a `direction` (`up`, `down`, `same`):

- `rules_over_bare`;
- `skill_over_rules`;
- `skill_over_bare`.

A delta needs both variants. When a variant is missing, it is `null`.

Per case: the score `min`, `max` and `mean` in each arm, and an `unstable`
flag.

### LoadRecord (`skills/<skill>/evals/load/results/<batch-id>.json`)

It has the same provenance fields as a BatchRecord, plus:

- `kind: load`;
- `revisions`: `skills` (every listed skill, without its `evals/`), `rules`,
  and `request_set`;
- `listing`, every skill the runs' init events listed: all 16 vibe skills
  plus the built-in ones;
- `held_out_only`, whether only the held-out requests ran;
- `runs_per_request`, the target; a pilot has fewer;
- `cost_usd`, this skill's share of every invocation the batch took;
- `supersedes` and `invocations`, as in a BatchRecord.

Each request has a result:

| Field | Type |
|---|---|
| `id`, `lang`, `expect`, `held_out` | as in the request set |
| `loads` | int, runs in which `vibe:<skill>` was invoked, read from the runner's `tool_used` verdict |
| `n` | int |
| `other_vibe_skills_loaded` | str[], for diagnosing misrouting |

Aggregates are computed separately for all requests and for the held-out
part. Each aggregate gives, split by `en` and `vi`:

- `should_load_rate`, which is the mean of `loads / n` over `expect: load`;
- `false_load_rate`, the same mean over `expect: no-load`.

### Comparison (printed by `compare`; committed only when a PR attaches it)

| Field | Rule |
|---|---|
| `before`, `after` | batch ids |
| `mismatch[]` | non-empty means no verdicts are given (FR-011) |
| `verdicts[]` | {`case`, `grader`, `arm`, `before`: passes/n, `after`: passes/n, `verdict`: `improved`\|`regressed`\|`inconclusive`} |
| `summary` | counts per verdict per arm |

### CampaignLedger (`evals/campaigns/<campaign-id>.json`)

| Field | Rule |
|---|---|
| `id` | e.g. `2026-12-baseline-5.5` |
| `confirmed_budget_usd` | set by the maintainer after the pilot; required before any non-pilot invocation |
| `per_invocation_ceiling_usd` | default 25 |
| `spent_usd` | the sum of each invocation's `cost_usd` (which already includes the judge), pilots included |
| `selftest` | {`cli_version`, `passed`, `date`, `effort_thinking`: {C2, C3}} |
| `invocations[]` | {`id`, `skill` or `load`, `config`, `variant`, `runs`, `cost_usd`, `status`} |

## State rules

### BatchRecord.status

- **valid**: every (case, arm) has `runs_per_case` runs and every run
  passed `isolation_ok`. The runner did not report `partial`. A run that
  errored (a timeout, say) still counts as present: its graders are
  `errored`, so R10 may mark them `insufficient`, but the batch stays usable.
  When the runner itself exits non-zero (other than 2), as it does when runs
  end on an API or usage-limit error, no batch is written at all (exit 7).
- **partial**: the runner hit its cost ceiling (exit 2, `partial: true`), or
  fewer than `runs_per_case` runs exist for some (case, arm). Kept on disk,
  but never used as a baseline or in a comparison.
- **invalid**: any `isolation_ok` is false; or the self-test was missing or
  failed for this CLI version; or the effort probe failed; or provenance
  differs between combined invocations. It stays committed as a record of
  the failure, and analysis is not computed.

### Ledger

1. A campaign is created with `confirmed_budget_usd: null`.
2. Only pilot invocations (`--runs 1`) are allowed until the maintainer sets
   the budget.
3. After that, an invocation starts only if `spent_usd` plus its estimate is
   within `confirmed_budget_usd`.

### Request-set held-out flag

Set once. Changing a request's `held_out` or `text` later counts as a new
request: it gets a new `id`. This stops Phase 3 from tuning against the
held-out part.
