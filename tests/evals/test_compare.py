"""The compare command: per-grader verdicts between two batches (US2, SC-006, FR-011)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

import cli
from test_records import make_batch, make_run
from vibe_evals import records as r

CASE = "after-action-review-upgrade-overrun"
GRADER = "01-four-question-order"
BEFORE_ID = "20261208T0218Z-C2-rules"
AFTER_ID = "20261209T0100Z-C2-rules"


def runs(arm: str, passes: int, n: int = 3) -> tuple[r.RunRecord, ...]:
    return tuple(
        make_run(case=CASE, arm=arm, run_index=index + 1,
                 graders=(r.GraderVerdict(GRADER, "pass" if index < passes else "fail", 1.0, None),))
        for index in range(n))


def write(repo: Path, batch: r.BatchRecord) -> Path:
    path = repo / "skills" / batch.skill / "evals" / "results" / f"{batch.batch_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    r.write_record(path, batch)
    return path


def before_and_after(repo: Path, **after_changes) -> tuple[r.BatchRecord, r.BatchRecord]:
    """A baseline, and the same skill after an edit that fixes the grader in the skill arm."""
    before = make_batch(batch_id=BEFORE_ID, runs=runs("rules", 3) + runs("rules+skill", 0))
    after = make_batch(batch_id=AFTER_ID, runs=runs("rules", 3) + runs("rules+skill", 3),
                       revisions=dataclasses.replace(before.revisions, skill="e" * 16))
    after = dataclasses.replace(after, **after_changes)
    write(repo, before)
    write(repo, after)
    return before, after


def compare(repo: Path, *args: str) -> int:
    return cli.main(["--repo-root", str(repo), "compare", *args])


def test_compare_prints_a_verdict_per_grader_arm_and_config(tmp_path: Path,
                                                            capsys: pytest.CaptureFixture[str]) -> None:
    before_and_after(tmp_path)

    assert compare(tmp_path, f"reporting/{BEFORE_ID}", f"reporting/{AFTER_ID}") == 0

    out = capsys.readouterr().out
    assert "reporting C2" in out
    lines = [line.split() for line in out.splitlines() if f"{CASE}/{GRADER}" in line]
    assert [CASE + "/" + GRADER, "rules+skill", "0/3", "->", "3/3", "improved"] in lines
    assert [CASE + "/" + GRADER, "rules", "3/3", "->", "3/3", "inconclusive"] in lines


def test_json_writes_the_comparison_for_a_pull_request(tmp_path: Path) -> None:
    before_and_after(tmp_path)
    target = tmp_path / "comparison.json"

    assert compare(tmp_path, f"reporting/{BEFORE_ID}", f"reporting/{AFTER_ID}", "--json", str(target)) == 0

    comparison = r.Comparison.from_dict(json.loads(target.read_text()))
    assert (comparison.before, comparison.after, comparison.mismatch) == (BEFORE_ID, AFTER_ID, ())
    assert {(v["arm"], v["verdict"]) for v in comparison.verdicts} == {
        ("rules+skill", "improved"), ("rules", "inconclusive")}
    assert comparison.summary["rules+skill"]["improved"] == 1


@pytest.mark.parametrize(("change", "field"), [
    ({"judge_model": "claude-opus-5"}, "judge_model"),
    ({"cli_version": "2.1.400"}, "cli_version"),
    ({"config": r.ConfigRef(id="C2", model="claude-sonnet-5-5", effort="low",
                            model_id="claude-sonnet-5-5")}, "config.effort"),
    ({"revisions": r.Revisions(skill="e" * 16, rules="f" * 16, cases={"case-a": "c" * 16})},
     "revisions.rules"),
    ({"status": "partial"}, "after.status"),
])
def test_a_provenance_mismatch_is_refused_with_the_field_named(tmp_path: Path, change: dict, field: str,
                                                              capsys: pytest.CaptureFixture[str]) -> None:
    before_and_after(tmp_path, **change)

    assert compare(tmp_path, f"reporting/{BEFORE_ID}", f"reporting/{AFTER_ID}") == 5

    captured = capsys.readouterr()
    assert field in captured.err
    assert "improved" not in captured.out  # no verdicts are given (FR-011)


def test_a_bare_batch_id_or_a_record_path_resolves(tmp_path: Path) -> None:
    _, after = before_and_after(tmp_path)
    after_path = tmp_path / "skills" / "reporting" / "evals" / "results" / f"{after.batch_id}.json"

    assert compare(tmp_path, BEFORE_ID, str(after_path)) == 0


def test_a_batch_id_shared_by_two_skills_must_name_its_skill(tmp_path: Path,
                                                            capsys: pytest.CaptureFixture[str]) -> None:
    # Every skill's T028 batch is 20261208T0218Z-C2-rules.
    before_and_after(tmp_path)
    write(tmp_path, make_batch(batch_id=BEFORE_ID, skill="tutoring"))

    assert compare(tmp_path, BEFORE_ID, f"reporting/{AFTER_ID}") == 1

    err = capsys.readouterr().err
    assert f"reporting/{BEFORE_ID}" in err and f"tutoring/{BEFORE_ID}" in err


def test_an_unknown_batch_is_an_input_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    before_and_after(tmp_path)

    assert compare(tmp_path, "reporting/20990101T0000Z-C2-rules", f"reporting/{AFTER_ID}") == 1

    assert "20990101T0000Z-C2-rules" in capsys.readouterr().err
