"""Record shapes, the privacy sanitizer, and the append-only writer (FR-002–FR-004)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from vibe_evals import records as r


def make_run(**overrides) -> r.RunRecord:
    fields = dict(
        case="case-a", arm="rules+skill", run_index=1, invocation="inv-1",
        graders=(r.GraderVerdict("g1", "pass", 1.0, "met"),
                 r.GraderVerdict("g2", "errored", 1.0, None)),
        score=0.5, turns=4, duration_s=42.5, cost_usd=0.1, judge_cost_usd=0.01,
        tokens=r.Tokens(input=12, output=800, thinking=120, cache_read=20000, cache_write=6000),
        subagents=1, error=None, isolation_ok=True, isolation_notes=(),
    )
    fields.update(overrides)
    return r.RunRecord(**fields)


def make_batch(**overrides) -> r.BatchRecord:
    fields = dict(
        schema=1, batch_id="20261207T0505Z-C2-rules", kind="behavior", skill="reporting",
        config=r.ConfigRef(id="C2", model="claude-sonnet-5-5", effort="high", model_id="claude-sonnet-5-5"),
        variant="rules", judge_model="claude-sonnet-5", cli_version="2.1.337",
        revisions=r.Revisions(skill="a" * 16, rules="b" * 16, cases={"case-a": "c" * 16}),
        builtins={"skills": ["dataviz"], "plugins": ["cc-plugin-privacy"]},
        runs_per_case=3, runs=(make_run(),), status="valid", status_reason=None,
        analysis={"graders": []}, limitations=("rules via system prompt",),
        ledger="2026-12-baseline-5.5", created_at="2026-12-07T05:05:00Z",
        supersedes=None, invocations=("inv-1",),
    )
    fields.update(overrides)
    return r.BatchRecord(**fields)


def test_batch_record_round_trips_through_json() -> None:
    batch = make_batch()

    assert r.record_from_json(r.to_json(batch)) == batch


def test_load_record_round_trips_through_json() -> None:
    load = r.LoadRecord(
        schema=1, batch_id="20261207T0505Z-C2-load", kind="load", skill="explaining",
        config=r.ConfigRef(id="C2", model="claude-sonnet-5-5", effort="high", model_id="claude-sonnet-5-5"),
        judge_model="claude-sonnet-5", cli_version="2.1.337",
        revisions={"skills": "a" * 16, "rules": "b" * 16, "request_set": "d" * 16},
        listing=("vibe:explaining", "vibe:tutoring"), held_out_only=False, runs_per_request=3,
        requests=(r.LoadRequestResult(id="ex-en-01", lang="en", expect="load", held_out=False,
                                      loads=3, n=3, errored=0, other_vibe_skills_loaded=()),),
        aggregates={"all": {}}, cost_usd=0.15, status="valid", status_reason=None, limitations=(),
        ledger="2026-12-baseline-5.5", created_at="2026-12-07T05:05:00Z",
        supersedes="20261207T0500Z-C2-load", invocations=("load/20261207T0500Z-C2-load",),
    )

    assert r.record_from_json(r.to_json(load)) == load


def test_comparison_and_ledger_round_trip() -> None:
    comparison = r.Comparison(before="b1", after="b2", mismatch=("judge_model",),
                              verdicts=(), summary={})
    ledger = r.CampaignLedger(id="2026-12-baseline-5.5", confirmed_budget_usd=None,
                              per_invocation_ceiling_usd=25.0, spent_usd=0.0,
                              selftest=None, invocations=())

    assert r.Comparison.from_dict(json.loads(r.to_json(comparison))) == comparison
    assert r.CampaignLedger.from_dict(json.loads(r.to_json(ledger))) == ledger


@pytest.mark.parametrize(
    ("value", "pattern_class"),
    [
        ("see /home/someone/project", "absolute path"),
        ("/Users/someone/x", "absolute path"),
        ("kept at /tmp/claude-eval-abc123/out", "absolute path"),
        ("root claude-eval-abc123", "sandbox root"),
        ("mail someone@example.com", "email address"),
        ("key sk-ant-abcdefghijklmnopqrstu", "api key"),
        ("token ghp_abcdefghijklmnopqrstuvwxyz0123", "github token"),
    ],
)
def test_sanitizer_refuses_identifying_or_secret_strings(value: str, pattern_class: str) -> None:
    batch = make_batch(runs=(make_run(graders=(r.GraderVerdict("g1", "pass", 1.0, value),)),))

    with pytest.raises(r.SanitizeError) as error:
        r.sanitize(batch)

    message = str(error.value)
    assert pattern_class in message
    assert "runs[0].graders[0].explanation" in message
    assert value not in message  # never echo what was found


def test_sanitizer_refuses_the_operator_user_name(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r.getpass, "getuser", lambda: "quokkasmith")
    batch = make_batch(status_reason="pilot run by Quokkasmith")

    with pytest.raises(r.SanitizeError, match="user name"):
        r.sanitize(batch)


def test_sanitizer_accepts_repo_relative_paths_and_placeholders() -> None:
    explanation = "graded skills/reporting/evals/x and rules/common/security.md in <sandbox>/home/cwd"
    batch = make_batch(runs=(make_run(graders=(r.GraderVerdict("g1", "pass", 1.0, explanation),)),))

    r.sanitize(batch)  # does not raise


def test_explanations_are_trimmed_to_500_characters() -> None:
    assert len(r.trim_explanation("x" * 2000)) == 500
    assert r.trim_explanation(None) is None
    assert r.trim_explanation("short") == "short"


def test_writer_refuses_to_overwrite_a_record(tmp_path: Path) -> None:
    path = tmp_path / "results" / "20261207T0505Z-C2-rules.json"
    r.write_record(path, make_batch())

    with pytest.raises(r.RecordExistsError):
        r.write_record(path, make_batch())

    text = path.read_text()
    assert text.endswith("\n")
    assert json.loads(text)["batch_id"] == "20261207T0505Z-C2-rules"


def test_writer_sanitizes_before_writing(tmp_path: Path) -> None:
    path = tmp_path / "x.json"

    with pytest.raises(r.SanitizeError):
        r.write_record(path, make_batch(status_reason="see /home/someone"))
    assert not path.exists()


def test_batch_id_format() -> None:
    now = datetime(2026, 12, 7, 5, 5, 59, tzinfo=timezone.utc)

    assert r.make_batch_id(now, "C2", "rules") == "20261207T0505Z-C2-rules"
