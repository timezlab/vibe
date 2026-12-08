"""End-to-end CLI runs against the stub runner (contracts/cli.md, quickstart.md)."""

from __future__ import annotations

import copy
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import cli
from conftest import FIXTURE_DIR, StubClaude, git
from vibe_evals import budget as b
from vibe_evals import records as r
from vibe_evals import selftest as st

CAMPAIGN = "2026-12-test"
# The fixture's cases renamed to the reporting suite's real cases.
CASE_NAMES = {"case-a": "after-action-review-upgrade-overrun",
              "case-b": "task-report-unspecified-choices"}
CASE_A, CASE_B = CASE_NAMES["case-a"], CASE_NAMES["case-b"]


def aggregate(runs: slice, fixture: str = "aggregate-ablation.json", **top) -> dict:
    data = json.loads((FIXTURE_DIR / fixture).read_text())
    for case in data["cases"]:
        case["name"] = CASE_NAMES[case["name"]]
        case["arms"] = {arm: arm_runs[runs] for arm, arm_runs in case["arms"].items()}
    data.update(top)
    return data


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> None:
    start = datetime(2026, 12, 7, 5, 0, tzinfo=timezone.utc)
    times = (start + timedelta(minutes=minute) for minute in range(1000))
    monkeypatch.setattr(cli, "_now", lambda: next(times))


@pytest.fixture
def repo(tmp_repo: Path, stub_claude: StubClaude, clock: None) -> Path:
    """tmp_repo whose campaign ledger already holds a passed self-test."""
    path = b.ledger_path(tmp_repo, CAMPAIGN)
    ledger = b.record_selftest(b.load_or_create(path, CAMPAIGN), cli_version="2.1.337", passed=True,
                               date="2026-12-07", effort_thinking={"C2": 163, "C3": 0}, cost_usd=0.0)
    b.save(path, ledger)
    return tmp_repo


def main(repo: Path, *args: str) -> int:
    return cli.main(["--repo-root", str(repo), "--campaign", CAMPAIGN, *args])


def pilot(repo: Path) -> int:
    return main(repo, "--config", "C2", "pilot", "reporting", "--variant", "rules")


def run(repo: Path, *extra: str) -> int:
    return main(repo, *extra, "--config", "C2", "run", "reporting", "--variant", "rules")


def batch_records(repo: Path) -> list[r.BatchRecord]:
    return [r.read_record(path)
            for path in sorted((repo / "skills" / "reporting" / "evals" / "results").glob("*.json"))]


def ledger(repo: Path) -> r.CampaignLedger:
    return b.load_or_create(b.ledger_path(repo, CAMPAIGN), CAMPAIGN)


def option(argv: list[str], name: str) -> str:
    return argv[argv.index(name) + 1]


# --- pilot, budget, run ------------------------------------------------------

def test_pilot_records_a_partial_batch_and_run_waits_for_a_budget(repo: Path,
                                                                  stub_claude: StubClaude) -> None:
    stub_claude.respond({"aggregate": aggregate(slice(0, 1))})

    assert pilot(repo) == 0

    [record] = batch_records(repo)
    assert (record.status, record.status_reason) == ("partial", "pilot (1 of 3 runs)")
    assert record.batch_id == "20261207T0500Z-C2-rules"
    assert (record.config.model_id, record.config.effort, record.variant) == ("claude-sonnet-5-5", "high", "rules")
    assert len(record.runs) == 4 and record.runs_per_case == 3
    # Each fixture run's costUsd (0.1) already includes its judge (research R14).
    assert ledger(repo).spent_usd == pytest.approx(4 * 0.1)
    assert option(stub_claude.calls[0]["argv"], "--runs") == "1"

    assert run(repo) == 4
    assert len(stub_claude.calls) == 1


def test_runs_the_runner_reports_as_failed_are_not_recorded(repo: Path, stub_claude: StubClaude,
                                                             capsys: pytest.CaptureFixture[str]) -> None:
    # The T026 pilot: the Pro plan's usage limit ended every later run at once,
    # ungraded, and the runner exited 1 even at --threshold 0 (research R14).
    limit = "exit 1: You've hit your 5-hour limit · resets 12:40pm (UTC)"
    data = aggregate(slice(0, 1))
    for case in data["cases"]:
        for arm_runs in case["arms"].values():
            for failed in arm_runs:
                failed.update(error=limit, graders=[], costUsd=0.02, judgeCostUsd=0.0)
    stub_claude.respond({"aggregate": data, "exit": 1})

    assert main(repo, "--config", "C2", "pilot", "reporting", "--variant", "both") == 7

    assert batch_records(repo) == []
    assert len(stub_claude.calls) == 1  # the next invocation would fail the same way
    entry = ledger(repo).invocations[-1]
    assert entry["status"] == "failed"
    assert ledger(repo).spent_usd == pytest.approx(4 * 0.02)  # the spend is still recorded
    err = capsys.readouterr().err
    assert "5-hour limit" in err and "nothing was recorded" in err


