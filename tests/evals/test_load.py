"""Load tests: request sets, the generated vibe plugin, splitting, and `load` (spec Story 4)."""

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
from vibe_evals import runner
from vibe_evals import suites as s
from vibe_evals.configs import CONFIGS

CAMPAIGN = "2026-12-test"
# 7 of 18 (38.9%), covering en and vi, load and no-load.
HELD_OUT = {1, 2, 3, 5, 6, 8, 9}


def request_set(skill: str = "reporting", count: int = 18) -> dict:
    """A set that keeps rules 1-4: every third request is vi, odd ones should load."""
    return {"skill": skill, "requests": [
        {"id": f"rp-{i:02d}", "text": f"Write the status update for task {i}.",
         "lang": "vi" if i % 3 == 0 else "en", "expect": "load" if i % 2 else "no-load",
         "held_out": i in HELD_OUT}
        for i in range(1, count + 1)
    ]}


def write_set(repo: Path, data: dict, skill: str = "reporting") -> Path:
    path = repo / "skills" / skill / "evals" / "load" / "requests.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def commit(repo: Path) -> None:
    git("add", "-A", cwd=repo)
    git("-c", "user.name=test", "-c", "user.email=test@example.invalid",
        "commit", "-q", "-m", "request set", cwd=repo)


def by_id(data: dict) -> dict[str, dict]:
    return {req["id"]: req for req in data["requests"]}


# --- the request-set contract, rules 1-4 -------------------------------------

def fewer_than_16(data: dict) -> None:
    del data["requests"][15:]


def one_expect_only(data: dict) -> None:
    for req in data["requests"]:
        req["expect"] = "load"


def too_little_vi(data: dict) -> None:
    by_id(data)["rp-18"]["lang"] = "en"


def too_few_held_out(data: dict) -> None:
    for rid in ("rp-08", "rp-09"):
        by_id(data)[rid]["held_out"] = False


def held_out_without_vi(data: dict) -> None:
    for rid, held in (("rp-03", False), ("rp-06", False), ("rp-09", False),
                      ("rp-04", True), ("rp-07", True), ("rp-10", True)):
        by_id(data)[rid]["held_out"] = held


def duplicate_id(data: dict) -> None:
    data["requests"][1]["id"] = data["requests"][0]["id"]


def absolute_path(data: dict) -> None:
    data["requests"][0]["text"] = "Summarize what changed in /home/dev/project/notes.md"


def home_path(data: dict) -> None:
    data["requests"][0]["text"] = "Turn ~/notes.md into a status update"


@pytest.mark.parametrize(("break_rule", "rule"), [
    (fewer_than_16, "rule 1"), (one_expect_only, "rule 1"), (too_little_vi, "rule 1"),
    (too_few_held_out, "rule 2"), (held_out_without_vi, "rule 2"),
    (duplicate_id, "rule 3"),
    (absolute_path, "rule 4"), (home_path, "rule 4"),
])
def test_a_request_set_that_breaks_a_rule_is_refused(tmp_repo: Path, capsys: pytest.CaptureFixture[str],
                                                     break_rule, rule: str) -> None:
    data = request_set()
    break_rule(data)
    write_set(tmp_repo, data)

    assert cli.main(["--repo-root", str(tmp_repo), "--dry-run", "load", "reporting"]) == 1

    assert rule in capsys.readouterr().err


def test_a_valid_request_set_reads_back(tmp_repo: Path) -> None:
    path = write_set(tmp_repo, request_set())

    loaded = s.validate_request_set(path)

    assert loaded.skill == "reporting" and len(loaded.requests) == 18
    assert loaded.requests[2] == s.LoadRequest(id="rp-03", text="Write the status update for task 3.",
                                               lang="vi", expect="load", held_out=True)
    assert len(loaded.revision) == s.HASH_LENGTH


# --- the generated plugin ----------------------------------------------------

def built_plugin(tmp_repo: Path, tmp_path: Path, **kwargs) -> Path:
    request_sets = [s.validate_request_set(write_set(tmp_repo, request_set()))]
    return s.build_load_plugin(tmp_repo, request_sets, tmp_path / "out", **kwargs)


