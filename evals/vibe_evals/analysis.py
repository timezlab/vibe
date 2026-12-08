"""The R10 decision rule and everything derived from it.

Pure functions over record objects: grader statistics and flags, the three
deltas between arms, per-case score stability, before/after comparisons, and
load-rate aggregates (specs/003-skill-delta-evals research.md R10,
data-model.md "Analysis"). Nothing here reads files or calls the runner, so a
committed record's analysis can always be recomputed from its runs.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable

from vibe_evals.configs import ARMS, MIN_BASELINE_RUNS
from vibe_evals.records import BatchRecord, Comparison, LoadRequestResult, RunRecord

# R10: a change needs both, so that one flip in three runs can never cross it.
MIN_PASS_COUNT_CHANGE = 2
MIN_PASS_RATE_CHANGE = 0.5
UNSTABLE_SCORE_RANGE = 0.5
ROUND_DIGITS = 4

# (name, from arm, to arm); a delta reads "what the `to` arm adds".
DELTAS = (
    ("rules_over_bare", "bare", "rules"),
    ("skill_over_rules", "rules", "rules+skill"),
    ("skill_over_bare", "bare", "skill"),
)
COMPARE_VERDICTS = ("improved", "regressed", "inconclusive")
LANGS = ("en", "vi")


@dataclass(frozen=True)
class GraderStat:
    """One grader in one arm: graded passes out of n, errored grades excluded."""

    passes: int
    n: int
    errored: int

    @property
    def rate(self) -> float | None:
        return self.passes / self.n if self.n else None

    @property
    def insufficient(self) -> bool:
        return self.n < MIN_BASELINE_RUNS

    @property
    def unstable(self) -> bool:
        return 0 < self.passes < self.n


def is_changed(before: GraderStat, after: GraderStat) -> bool | None:
    """The R10 rule; None when either side has too few graded runs to judge."""
    if before.insufficient or after.insufficient:
        return None
    count_change = abs(after.passes - before.passes)
    rate_change = abs(after.rate - before.rate)
    return count_change >= MIN_PASS_COUNT_CHANGE and rate_change >= MIN_PASS_RATE_CHANGE


def _direction(before: GraderStat, after: GraderStat) -> str:
    if before.rate is None or after.rate is None or before.rate == after.rate:
        return "same"
    return "up" if after.rate > before.rate else "down"


def grader_stats(runs: Iterable[RunRecord]) -> dict[tuple[str, str, str], GraderStat]:
    """Pass counts keyed by (case, grader, arm)."""
    counts: dict[tuple[str, str, str], list[int]] = defaultdict(lambda: [0, 0, 0])
    for run in runs:
        for grader in run.graders:
            passes_n_errored = counts[(run.case, grader.name, run.arm)]
            if grader.verdict == "errored":
                passes_n_errored[2] += 1
                continue
            passes_n_errored[1] += 1
            if grader.verdict == "pass":
                passes_n_errored[0] += 1
    return {key: GraderStat(*value) for key, value in counts.items()}


def deltas(arm_stats: dict[str, GraderStat]) -> dict[str, dict | None]:
    """The three deltas for one grader; a delta is None when an arm is missing."""
    out: dict[str, dict | None] = {}
    for name, from_arm, to_arm in DELTAS:
        if from_arm not in arm_stats or to_arm not in arm_stats:
            out[name] = None
            continue
        before, after = arm_stats[from_arm], arm_stats[to_arm]
        out[name] = {
            "from": from_arm, "to": to_arm,
            "changed": is_changed(before, after),
            "direction": _direction(before, after),
        }
    return out


def case_stability(runs: Iterable[RunRecord]) -> dict[tuple[str, str], dict]:
    """Score min/max/mean per (case, arm). Runs that errored have no score to compare."""
    scores: dict[tuple[str, str], list[float]] = defaultdict(list)
    for run in runs:
        if run.error is None:
            scores[(run.case, run.arm)].append(run.score)
    return {
        key: {
            "min": min(values), "max": max(values),
            "mean": round(sum(values) / len(values), ROUND_DIGITS),
            "unstable": max(values) - min(values) >= UNSTABLE_SCORE_RANGE,
        }
        for key, values in scores.items()
    }


def _arm_order(arm: str) -> int:
    return ARMS.index(arm) if arm in ARMS else len(ARMS)


def _stat_dict(stat: GraderStat) -> dict:
    rate = stat.rate
    return {
        "passes": stat.passes, "n": stat.n, "errored": stat.errored,
        "rate": None if rate is None else round(rate, ROUND_DIGITS),
        "unstable": stat.unstable, "insufficient": stat.insufficient,
    }


def _non_discriminating(arm_stats: dict[str, GraderStat]) -> bool:
    graded = [stat for stat in arm_stats.values() if stat.n]
    if not graded:
        return False
    return all(s.passes == s.n for s in graded) or all(s.passes == 0 for s in graded)


def analyze(runs: Iterable[RunRecord]) -> dict:
    """The `analysis` block a BatchRecord embeds (data-model.md "Analysis")."""
    runs = list(runs)
    by_grader: dict[tuple[str, str], dict[str, GraderStat]] = defaultdict(dict)
    for (case, grader, arm), stat in grader_stats(runs).items():
        by_grader[(case, grader)][arm] = stat

    graders = []
    for (case, grader), arm_stats in sorted(by_grader.items()):
        ordered = sorted(arm_stats, key=_arm_order)
        graders.append({
            "case": case, "grader": grader,
            "arms": {arm: _stat_dict(arm_stats[arm]) for arm in ordered},
            "non_discriminating": _non_discriminating(arm_stats),
            "deltas": deltas(arm_stats),
        })

    by_case: dict[str, dict[str, dict]] = defaultdict(dict)
    for (case, arm), stability in case_stability(runs).items():
        by_case[case][arm] = stability
    cases = [
        {"case": case, "arms": {arm: arms[arm] for arm in sorted(arms, key=_arm_order)}}
        for case, arms in sorted(by_case.items())
    ]
    return {"graders": graders, "cases": cases}


def rules_token_cost(runs: Iterable[RunRecord]) -> dict[str, float | None]:
    """Per case: the mean context a run read in the rules arm minus the bare arm.

    Context is input + cache_write + cache_read tokens. Errored runs are left
    out, since they stopped early. None when either arm has no usable run.
    """
    runs = list(runs)
    context: dict[tuple[str, str], list[int]] = defaultdict(list)
    for run in runs:
        if run.arm in ("bare", "rules") and run.error is None and run.tokens is not None:
            tokens = run.tokens
            context[(run.case, run.arm)].append(tokens.input + tokens.cache_write + tokens.cache_read)
    cost: dict[str, float | None] = {}
    for case in sorted({run.case for run in runs}):
        rules, bare = context.get((case, "rules")), context.get((case, "bare"))
        cost[case] = (round(sum(rules) / len(rules) - sum(bare) / len(bare), ROUND_DIGITS)
                      if rules and bare else None)
    return cost


def variant_mismatch(norules: BatchRecord, rules: BatchRecord) -> list[str]:
    """Fields that keep a norules and a rules batch from being read as one four-arm result.

    The skill and rules revisions may differ: the only delta that spans the
    two batches, rules_over_bare, compares arms that see no skill, and the
    bare arm sees no rules.
    """
    pairs = (
        ("skill", norules.skill, rules.skill),
        ("config.model_id", norules.config.model_id, rules.config.model_id),
        ("config.effort", norules.config.effort, rules.config.effort),
        ("judge_model", norules.judge_model, rules.judge_model),
        ("cli_version", norules.cli_version, rules.cli_version),
    )
    mismatch = [field for field, a, b in pairs if a != b]
    a_cases, b_cases = norules.revisions.cases, rules.revisions.cases
    mismatch.extend(f"revisions.cases.{case}" for case in sorted(set(a_cases) | set(b_cases))
                    if a_cases.get(case) != b_cases.get(case))
    return mismatch


def _provenance_mismatch(before: BatchRecord, after: BatchRecord) -> list[str]:
    mismatch = []
    for label, record in (("before", before), ("after", after)):
        if record.status != "valid":
            mismatch.append(f"{label}.status")
    pairs = (
        ("skill", before.skill, after.skill),
        ("config.model_id", before.config.model_id, after.config.model_id),
        ("config.effort", before.config.effort, after.config.effort),
        ("judge_model", before.judge_model, after.judge_model),
        ("variant", before.variant, after.variant),
        ("arms", sorted({r.arm for r in before.runs}), sorted({r.arm for r in after.runs})),
        ("revisions.rules", before.revisions.rules, after.revisions.rules),
        ("cli_version", before.cli_version, after.cli_version),
    )
    mismatch.extend(field for field, old, new in pairs if old != new)
    old_cases, new_cases = before.revisions.cases, after.revisions.cases
    for case in sorted(set(old_cases) | set(new_cases)):
        if old_cases.get(case) != new_cases.get(case):
            mismatch.append(f"revisions.cases.{case}")
    return mismatch


def _verdict(before: GraderStat, after: GraderStat) -> str:
    # One flip of an unstable grader stays below the change rule, so it lands
    # here as inconclusive; so does a side with too few graded runs.
    if is_changed(before, after) is not True:
        return "inconclusive"
    return "improved" if after.passes / after.n > before.passes / before.n else "regressed"


def compare(before: BatchRecord, after: BatchRecord) -> Comparison:
    """Per-grader verdicts between two batches whose provenance matches (FR-011).

    Only the skill revision may differ; any other difference fills `mismatch`
    and no verdicts are given.
    """
    mismatch = _provenance_mismatch(before, after)
    if mismatch:
        return Comparison(before.batch_id, after.batch_id, tuple(mismatch), (), {})

    old_stats, new_stats = grader_stats(before.runs), grader_stats(after.runs)
    verdicts = []
    summary: dict[str, dict[str, int]] = {}
    for key in sorted(set(old_stats) & set(new_stats),
                      key=lambda k: (k[0], k[1], _arm_order(k[2]))):
        case, grader, arm = key
        old, new = old_stats[key], new_stats[key]
        verdict = _verdict(old, new)
        verdicts.append({
            "case": case, "grader": grader, "arm": arm,
            "before": f"{old.passes}/{old.n}", "after": f"{new.passes}/{new.n}",
            "verdict": verdict,
        })
        summary.setdefault(arm, dict.fromkeys(COMPARE_VERDICTS, 0))[verdict] += 1
    return Comparison(before.batch_id, after.batch_id, (), tuple(verdicts), summary)


def _mean_rate(results: list[LoadRequestResult]) -> float | None:
    rates = [result.loads / result.n for result in results if result.n]
    return round(sum(rates) / len(rates), ROUND_DIGITS) if rates else None


def _rates(results: list[LoadRequestResult]) -> dict:
    return {
        "should_load_rate": _mean_rate([r for r in results if r.expect == "load"]),
        "false_load_rate": _mean_rate([r for r in results if r.expect == "no-load"]),
        "requests": len(results),
    }


def load_rates(results: Iterable[LoadRequestResult]) -> dict:
    """Load aggregates for all requests and the held-out part, split by language.

    A request whose runs all errored has no graded run, so it is left out of
    the mean; a rate with no graded request is None, not zero.
    """
    results = list(results)
    out = {}
    for part, selected in (("all", results), ("held_out", [r for r in results if r.held_out])):
        split = {"all": _rates(selected)}
        for lang in LANGS:
            split[lang] = _rates([r for r in selected if r.lang == lang])
        out[part] = split
    return out