def test_save_aggregates_keeps_what_the_judge_saw_outside_the_repo(repo: Path, stub_claude: StubClaude,
                                                                   tmp_path: Path) -> None:
    # T028's spot-check reads the judged text (`evidence`); the run's own
    # output is deleted with its sandbox, so the aggregate is copied first.
    data = aggregate(slice(0, 1))
    data["cases"][0]["arms"]["with"][0]["graders"][0]["evidence"] = "Báo cáo: đã xong."
    stub_claude.respond({"aggregate": data})
    saved = tmp_path / "aggregates"

    assert main(repo, "--save-aggregates", str(saved), "--config", "C2", "pilot", "reporting",
                "--variant", "rules") == 0

    [kept] = saved.glob("*.json")
    assert "reporting" in kept.name
    assert "Báo cáo: đã xong." in kept.read_text(encoding="utf-8")


def test_save_aggregates_refuses_a_directory_inside_the_repo(repo: Path, stub_claude: StubClaude) -> None:
    # Saved aggregates hold absolute paths and whole replies; they must never be committed.
    assert main(repo, "--save-aggregates", str(repo / "kept"), "--config", "C2", "pilot", "reporting",
                "--variant", "rules") == 1
    assert stub_claude.calls == []


def test_run_completes_the_pilot_into_one_valid_batch(repo: Path, stub_claude: StubClaude) -> None:
    stub_claude.respond({"aggregate": aggregate(slice(0, 1))}, {"aggregate": aggregate(slice(1, 3))})
    assert pilot(repo) == 0
    assert main(repo, "budget", "--confirm", "10") == 0

    assert run(repo) == 0

    first, full = batch_records(repo)
    assert full.status == "valid", full.status_reason
    assert full.supersedes == first.batch_id
    assert full.runs_per_case == 3
    indexes: dict[tuple[str, str], list[int]] = {}
    for record_run in full.runs:
        indexes.setdefault((record_run.case, record_run.arm), []).append(record_run.run_index)
    assert {key: sorted(value) for key, value in indexes.items()} == {
        (case, arm): [1, 2, 3] for case in (CASE_A, CASE_B) for arm in ("rules", "rules+skill")}
    assert len(full.invocations) == 2 and full.invocations[0] == first.invocations[0]
    assert full.analysis and full.analysis["graders"]
    argv = stub_claude.calls[1]["argv"]
    assert option(argv, "--runs") == "2"
    assert option(argv, "--max-cost-usd") == "9.60"  # min(25, 10 - 0.40 spent)
    assert ledger(repo).spent_usd == pytest.approx(4 * 0.1 + 7 * 0.1)

    status = git("status", "--porcelain", "--untracked-files=all", cwd=repo).splitlines()
    assert sorted(line[3:] for line in status) == sorted([
        f"evals/campaigns/{CAMPAIGN}.json",
        f"skills/reporting/evals/results/{first.batch_id}.json",
        f"skills/reporting/evals/results/{full.batch_id}.json",
    ])
    assert stub_claude.sandbox_roots() == []  # every kept root was removed


def test_a_run_whose_provenance_differs_from_its_pilot_is_invalid(repo: Path,
                                                                  stub_claude: StubClaude) -> None:
    stub_claude.respond({"aggregate": aggregate(slice(0, 1))},
                        {"aggregate": aggregate(slice(1, 3), claudeVersion="2.1.400")})
    assert pilot(repo) == 0
    assert main(repo, "budget", "--confirm", "10") == 0

    assert run(repo) == 3

    full = batch_records(repo)[-1]
    assert full.status == "invalid"
    assert "cli_version" in full.status_reason
    assert full.analysis is None


def test_an_isolation_failure_makes_the_batch_invalid(repo: Path, stub_claude: StubClaude) -> None:
    stub_claude.respond({"aggregate": aggregate(slice(0, 1), fixture="aggregate-isolation-leak.json")})

    assert pilot(repo) == 3

    [record] = batch_records(repo)
    assert record.status == "invalid"
    assert "isolation" in record.status_reason
    assert ledger(repo).invocations[-1]["status"] == "invalid"