def grader_of(case_dir: Path) -> dict:
    [path] = (case_dir / "graders").glob("*.md")
    return s.parse_frontmatter(path.read_text(encoding="utf-8"))[0]


def test_the_load_plugin_lists_every_skill_and_holds_one_case_per_request(tmp_repo: Path,
                                                                          tmp_path: Path) -> None:
    plugin = built_plugin(tmp_repo, tmp_path)

    assert plugin.name == "vibe"
    assert json.loads((plugin / ".claude-plugin" / "plugin.json").read_text()) == {"name": "vibe"}
    assert sorted(path.name for path in (plugin / "skills").iterdir()) == ["giving-feedback", "reporting"]
    assert (plugin / "skills" / "reporting" / "SKILL.md").read_bytes() == (
        tmp_repo / "skills" / "reporting" / "SKILL.md").read_bytes()
    assert not (plugin / "skills" / "reporting" / "evals").exists()
    cases = sorted(path.name for path in (plugin / "evals").iterdir())
    assert len(cases) == 18 and cases[0] == "reporting--rp-01"

    load_case = plugin / "evals" / "reporting--rp-01"
    prompt, body = s.parse_frontmatter((load_case / "prompt.md").read_text(encoding="utf-8"))
    assert prompt == {"max_turns": s.LOAD_MAX_TURNS, "allowed_tools": ["Read", "Glob", "Grep", "Skill"]}
    assert body.strip() == "Write the status update for task 1."
    case_yaml = (load_case / "case.yaml").read_text(encoding="utf-8")
    assert json.loads(case_yaml.splitlines()[-1][len("execution: "):]) == {
        "append_system_prompt": s.rules_text(tmp_repo)}
    assert grader_of(load_case) == {"type": "tool_used", "tool": "Skill", "input_match": "vibe:reporting",
                                    "arm": "both", "min": 1}
    assert grader_of(plugin / "evals" / "reporting--rp-02") == {
        "type": "tool_used", "tool": "Skill", "input_match": "vibe:reporting", "arm": "both",
        "min": 0, "max": 0}


def test_held_out_only_limits_the_cases_to_held_out_requests(tmp_repo: Path, tmp_path: Path) -> None:
    plugin = built_plugin(tmp_repo, tmp_path, held_out_only=True)

    assert sorted(path.name for path in (plugin / "evals").iterdir()) == [
        f"reporting--rp-{i:02d}" for i in sorted(HELD_OUT)]


# --- splitting the aggregate -------------------------------------------------

def fixture_sets() -> dict[str, s.RequestSet]:
    def req(rid: str, lang: str, expect: str) -> s.LoadRequest:
        return s.LoadRequest(id=rid, text="t", lang=lang, expect=expect, held_out=False)
    return {
        "explaining": s.RequestSet("explaining", (req("ex-en-01", "en", "load"), req("ex-vi-01", "vi", "load"),
                                                  req("ex-en-02", "en", "no-load")), "a" * 16),
        "tutoring": s.RequestSet("tutoring", (req("tu-en-01", "en", "load"),), "b" * 16),
    }


def split_fixture(stub_claude: StubClaude, tmp_path: Path, plugin_skills: tuple[str, ...]) -> runner.LoadSplit:
    data = json.loads((FIXTURE_DIR / "aggregate-none.json").read_text())
    # The tutoring request loads explaining instead: a misrouting to diagnose.
    for tutoring_run in data["cases"][3]["arms"]["with"]:
        tutoring_run["tracePath"] = "trace-load-explaining.jsonl"
    stub_claude.respond({"aggregate": data})
    plugin = tmp_path / "vibe"
    plugin.mkdir()
    result = runner.invoke(plugin, CONFIGS["C2"], runs=3, ceiling=25.0, jobs=8, ablation="none")
    return runner.split_load(result.aggregate, fixture_sets(), invocation="load/b1",
                             expected_model="claude-sonnet-5-5", plugin_skills=plugin_skills)


