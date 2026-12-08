"""The campaign ledger and the budget gate (research R11, FR-019)."""

from __future__ import annotations

from pathlib import Path

import pytest

from vibe_evals import budget as b
from vibe_evals import records as r

CLI = "2.1.337"


def run(case: str, arm: str, cost: float, judge: float = 0.0, index: int = 1) -> r.RunRecord:
    return r.RunRecord(case=case, arm=arm, run_index=index, invocation="inv", graders=(), score=1.0,
                       turns=1, duration_s=1.0, cost_usd=cost, judge_cost_usd=judge, tokens=None,
                       subagents=0, error=None, isolation_ok=True)


def ledger(**overrides) -> r.CampaignLedger:
    fields = dict(id="c", confirmed_budget_usd=None, per_invocation_ceiling_usd=25.0, spent_usd=0.0,
                  selftest={"cli_version": CLI, "passed": True, "date": "2026-12-07",
                            "effort_thinking": {"C2": 163, "C3": 0}},
                  invocations=())
    fields.update(overrides)
    return r.CampaignLedger(**fields)


def test_a_new_ledger_has_no_confirmed_budget(tmp_path: Path) -> None:
    path = b.ledger_path(tmp_path, "2026-12-baseline-5.5")

    created = b.load_or_create(path, "2026-12-baseline-5.5")

    assert path == tmp_path / "evals" / "campaigns" / "2026-12-baseline-5.5.json"
    assert created.confirmed_budget_usd is None
    assert (created.spent_usd, created.per_invocation_ceiling_usd) == (0.0, 25.0)
    assert created.selftest is None and created.invocations == ()
    assert not path.exists()  # nothing is written until something is recorded
    b.save(path, created)
    assert b.load_or_create(path, "2026-12-baseline-5.5") == created


def test_a_non_pilot_invocation_needs_a_confirmed_budget() -> None:
    with pytest.raises(b.BudgetRefusal, match="budget --confirm") as error:
        b.authorize(ledger(), estimate_usd=1.0, is_pilot=False, cli_version=CLI)

    assert error.value.exit_code == 4
    b.authorize(ledger(), estimate_usd=1.0, is_pilot=True, cli_version=CLI)  # pilots may run


def test_estimate_is_the_pilot_cost_times_the_remaining_runs() -> None:
    # cost_usd already includes the judge's share (research R14).
    pilot = [run("a", "rules+skill", 0.11, 0.01), run("a", "rules", 0.2), run("b", "rules", 0.1, 0.05)]

    assert b.estimate(pilot, target_runs=3) == pytest.approx((0.11 + 0.2 + 0.1) * 2)
    assert b.estimate(pilot, target_runs=1) == 0.0


def test_estimate_uses_the_mean_of_runs_already_recorded() -> None:
    runs = [run("a", "rules", 0.1, index=1), run("a", "rules", 0.3, index=2)]

    assert b.estimate(runs, target_runs=3) == pytest.approx(0.2)


@pytest.mark.parametrize(("estimate", "refused"), [(0.6, True), (0.5, False)])
def test_refusal_when_the_estimate_exceeds_what_is_left(estimate: float, refused: bool) -> None:
    current = ledger(confirmed_budget_usd=10.0, spent_usd=9.5)

    if refused:
        with pytest.raises(b.BudgetRefusal):
            b.authorize(current, estimate_usd=estimate, is_pilot=False, cli_version=CLI)
    else:
        b.authorize(current, estimate_usd=estimate, is_pilot=False, cli_version=CLI)


@pytest.mark.parametrize(
    ("confirmed", "spent", "ceiling"),
    [(100.0, 0.0, 25.0), (10.0, 9.0, 1.0), (None, 3.0, 25.0)],
)
def test_ceiling_for_next(confirmed: float | None, spent: float, ceiling: float) -> None:
    assert b.ceiling_for_next(ledger(confirmed_budget_usd=confirmed, spent_usd=spent)) == pytest.approx(ceiling)


def test_no_ceiling_is_left_once_the_budget_is_spent() -> None:
    with pytest.raises(b.BudgetRefusal):
        b.ceiling_for_next(ledger(confirmed_budget_usd=10.0, spent_usd=10.0))


def test_pilots_count_toward_spent() -> None:
    after = b.record_invocation(ledger(), invocation_id="inv-1", skill="reporting", config="C2",
                                variant="rules", runs=1, cost_usd=0.3, status="partial")

    assert after.spent_usd == pytest.approx(0.3)
    assert after.invocations == ({"id": "inv-1", "skill": "reporting", "config": "C2",
                                  "variant": "rules", "runs": 1, "cost_usd": 0.3,
                                  "status": "partial"},)


@pytest.mark.parametrize(
    "selftest",
    [None,
     {"cli_version": "2.1.300", "passed": True, "date": "2026-11-01", "effort_thinking": {}},
     {"cli_version": CLI, "passed": False, "date": "2026-12-07", "effort_thinking": {}}],
)
@pytest.mark.parametrize("is_pilot", [True, False])
def test_paid_invocations_need_a_passed_selftest_for_this_cli(selftest: dict | None,
                                                              is_pilot: bool) -> None:
    current = ledger(selftest=selftest, confirmed_budget_usd=100.0)

    with pytest.raises(b.SelftestRequired, match="selftest") as error:
        b.authorize(current, estimate_usd=0.0, is_pilot=is_pilot, cli_version=CLI)

    assert error.value.exit_code == 3


def test_confirm_sets_the_budget_and_refuses_nonsense() -> None:
    assert b.confirm(ledger(), 350.0).confirmed_budget_usd == 350.0
    with pytest.raises(ValueError):
        b.confirm(ledger(), 0)


def test_record_selftest_replaces_the_block() -> None:
    after = b.record_selftest(ledger(selftest=None), cli_version=CLI, passed=True,
                              date="2026-12-07", effort_thinking={"C2": 163, "C3": 0}, cost_usd=0.04)

    assert after.selftest == {"cli_version": CLI, "passed": True, "date": "2026-12-07",
                              "effort_thinking": {"C2": 163, "C3": 0}}
    assert after.spent_usd == pytest.approx(0.04)
