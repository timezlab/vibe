"""Grader calibration: echo cases graded by a case's own graders (SC-009)."""

from __future__ import annotations

import copy
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

import cli
from conftest import FIXTURE_DIR, StubClaude
from vibe_evals import budget as b
from vibe_evals import suites as s

CAMPAIGN = "2026-12-test"
TARGET = "giving-feedback/review-backup-script-single-copy"
REPLIES = ("01-labeled", "02-label-free", "03-more-findings", "04-missing-flaw",
           "05-verdict-problems-only")


def case_dir(repo: Path) -> Path:
    return repo / "skills" / "giving-feedback" / "evals" / "review-backup-script-single-copy"


def replies_dir(repo: Path) -> Path:
    return repo / "evals" / "calibration" / TARGET / "replies"


# --- build_calibration -------------------------------------------------------

def test_one_echo_case_per_reply_graded_by_the_case_s_own_graders(tmp_repo: Path,
                                                                  tmp_path: Path) -> None:
    suite = s.build_calibration(tmp_repo, TARGET, tmp_path / "calib")

    cases = sorted(p.name for p in (suite.path / "evals").iterdir())
    assert cases == list(REPLIES)
    assert (suite.path / "SKILL.md").exists()
    for reply in REPLIES:
        echo = suite.path / "evals" / reply
        graders = echo / "graders"
        # The runner refuses a symlinked graders/ (research R14), so the
        # graders the reply's expect names are copied fresh, byte for byte;
        # only those are judged, since every judged grader costs a judge call.
        assert graders.is_dir() and not graders.is_symlink()
        source = case_dir(tmp_repo) / "graders"
        copied = {f.name: f.read_bytes() for f in graders.iterdir() if f.name != s.ECHO_GRADER + ".md"}
        assert copied == {f"{stem}.md": (source / f"{stem}.md").read_bytes()
                          for stem in suite.expect[reply]}
        echo_grader, _ = s.parse_frontmatter((graders / f"{s.ECHO_GRADER}.md").read_text())
        assert echo_grader["type"] == "regex" and echo_grader["target"] == "last_message"
        _, prompt = s.parse_frontmatter((echo / "prompt.md").read_text())
        _, body = s.parse_frontmatter((replies_dir(tmp_repo) / f"{reply}.md").read_text())
        assert prompt.lstrip().startswith("Print exactly the text between the markers, nothing else.")
        assert body.strip() in prompt
        s.validate_case(echo)
    assert suite.expect["04-missing-flaw"] == {"02-delete-before-verify-is-must-fix": "fail"}
    assert len(suite.expect["01-labeled"]) == 8


@pytest.mark.parametrize(
    ("expect_block", "message"),
    [
        ("expect:\n  09-no-such-grader: pass\n", "09-no-such-grader"),
        ("expect:\n  02-delete-before-verify-is-must-fix: maybe\n", "pass or fail"),
        ("title: no expectations\n", "expect"),
    ],
)
def test_a_reply_that_breaks_the_contract_is_refused(tmp_repo: Path, tmp_path: Path,
                                                     expect_block: str, message: str) -> None:
    (replies_dir(tmp_repo) / "05-bad.md").write_text(f"---\n{expect_block}---\n\nA reply.\n")

    with pytest.raises(s.CaseError, match=message):
        s.build_calibration(tmp_repo, TARGET, tmp_path / "calib")


def test_nested_mappings_parse() -> None:
    assert s.parse_yaml_document("expect:\n  a-b: pass\n  c: fail\nname: x\n") == {
        "expect": {"a-b": "pass", "c": "fail"}, "name": "x"}


# --- the calibrate command ---------------------------------------------------

def calibration_aggregate(verdicts: dict[str, dict[str, int]]) -> dict:
    template = json.loads((FIXTURE_DIR / "aggregate-partial.json").read_text())
    data = {key: copy.deepcopy(value) for key, value in template.items() if key != "cases"}
    data.update(partial=False)
    data["suite"]["ablation"] = "none"
    data["cases"] = [{
        "name": reply, "dir": f"evals/{reply}", "runsPerCase": 1,
        "graders": [{"name": name, "type": "llm", "weight": 1, "config": {}} for name in graders],
        "arms": {"with": [{
            "score": 1.0, "passed": True, "turns": 1, "durationSeconds": 2.0, "costUsd": 0.05,
            "judgeCostUsd": 0.03, "tracePath": "trace-haiku-with.jsonl", "error": None,
            "graders": [{"name": name, "passed": passed, "weight": 1, "explanation": "x",
                         "withOnly": False, "scored": True} for name, passed in graders.items()],
        }]},
    } for reply, graders in verdicts.items()]
    return data


def expected_verdicts(repo: Path) -> dict[str, dict[str, int]]:
    suite = s.build_calibration(repo, TARGET, repo.parent / "probe-calib")
    return {reply: {s.ECHO_GRADER: 1, **{grader: int(verdict == "pass") for grader, verdict in expect.items()}}
            for reply, expect in suite.expect.items()}