def test_splitting_gives_one_result_per_request_and_reads_other_loads_from_traces(
        stub_claude: StubClaude, tmp_path: Path) -> None:
    split = split_fixture(stub_claude, tmp_path, ("explaining", "reporting", "tutoring"))

    ex = {req.id: req for req in split.results["explaining"]}
    assert (ex["ex-en-01"].loads, ex["ex-en-01"].n, ex["ex-en-01"].other_vibe_skills_loaded) == (3, 3, ())
    assert (ex["ex-vi-01"].loads, ex["ex-vi-01"].other_vibe_skills_loaded) == (2, ("tutoring",))
    # A no-load request's grader fails when the skill loads: one of three runs.
    assert (ex["ex-en-02"].expect, ex["ex-en-02"].loads, ex["ex-en-02"].n) == ("no-load", 1, 3)
    [tu] = split.results["tutoring"]
    assert (tu.loads, tu.n, tu.other_vibe_skills_loaded) == (0, 3, ("explaining",))
    assert split.cost_by_skill == pytest.approx({"explaining": 9 * 0.05, "tutoring": 3 * 0.05})
    assert "vibe:explaining" in split.listing and "dataviz" in split.listing
    assert split.problems == ()


def test_a_skill_missing_from_the_listing_is_a_problem(stub_claude: StubClaude, tmp_path: Path) -> None:
    split = split_fixture(stub_claude, tmp_path, ("explaining", "giving-feedback", "reporting", "tutoring"))

    assert any("giving-feedback" in problem for problem in split.problems)


# --- the load command --------------------------------------------------------

@pytest.fixture
def repo(tmp_repo: Path, stub_claude: StubClaude, monkeypatch: pytest.MonkeyPatch) -> Path:
    """tmp_repo with a committed request set for reporting and a passed self-test."""
    start = datetime(2026, 12, 8, 7, 0, tzinfo=timezone.utc)
    times = (start + timedelta(minutes=minute) for minute in range(1000))
    monkeypatch.setattr(cli, "_now", lambda: next(times))
    write_set(tmp_repo, request_set())
    commit(tmp_repo)
    path = b.ledger_path(tmp_repo, CAMPAIGN)
    b.save(path, b.record_selftest(b.load_or_create(path, CAMPAIGN), cli_version="2.1.337", passed=True,
                                   date="2026-12-08", effort_thinking={"C2": 163, "C3": 0}, cost_usd=0.0))
    return tmp_repo


def load_aggregate(runs: int, *, held_out_only: bool = False) -> dict:
    """The runner's answer for the reporting set: the skill loads exactly when it should."""
    data = {key: copy.deepcopy(value)
            for key, value in json.loads((FIXTURE_DIR / "aggregate-none.json").read_text()).items()
            if key != "cases"}
    data["cases"] = [{
        "name": f"reporting--{req['id']}", "dir": f"evals/reporting--{req['id']}", "runsPerCase": runs,
        "graders": [{"name": "loads-reporting", "type": "tool_used", "weight": 1, "config": {}}],
        "arms": {"with": [{
            "score": 1.0, "passed": True, "turns": 2, "durationSeconds": 9.0,
            "startedAt": "2026-12-08T07:00:00.000Z", "costUsd": 0.02, "judgeCostUsd": 0,
            "skippedPaidGraders": False, "error": None,
            "tracePath": "trace-load-reporting.jsonl" if req["expect"] == "load" else "trace-load-quiet.jsonl",
            "graders": [{"name": "loads-reporting", "passed": True, "weight": 1,
                         "explanation": "Skill called", "withOnly": False, "scored": True}],
        } for _ in range(runs)]},
    } for req in request_set()["requests"] if req["held_out"] or not held_out_only]
    return data


def load(repo: Path, *args: str) -> int:
    return cli.main(["--repo-root", str(repo), "--campaign", CAMPAIGN, "--config", "C2", *args])


def load_records(repo: Path) -> list[r.LoadRecord]:
    return [r.read_record(path) for path in
            sorted((repo / "skills" / "reporting" / "evals" / "load" / "results").glob("*.json"))]


def option(argv: list[str], name: str) -> str:
    return argv[argv.index(name) + 1]


