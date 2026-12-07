"""The R10 decision rule, grader flags, deltas, comparisons, and load rates."""

from __future__ import annotations

import pytest

from vibe_evals import analysis as a
from vibe_evals import records as r


def runs_for(arm: str, verdicts: list[str], case: str = "case-a", grader: str = "g1",
             scores: list[float] | None = None) -> list[r.RunRecord]:
    out = []
    for index, verdict in enumerate(verdicts, start=1):
        score = scores[index - 1] if scores else (1.0 if verdict == "pass" else 0.0)
        out.append(r.RunRecord(
            case=case, arm=arm, run_index=index, invocation="inv",
            graders=(r.GraderVerdict(grader, verdict, 1.0),), score=score, turns=3,
            duration_s=1.0, cost_usd=0.1, judge_cost_usd=0.0, tokens=None, subagents=0,
            error="boom" if verdict == "errored" else None, isolation_ok=True,
        ))
    return out


def stat(passes: int, n: int) -> a.GraderStat:
    return a.GraderStat(passes=passes, n=n, errored=0)


@pytest.mark.parametrize(
    ("before", "after", "changed"),
    [
        ((0, 3), (2, 3), True),
        ((0, 3), (3, 3), True),
        ((1, 3), (3, 3), True),
        ((3, 3), (1, 3), True),
        ((1, 3), (2, 3), False),  # one flip never counts
        ((2, 3), (3, 3), False),
        ((3, 3), (3, 3), False),
        ((2, 6), (4, 6), False),  # 2 runs apart but rates only 0.33 apart
    ],
)
def test_change_rule(before: tuple[int, int], after: tuple[int, int], changed: bool) -> None:
    assert a.is_changed(stat(*before), stat(*after)) is changed


def test_change_rule_needs_three_graded_runs_on_each_side() -> None:
    assert a.is_changed(stat(0, 2), stat(2, 3)) is None


def test_errored_grades_are_excluded_and_can_make_a_grader_insufficient() -> None:
    stats = a.grader_stats(runs_for("rules", ["pass", "errored", "pass"]))

    entry = stats[("case-a", "g1", "rules")]
    assert (entry.passes, entry.n, entry.errored) == (2, 2, 1)
    assert entry.insufficient
    assert entry.rate == 1.0


def test_unstable_and_non_discriminating_flags() -> None:
    runs = (runs_for("rules", ["pass", "fail", "pass"])
            + runs_for("rules+skill", ["pass", "pass", "pass"])
            + runs_for("rules", ["pass", "pass", "pass"], grader="g3")
            + runs_for("rules+skill", ["pass", "pass", "pass"], grader="g3")
            + runs_for("rules", ["fail", "fail", "fail"], grader="g4")
            + runs_for("rules+skill", ["fail", "fail", "fail"], grader="g4"))

    graders = {(g["case"], g["grader"]): g for g in a.analyze(runs)["graders"]}

    assert graders[("case-a", "g1")]["arms"]["rules"]["unstable"] is True
    assert graders[("case-a", "g1")]["non_discriminating"] is False
    assert graders[("case-a", "g3")]["non_discriminating"] is True
    assert graders[("case-a", "g4")]["non_discriminating"] is True


def test_case_is_unstable_when_its_score_range_reaches_half() -> None:
    runs = runs_for("rules", ["pass", "pass", "pass"], scores=[1.0, 0.4, 0.9])

    case = a.analyze(runs)["cases"][0]

    assert case["arms"]["rules"] == {"min": 0.4, "max": 1.0, "mean": 0.7667, "unstable": True}


def test_deltas_are_null_when_a_variant_is_missing() -> None:
    runs = runs_for("rules", ["fail", "fail", "fail"]) + runs_for("rules+skill", ["pass", "pass", "pass"])

    deltas = a.analyze(runs)["graders"][0]["deltas"]

    assert deltas["skill_over_rules"]["changed"] is True
    assert deltas["skill_over_rules"]["direction"] == "up"
    assert deltas["rules_over_bare"] is None
    assert deltas["skill_over_bare"] is None


def test_all_three_deltas_with_both_variants() -> None:
    runs = (runs_for("bare", ["fail", "fail", "fail"]) + runs_for("skill", ["pass", "pass", "fail"])
            + runs_for("rules", ["pass", "pass", "pass"]) + runs_for("rules+skill", ["pass", "pass", "pass"]))

    deltas = a.analyze(runs)["graders"][0]["deltas"]

    assert deltas["rules_over_bare"]["changed"] is True
    assert deltas["skill_over_bare"]["changed"] is True
    assert deltas["skill_over_rules"]["changed"] is False