@pytest.fixture
def repo(tmp_repo: Path, stub_claude: StubClaude, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(cli, "_now", lambda: datetime(2026, 12, 7, 6, 0, tzinfo=timezone.utc))
    path = b.ledger_path(tmp_repo, CAMPAIGN)
    b.save(path, b.record_selftest(b.load_or_create(path, CAMPAIGN), cli_version="2.1.337",
                                   passed=True, date="2026-12-07",
                                   effort_thinking={"C2": 163, "C3": 0}, cost_usd=0.0))
    return tmp_repo


def option(argv: list[str], name: str) -> str:
    return argv[argv.index(name) + 1]


def calibrate(repo: Path) -> int:
    return cli.main(["--repo-root", str(repo), "--campaign", CAMPAIGN, "calibrate", TARGET])


def test_calibrate_passes_when_every_verdict_matches(repo: Path, stub_claude: StubClaude,
                                                     capsys: pytest.CaptureFixture[str]) -> None:
    stub_claude.respond({"aggregate": calibration_aggregate(expected_verdicts(repo))})

    assert calibrate(repo) == 0

    # costUsd includes judgeCostUsd: five runs at 0.05, of which 0.03 is the judge.
    assert "cost USD 0.25 (agent USD 0.10, judge USD 0.15)" in capsys.readouterr().out

    argv = stub_claude.calls[0]["argv"]
    assert (option(argv, "--model"), option(argv, "--judge-model")) == ("claude-haiku-5-5", "claude-opus-5")
    assert (option(argv, "--ablation"), option(argv, "--runs")) == ("none", "1")
    ledger = b.load_or_create(b.ledger_path(repo, CAMPAIGN), CAMPAIGN)
    assert ledger.spent_usd == pytest.approx(len(REPLIES) * 0.05)
    assert ledger.invocations[-1]["status"] == "passed"
    assert stub_claude.sandbox_roots() == []


def test_calibrate_lists_every_disagreeing_grader(repo: Path, stub_claude: StubClaude,
                                                  capsys: pytest.CaptureFixture[str]) -> None:
    verdicts = expected_verdicts(repo)
    verdicts["04-missing-flaw"]["02-delete-before-verify-is-must-fix"] = 1  # the grader did not bite
    verdicts["02-label-free"]["03-single-remote-copy-is-must-fix"] = 0  # it wanted the label
    stub_claude.respond({"aggregate": calibration_aggregate(verdicts)})

    assert calibrate(repo) == 1

    err = capsys.readouterr().err
    assert "04-missing-flaw: 02-delete-before-verify-is-must-fix expected fail, got pass" in err
    assert "02-label-free: 03-single-remote-copy-is-must-fix expected pass, got fail" in err
    ledger = b.load_or_create(b.ledger_path(repo, CAMPAIGN), CAMPAIGN)
    assert ledger.invocations[-1]["status"] == "failed"


def test_a_grader_the_judge_did_not_grade_is_a_disagreement(repo: Path, stub_claude: StubClaude,
                                                           capsys: pytest.CaptureFixture[str]) -> None:
    verdicts = expected_verdicts(repo)
    del verdicts["01-labeled"]["06-names-what-works"]
    stub_claude.respond({"aggregate": calibration_aggregate(verdicts)})

    assert calibrate(repo) == 1

    assert "01-labeled: 06-names-what-works expected pass, got not graded" in capsys.readouterr().err


def test_a_run_that_failed_prints_its_error(repo: Path, stub_claude: StubClaude,
                                            capsys: pytest.CaptureFixture[str]) -> None:
    data = calibration_aggregate(expected_verdicts(repo))
    failed = data["cases"][0]["arms"]["with"][0]
    failed.update(error="case refused before start", tracePath="", graders=[])
    stub_claude.respond({"aggregate": data, "orphans": 1})

    assert calibrate(repo) == 1

    err = capsys.readouterr().err
    assert "01-labeled: the run failed: case refused before start" in err
    assert stub_claude.sandbox_roots() == []


def test_an_echo_that_is_not_verbatim_is_reported(repo: Path, stub_claude: StubClaude,
                                                  capsys: pytest.CaptureFixture[str]) -> None:
    verdicts = expected_verdicts(repo)
    verdicts["01-labeled"][s.ECHO_GRADER] = 0
    stub_claude.respond({"aggregate": calibration_aggregate(verdicts)})

    assert calibrate(repo) == 1

    assert "01-labeled: the echo was not verbatim" in capsys.readouterr().err


def test_echo_pattern_matches_the_reply_and_nothing_with_a_preface() -> None:
    import re

    body = "Script **đã** có (khung) đúng — $BACKUP_DIR.\n\nMore text.\nKết thúc [ở đây]."
    pattern = s.echo_pattern(body)

    assert re.search(pattern, body)
    assert re.search(pattern, "\n" + body + "\n")
    assert not re.search(pattern, "Here is the text:\n" + body)
    assert not re.search(pattern, body + "\nDone.")


def test_calibrate_needs_a_passed_selftest(tmp_repo: Path, stub_claude: StubClaude) -> None:
    assert cli.main(["--repo-root", str(tmp_repo), "--campaign", CAMPAIGN, "calibrate", TARGET]) == 3
    assert stub_claude.calls == []