def test_dry_run_validates_and_prints_without_spending(tmp_repo: Path, stub_claude: StubClaude,
                                                       capsys: pytest.CaptureFixture[str]) -> None:
    write_set(tmp_repo, request_set())  # uncommitted: a dry run is the free edit-and-check loop

    assert cli.main(["--repo-root", str(tmp_repo), "--dry-run", "load", "reporting"]) == 0

    out = capsys.readouterr().out
    assert "reporting: 18 requests" in out and "--concurrency 8" in out and "--ablation none" in out
    assert stub_claude.calls == []


def test_pilot_then_budget_then_load_completes_the_batch(repo: Path, stub_claude: StubClaude,
                                                         capsys: pytest.CaptureFixture[str]) -> None:
    stub_claude.respond({"aggregate": load_aggregate(1)}, {"aggregate": load_aggregate(2)})

    assert load(repo, "load", "reporting", "--runs", "1") == 0
    [pilot] = load_records(repo)
    assert (pilot.kind, pilot.status, pilot.status_reason) == ("load", "partial", "pilot (1 of 3 runs)")
    assert pilot.batch_id == "20261208T0700Z-C2-load"
    argv = stub_claude.calls[0]["argv"]
    assert (option(argv, "--ablation"), option(argv, "--runs"), option(argv, "--concurrency")) == ("none", "1", "8")
    entry = b.load_or_create(b.ledger_path(repo, CAMPAIGN), CAMPAIGN).invocations[-1]
    assert (entry["load"], entry["status"]) == (["reporting"], "partial")

    assert load(repo, "load", "reporting") == 4  # no confirmed budget yet
    assert cli.main(["--repo-root", str(repo), "--campaign", CAMPAIGN, "budget", "--confirm", "10"]) == 0
    assert load(repo, "load", "reporting") == 0

    full = load_records(repo)[-1]
    assert (full.status, full.supersedes, full.runs_per_request) == ("valid", pilot.batch_id, 3)
    assert option(stub_claude.calls[1]["argv"], "--runs") == "2"
    assert {(req.expect, req.loads, req.n) for req in full.requests} == {("load", 3, 3), ("no-load", 0, 3)}
    assert full.aggregates["all"]["all"]["should_load_rate"] == 1.0
    assert full.aggregates["all"]["all"]["false_load_rate"] == 0.0
    assert full.revisions == pilot.revisions and set(full.revisions) == {"skills", "rules", "request_set"}
    assert full.cost_usd == pytest.approx(18 * 3 * 0.02)


def test_held_out_only_completes_the_held_out_part_of_a_full_pilot(
        repo: Path, stub_claude: StubClaude, capsys: pytest.CaptureFixture[str]) -> None:
    # The verdict on a description change reads the held-out requests, so only
    # they need the full run count; the pilot already ran them once.
    stub_claude.respond({"aggregate": load_aggregate(1)}, {"aggregate": load_aggregate(2, held_out_only=True)})
    assert load(repo, "load", "reporting", "--runs", "1") == 0
    [pilot] = load_records(repo)
    assert cli.main(["--repo-root", str(repo), "--campaign", CAMPAIGN, "budget", "--confirm", "10"]) == 0

    assert load(repo, "load", "reporting", "--held-out-only") == 0

    done = load_records(repo)[-1]
    assert (done.status, done.held_out_only, done.supersedes, done.runs_per_request) == (
        "valid", True, pilot.batch_id, 3)
    assert option(stub_claude.calls[1]["argv"], "--runs") == "2"
    assert sorted(req.id for req in done.requests) == [f"rp-{i:02d}" for i in sorted(HELD_OUT)]
    assert {req.n for req in done.requests} == {3}
    assert done.cost_usd == pytest.approx(18 * 0.02 + len(HELD_OUT) * 2 * 0.02)

    # The held-out batch cannot stand in for the requests it never ran.
    assert load(repo, "load", "reporting") == 1
    assert "ran only the held-out requests" in capsys.readouterr().err


def test_a_paid_load_refuses_an_uncommitted_request_set(repo: Path, stub_claude: StubClaude,
                                                        capsys: pytest.CaptureFixture[str]) -> None:
    data = request_set()
    data["requests"][0]["text"] = "Write the status update for the release."
    write_set(repo, data)

    assert load(repo, "load", "reporting", "--runs", "1") == 1

    assert "skills/reporting/evals/load/requests.json" in capsys.readouterr().err
    assert stub_claude.calls == []