def test_a_ceiling_hit_is_recorded_partial(repo: Path, stub_claude: StubClaude) -> None:
    stub_claude.respond({"aggregate": aggregate(slice(0, 1), partial=True), "exit": 2})

    assert pilot(repo) == 2

    [record] = batch_records(repo)
    assert record.status == "partial"
    assert "ceiling" in record.status_reason


def test_pilot_needs_a_passed_selftest(tmp_repo: Path, stub_claude: StubClaude, clock: None) -> None:
    assert pilot(tmp_repo) == 3
    assert stub_claude.calls == []


def test_a_baseline_on_a_dirty_skill_tree_is_refused(repo: Path, stub_claude: StubClaude,
                                                     capsys: pytest.CaptureFixture[str]) -> None:
    skill_md = repo / "skills" / "reporting" / "SKILL.md"
    skill_md.write_text(skill_md.read_text() + "\nedited\n")

    assert pilot(repo) == 1

    assert stub_claude.calls == []
    assert "skills/reporting/SKILL.md" in capsys.readouterr().err


def test_dry_run_prints_the_plan_and_writes_nothing(repo: Path, stub_claude: StubClaude,
                                                    capsys: pytest.CaptureFixture[str]) -> None:
    stub_claude.respond({"aggregate": aggregate(slice(0, 1))})
    assert pilot(repo) == 0
    assert main(repo, "budget", "--confirm", "10") == 0
    ledger_text = b.ledger_path(repo, CAMPAIGN).read_text()
    status = git("status", "--porcelain", "--untracked-files=all", cwd=repo)
    capsys.readouterr()

    assert run(repo, "--dry-run") == 0

    out = capsys.readouterr().out
    assert "claude plugin eval" in out and "--runs 2" in out
    assert "estimate" in out and "0.80" in out  # 4 pilot runs x USD 0.10 x 2 more runs
    assert len(stub_claude.calls) == 1
    assert b.ledger_path(repo, CAMPAIGN).read_text() == ledger_text
    assert git("status", "--porcelain", "--untracked-files=all", cwd=repo) == status