def batch(runs: list[r.RunRecord], **overrides) -> r.BatchRecord:
    fields = dict(
        schema=1, batch_id="b", kind="behavior", skill="reporting",
        config=r.ConfigRef("C2", "claude-sonnet-5-5", "high", "claude-sonnet-5-5"),
        variant="rules", judge_model="claude-sonnet-5", cli_version="2.1.337",
        revisions=r.Revisions("skill-1", "rules-1", {"case-a": "case-1"}),
        builtins={}, runs_per_case=3, runs=tuple(runs), status="valid", status_reason=None,
        analysis=None, limitations=(), ledger="l", created_at="t",
    )
    fields.update(overrides)
    return r.BatchRecord(**fields)


def test_compare_gives_verdicts_per_grader_and_arm() -> None:
    before = batch(runs_for("rules", ["fail"] * 3) + runs_for("rules+skill", ["fail", "fail", "pass"]),
                   batch_id="before")
    after = batch(runs_for("rules", ["fail"] * 3) + runs_for("rules+skill", ["pass", "pass", "pass"]),
                  batch_id="after", revisions=r.Revisions("skill-2", "rules-1", {"case-a": "case-1"}))

    comparison = a.compare(before, after)

    assert comparison.mismatch == ()
    verdicts = {(v["arm"], v["grader"]): v["verdict"] for v in comparison.verdicts}
    assert verdicts[("rules+skill", "g1")] == "improved"
    assert verdicts[("rules", "g1")] == "inconclusive"
    assert comparison.summary["rules+skill"]["improved"] == 1


def test_compare_marks_a_drop_as_regressed() -> None:
    before = batch(runs_for("rules+skill", ["pass"] * 3), batch_id="before")
    after = batch(runs_for("rules+skill", ["fail", "fail", "pass"]), batch_id="after")

    assert a.compare(before, after).verdicts[0]["verdict"] == "regressed"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (["fail", "pass", "fail"], ["pass", "fail", "pass"]),  # one flip of an unstable grader
        (["fail", "errored", "fail"], ["pass", "pass", "pass"]),  # too few graded runs before
    ],
)
def test_compare_is_inconclusive_below_the_change_rule(old: list[str], new: list[str]) -> None:
    before = batch(runs_for("rules+skill", old), batch_id="before")
    after = batch(runs_for("rules+skill", new), batch_id="after")

    assert a.compare(before, after).verdicts[0]["verdict"] == "inconclusive"


@pytest.mark.parametrize(
    ("override", "field"),
    [
        ({"config": r.ConfigRef("C2", "claude-sonnet-5-5", "high", "claude-sonnet-5-6")}, "config.model_id"),
        ({"config": r.ConfigRef("C2", "claude-sonnet-5-5", "low", "claude-sonnet-5-5")}, "config.effort"),
        ({"judge_model": "haiku"}, "judge_model"),
        ({"variant": "norules"}, "variant"),
        ({"revisions": r.Revisions("skill-1", "rules-2", {"case-a": "case-1"})}, "revisions.rules"),
        ({"revisions": r.Revisions("skill-1", "rules-1", {"case-a": "case-2"})}, "revisions.cases.case-a"),
        ({"cli_version": "2.1.400"}, "cli_version"),
        ({"status": "partial"}, "after.status"),
    ],
)
def test_compare_refuses_any_provenance_mismatch(override: dict, field: str) -> None:
    runs = runs_for("rules+skill", ["pass"] * 3)
    before = batch(runs, batch_id="before")
    after = batch(runs, batch_id="after", **override)

    comparison = a.compare(before, after)

    assert field in comparison.mismatch
    assert comparison.verdicts == ()


def test_compare_allows_only_the_skill_revision_to_differ() -> None:
    runs = runs_for("rules+skill", ["pass"] * 3)
    after = batch(runs, batch_id="after", revisions=r.Revisions("skill-9", "rules-1", {"case-a": "case-1"}))

    assert a.compare(batch(runs, batch_id="before"), after).mismatch == ()


def test_load_rates_split_by_language_and_held_out() -> None:
    results = [
        r.LoadRequestResult("a", "en", "load", False, loads=3, n=3, errored=0),
        r.LoadRequestResult("b", "vi", "load", True, loads=1, n=3, errored=0),
        r.LoadRequestResult("c", "en", "no-load", True, loads=1, n=2, errored=1),
        r.LoadRequestResult("d", "vi", "no-load", False, loads=0, n=0, errored=3),
    ]

    rates = a.load_rates(results)

    assert rates["all"]["all"]["should_load_rate"] == pytest.approx((1 + 1 / 3) / 2, abs=1e-4)
    assert rates["all"]["en"]["should_load_rate"] == 1.0
    assert rates["all"]["vi"]["should_load_rate"] == pytest.approx(1 / 3, abs=1e-4)
    assert rates["all"]["en"]["false_load_rate"] == 0.5
    assert rates["all"]["vi"]["false_load_rate"] is None  # its only request has no graded runs
    assert rates["held_out"]["all"]["should_load_rate"] == pytest.approx(1 / 3, abs=1e-4)
    assert rates["held_out"]["en"]["should_load_rate"] is None