def test_budget_without_confirm_prints_the_ledger(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(repo, "budget") == 0

    out = capsys.readouterr().out
    assert "spent" in out and "not confirmed" in out


# --- report ------------------------------------------------------------------

def test_report_lists_flagged_graders_first(repo: Path, stub_claude: StubClaude,
                                            capsys: pytest.CaptureFixture[str]) -> None:
    stub_claude.respond({"aggregate": aggregate(slice(0, 1))}, {"aggregate": aggregate(slice(1, 3))})
    assert pilot(repo) == 0
    assert main(repo, "budget", "--confirm", "10") == 0
    assert run(repo) == 0
    capsys.readouterr()

    assert cli.main(["--repo-root", str(repo), "report", "reporting"]) == 0

    out = capsys.readouterr().out
    unflagged = out.index(f"{CASE_A}/g1")
    for flagged in (f"{CASE_A}/g2", f"{CASE_A}/g3", f"{CASE_B}/h1"):
        assert out.index(flagged) < unflagged, flagged
    assert "C2" in out and "valid" in out


def bare_trace(data: dict) -> dict:
    """A norules aggregate whose bare arm read 5,200 fewer tokens: the rules' size (research R14)."""
    for case in data["cases"]:
        for bare_run in case["arms"]["without"]:
            bare_run["tracePath"] = "trace-bare.jsonl"
    return data


def report_line(out: str, case_grader: str) -> str:
    return next(line for line in out.splitlines() if case_grader in line)


def test_report_with_both_variants_prints_three_deltas_and_the_rules_token_cost(
        repo: Path, stub_claude: StubClaude, capsys: pytest.CaptureFixture[str]) -> None:
    # --variant both runs norules first, then rules.
    stub_claude.respond({"aggregate": bare_trace(aggregate(slice(0, 1)))}, {"aggregate": aggregate(slice(0, 1))},
                        {"aggregate": bare_trace(aggregate(slice(1, 3)))}, {"aggregate": aggregate(slice(1, 3))})
    assert main(repo, "--config", "C2", "pilot", "reporting", "--variant", "both") == 0
    assert main(repo, "budget", "--confirm", "10") == 0
    assert main(repo, "--config", "C2", "run", "reporting", "--variant", "both") == 0
    capsys.readouterr()

    assert cli.main(["--repo-root", str(repo), "report", "reporting"]) == 0

    out = capsys.readouterr().out
    line = report_line(out, f"{CASE_A}/g1")
    # The fixture's g1 passes only in the runner's "with" arm.
    for arm in ("bare 0/3", "skill 3/3", "rules 0/3", "rules+skill 3/3"):
        assert arm in line
    for delta in ("rules_over_bare: no change", "skill_over_rules: changed up", "skill_over_bare: changed up"):
        assert delta in line
    assert "—" not in out
    # input 12 + cache_read 20,000 + cache_write 6,000 in the rules arm, 800 in the bare arm.
    assert f"rules token cost per run: {CASE_A} +5200, {CASE_B} +5200" in out


@pytest.mark.parametrize(("field", "value", "joined"), [
    ("judge_model", "claude-sonnet-5", False),
    # rules_over_bare, the one delta across the two batches, compares arms that see no skill.
    ("revisions", {"skill": "e" * 16}, True),
])
def test_report_joins_the_variants_only_when_their_judging_matches(
        repo: Path, stub_claude: StubClaude, capsys: pytest.CaptureFixture[str],
        field: str, value: object, joined: bool) -> None:
    stub_claude.respond({"aggregate": bare_trace(aggregate(slice(0, 1)))}, {"aggregate": aggregate(slice(0, 1))},
                        {"aggregate": bare_trace(aggregate(slice(1, 3)))}, {"aggregate": aggregate(slice(1, 3))})
    assert main(repo, "--config", "C2", "pilot", "reporting", "--variant", "both") == 0
    assert main(repo, "budget", "--confirm", "10") == 0
    assert main(repo, "--config", "C2", "run", "reporting", "--variant", "both") == 0
    [norules_path] = [path for path in (repo / "skills" / "reporting" / "evals" / "results").glob("*-C2-norules.json")
                      if r.read_record(path).status == "valid"]
    data = json.loads(norules_path.read_text())
    data[field] = {**data[field], **value} if isinstance(value, dict) else value
    norules_path.write_text(json.dumps(data))
    capsys.readouterr()

    assert cli.main(["--repo-root", str(repo), "report", "reporting"]) == 0

    out = capsys.readouterr().out
    assert ("variant=norules+rules" in out) is joined
    assert ("differ in judge_model" in out) is (not joined)


def test_report_with_one_variant_marks_the_missing_deltas(repo: Path, stub_claude: StubClaude,
                                                          capsys: pytest.CaptureFixture[str]) -> None:
    stub_claude.respond({"aggregate": aggregate(slice(0, 1))}, {"aggregate": aggregate(slice(1, 3))})
    assert pilot(repo) == 0
    assert main(repo, "budget", "--confirm", "10") == 0
    assert run(repo) == 0
    capsys.readouterr()

    assert cli.main(["--repo-root", str(repo), "report", "reporting"]) == 0

    out = capsys.readouterr().out
    line = report_line(out, f"{CASE_A}/g1")
    assert "rules_over_bare: —" in line and "skill_over_bare: —" in line
    assert "skill_over_rules: changed up" in line
    assert "rules token cost per run: —" in out


def test_report_without_a_valid_batch_says_so(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["--repo-root", str(repo), "report", "reporting"]) == 0

    assert "no valid batch" in capsys.readouterr().out


# --- selftest ----------------------------------------------------------------

def selftest_aggregate(case: str, arms: dict[str, list[tuple[str, dict[str, int]]]],
                       ablation: str = "with-without") -> dict:
    template = json.loads((FIXTURE_DIR / "aggregate-partial.json").read_text())
    data = {key: copy.deepcopy(value) for key, value in template.items() if key != "cases"}
    data["partial"] = False
    data["suite"]["ablation"] = ablation
    grader_names = list(next(iter(arms.values()))[0][1])
    data["cases"] = [{
        "name": case, "dir": f"evals/{case}", "runsPerCase": 3,
        "graders": [{"name": name, "type": "regex", "weight": 1, "config": {}} for name in grader_names],
        "arms": {
            arm: [{"score": 1.0, "passed": True, "turns": 1, "durationSeconds": 3.0,
                   "costUsd": 0.005, "judgeCostUsd": 0.0, "tracePath": trace, "error": None,
                   "graders": [{"name": name, "passed": passed, "weight": 1, "explanation": "x",
                                "withOnly": False, "scored": True}
                               for name, passed in verdicts.items()]}
                  for trace, verdicts in runs]
            for arm, runs in arms.items()
        },
    }]
    return data


def canaries(rules: int, skill: int, global_: int = 0) -> dict[str, int]:
    return {"01-rules-canary": rules, "02-skill-canary": skill, "03-global-canary": global_}


def selftest_responses(norules_with: dict[str, int] | None = None) -> list[dict]:
    isolation = "isolation"
    return [
        {"aggregate": selftest_aggregate(isolation, {
            "with": [("trace-haiku-with.jsonl", norules_with or canaries(0, 1))],
            "without": [("trace-haiku-without.jsonl", canaries(0, 0))]})},
        {"aggregate": selftest_aggregate(isolation, {
            "with": [("trace-haiku-with.jsonl", canaries(1, 1))],
            "without": [("trace-haiku-without.jsonl", canaries(1, 0))]})},
        {"aggregate": selftest_aggregate("effort", {"with": [("trace-with.jsonl", {"answer": 1})]},
                                         ablation="none")},
        {"aggregate": selftest_aggregate("effort", {"with": [("trace-with-low.jsonl", {"answer": 1})]},
                                         ablation="none")},
    ]


def test_selftest_passes_and_unlocks_paid_runs(tmp_repo: Path, stub_claude: StubClaude,
                                              clock: None) -> None:
    stub_claude.respond(*selftest_responses())

    assert main(tmp_repo, "selftest") == 0

    selftest = ledger(tmp_repo).selftest
    assert selftest == {"cli_version": "2.1.337", "passed": True, "date": "2026-12-07",
                        "effort_thinking": {"C2": 120, "C3": 0}}
    assert ledger(tmp_repo).spent_usd == pytest.approx(6 * 0.005)
    calls = stub_claude.calls
    assert [Path(call["argv"][2]).name for call in calls] == ["probe-skill"] * 4
    assert [option(call["argv"], "--case") for call in calls] == ["isolation", "isolation", "effort", "effort"]
    assert [option(call["argv"], "--model") for call in calls] == [
        "claude-haiku-5-5", "claude-haiku-5-5", "claude-sonnet-5-5", "claude-sonnet-5-5"]
    assert [call["effort"] for call in calls] == [None, None, "high", "low"]
    assert [option(call["argv"], "--ablation") for call in calls] == [
        "with-without", "with-without", "none", "none"]
    assert stub_claude.sandbox_roots() == []


def test_selftest_fails_loudly_on_a_leak(tmp_repo: Path, stub_claude: StubClaude, clock: None,
                                         capsys: pytest.CaptureFixture[str]) -> None:
    stub_claude.respond(*selftest_responses(norules_with=canaries(1, 1)))

    assert main(tmp_repo, "selftest") == 3

    assert ledger(tmp_repo).selftest["passed"] is False
    assert "rules canary" in capsys.readouterr().err


def isolation_run(arm: str, verdicts: dict[str, int], *, isolation_ok: bool = True,
                  errored: tuple[str, ...] = ()) -> r.RunRecord:
    graders = tuple(r.GraderVerdict(name, "errored" if name in errored else ("pass" if passed else "fail"), 1.0)
                    for name, passed in verdicts.items())
    return r.RunRecord(case="isolation", arm=arm, run_index=1, invocation="i", graders=graders,
                       score=1.0, turns=1, duration_s=1.0, cost_usd=0.0, judge_cost_usd=0.0,
                       tokens=None, subagents=0, error=None, isolation_ok=isolation_ok)


def clean_isolation() -> dict[str, list[r.RunRecord]]:
    return {
        "norules": [isolation_run("skill", canaries(0, 1)), isolation_run("bare", canaries(0, 0))],
        "rules": [isolation_run("rules+skill", canaries(1, 1)), isolation_run("rules", canaries(1, 0))],
    }


def test_selftest_checks_pass_on_a_clean_result() -> None:
    assert st.failures(clean_isolation(), {"C2": 163, "C3": 0}) == []


@pytest.mark.parametrize(
    ("variant", "index", "run_record", "effort", "expected"),
    [
        ("norules", 0, isolation_run("skill", canaries(1, 1)), None, "rules canary"),
        ("rules", 1, isolation_run("rules", canaries(0, 0)), None, "rules canary"),
        ("norules", 1, isolation_run("bare", canaries(0, 1)), None, "skill canary"),
        ("rules", 0, isolation_run("rules+skill", canaries(1, 0)), None, "skill canary"),
        ("rules", 1, isolation_run("rules", canaries(1, 0, 1)), None, "global canary"),
        ("norules", 1, isolation_run("bare", canaries(0, 0), isolation_ok=False), None, "isolation"),
        ("norules", 1, isolation_run("bare", canaries(0, 0), errored=("02-skill-canary",)), None, "not judged"),
        (None, None, None, {"C2": 40, "C3": 40}, "effort"),
        (None, None, None, {"C2": 40, "C3": None}, "effort"),
    ],
)
def test_selftest_checks_name_each_failure(variant, index, run_record, effort, expected: str) -> None:
    isolation = clean_isolation()
    if variant:
        isolation[variant][index] = run_record

    found = st.failures(isolation, effort or {"C2": 163, "C3": 0})

    assert any(expected in failure for failure in found), found
