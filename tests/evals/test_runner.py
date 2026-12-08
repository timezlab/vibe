"""The runner adapter: argv, effort, trace parsing, isolation, cleanup, preflight."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import FIXTURE_DIR, StubClaude
from vibe_evals import runner
from vibe_evals import suites
from vibe_evals.configs import CONFIGS
from vibe_evals.records import Tokens


@pytest.fixture
def variant_dir(tmp_repo: Path, tmp_path: Path) -> Path:
    return suites.build_variant(tmp_repo / "skills" / "reporting", "rules", tmp_path / "variant",
                                repo_root=tmp_repo)


def option(argv: list[str], name: str) -> str:
    return argv[argv.index(name) + 1]


def invoke_and_parse(variant_dir: Path, variant: str = "rules", **kwargs) -> runner.Parsed:
    result = runner.invoke(variant_dir, CONFIGS["C2"], runs=3, ceiling=25.0, jobs=4, **kwargs)
    return runner.parse(result.aggregate, variant, invocation="inv-1",
                        expected_model="claude-sonnet-5-5", plugin_name=variant_dir.name)


# --- invoke ------------------------------------------------------------------

def test_invoke_builds_the_runner_argv_and_sets_effort(stub_claude: StubClaude, variant_dir: Path,
                                                       tmp_repo: Path) -> None:
    result = runner.invoke(variant_dir, CONFIGS["C2"], runs=3, ceiling=25.0, jobs=4)

    call = stub_claude.calls[0]
    argv = call["argv"]
    assert argv[:3] == ["plugin", "eval", str(variant_dir)]
    for flag in ("--no-publish", "--trust-plugin", "--keep-temp"):
        assert flag in argv
    assert option(argv, "--judge-model") == "claude-opus-5"
    assert option(argv, "--model") == "claude-sonnet-5-5"
    assert option(argv, "--runs") == "3"
    assert option(argv, "--concurrency") == "4"
    assert option(argv, "--max-cost-usd") == "25.00"
    assert option(argv, "--threshold") == "0"
    assert option(argv, "--ablation") == "with-without"
    for flag in ("--scaffold", "--allow-tools", "--case"):
        assert flag not in argv
    outputs = [Path(option(argv, flag)) for flag in ("--json", "--output-dir", "--report")]
    assert len({path.parent if path.suffix else path for path in outputs}) == 1
    assert all(tmp_repo not in path.parents and variant_dir not in path.parents for path in outputs)
    assert not any(path.exists() for path in outputs)  # the temporary outputs are removed
    assert call["effort"] == "high"
    assert result.exit_code == 0
    assert [case["name"] for case in result.aggregate["cases"]] == ["case-a", "case-b"]


def test_scaffold_case_filter_and_tool_grants_only_when_asked(stub_claude: StubClaude,
                                                              variant_dir: Path) -> None:
    runner.invoke(variant_dir, CONFIGS["C3"], runs=1, ceiling=3.5, jobs=1, case_glob="case-a",
                  allow_tools=("Write", "Bash(pytest:*)"), scaffold=True)

    call = stub_claude.calls[0]
    argv = call["argv"]
    assert "--scaffold" in argv
    assert option(argv, "--case") == "case-a"
    start = argv.index("--allow-tools") + 1
    assert argv[start:start + 2] == ["Write", "Bash(pytest:*)"]
    assert argv[start + 2].startswith("--")  # the variadic list is closed by another option
    assert option(argv, "--max-cost-usd") == "3.50"
    assert call["effort"] == "low"


def test_tool_grants_union_the_gated_tools_of_the_cases() -> None:
    cases = [
        suites.CaseInfo("a", ("Read", "Write"), ("Write",), False, False),
        suites.CaseInfo("b", ("Write", "Bash(pytest:*)"), ("Write", "Bash(pytest:*)"), True, False),
    ]

    assert runner.allow_tools_for(cases) == ("Write", "Bash(pytest:*)")
    assert runner.allow_tools_for([]) == ()


def test_cli_version_comes_from_the_installed_claude(stub_claude: StubClaude) -> None:
    assert runner.cli_version() == "2.1.337"


# --- parse -------------------------------------------------------------------

def test_parse_maps_arms_and_reads_each_trace(stub_claude: StubClaude, variant_dir: Path) -> None:
    parsed = invoke_and_parse(variant_dir)

    by_key = {(run.case, run.arm, run.run_index): run for run in parsed.runs}
    assert len(parsed.runs) == 12
    assert {(run.case, run.arm) for run in parsed.runs} == {
        ("case-a", "rules+skill"), ("case-a", "rules"), ("case-b", "rules+skill"), ("case-b", "rules")}
    assert sorted(i for (c, a, i) in by_key if (c, a) == ("case-a", "rules")) == [1, 2, 3]

    with_run, without_run = by_key[("case-a", "rules+skill", 1)], by_key[("case-a", "rules", 1)]
    assert with_run.tokens == Tokens(input=12, output=800, thinking=120, cache_read=20000, cache_write=6000)
    assert without_run.tokens.thinking == 40
    assert (with_run.subagents, without_run.subagents) == (1, 0)
    assert (with_run.cost_usd, with_run.judge_cost_usd, with_run.turns) == (0.1, 0.01, 4)
    assert with_run.invocation == "inv-1"
    verdicts = {g.name: g.verdict for g in with_run.graders}
    assert verdicts == {"g1": "pass", "g2": "pass", "g3": "pass"}
    assert {g.name: g.verdict for g in without_run.graders}["g1"] == "fail"
    assert with_run.graders[0].explanation == "g1: met; the reply quotes <sandbox>/home/cwd/answer.md"
    assert all(run.isolation_ok for run in parsed.runs)
    assert parsed.model_ids == ("claude-sonnet-5-5",)
    assert parsed.builtins == {"plugins": ["cc-plugin-agents-md", "cc-plugin-privacy"],
                               "skills": ["code-review", "dataviz", "debug"]}
    assert parsed.cli_version == "2.1.337"
    assert not parsed.partial
    # A run's costUsd already includes its judgeCostUsd (the 2.1.337 runner
    # returns cost_usd: agent + judge; research R14), so the total adds
    # costUsd alone. The errored run cost nothing.
    assert parsed.cost_usd == pytest.approx(11 * 0.1)


def test_norules_variant_maps_to_skill_and_bare(stub_claude: StubClaude, variant_dir: Path) -> None:
    parsed = invoke_and_parse(variant_dir, variant="norules")

    assert {run.arm for run in parsed.runs} == {"skill", "bare"}


def test_an_errored_run_marks_every_case_grader_errored(stub_claude: StubClaude,
                                                        variant_dir: Path) -> None:
    parsed = invoke_and_parse(variant_dir)

    errored = [run for run in parsed.runs if run.error]
    assert len(errored) == 1
    assert errored[0].case == "case-b"
    assert [(g.name, g.verdict) for g in errored[0].graders] == [("h1", "errored")]
    assert errored[0].tokens is None
    assert errored[0].isolation_ok


def test_runs_are_counted_from_the_arms_not_runs_per_case(stub_claude: StubClaude,
                                                          variant_dir: Path) -> None:
    stub_claude.respond({"aggregate": "aggregate-partial.json", "exit": 2})

    result = runner.invoke(variant_dir, CONFIGS["C2"], runs=1, ceiling=1.0, jobs=1)
    parsed = runner.parse(result.aggregate, "rules", invocation="inv-1",
                          expected_model="claude-sonnet-5-5", plugin_name=variant_dir.name)

    assert result.exit_code == 2
    assert parsed.partial
    assert sorted((run.arm, run.run_index) for run in parsed.runs) == [("rules", 1), ("rules+skill", 1)]


def test_a_judge_failure_is_an_errored_grade_and_with_only_graders_skip_the_without_arm(
        stub_claude: StubClaude, variant_dir: Path) -> None:
    aggregate = json.loads((FIXTURE_DIR / "aggregate-partial.json").read_text())
    case = aggregate["cases"][0]
    case["arms"]["with"][0]["graders"][1]["passed"] = None
    case["arms"]["without"][0]["graders"][2].update({"withOnly": True, "scored": False, "passed": None})
    stub_claude.respond({"aggregate": aggregate})

    parsed = invoke_and_parse(variant_dir)

    runs = {run.arm: run for run in parsed.runs}
    assert [g.verdict for g in runs["rules+skill"].graders] == ["pass", "errored", "pass"]
    assert [g.name for g in runs["rules"].graders] == ["g1", "g2"]


# --- isolation ---------------------------------------------------------------

def init_event(trace: str, root: Path, plugin: str = "reporting") -> dict:
    line = (FIXTURE_DIR / trace).read_text().splitlines()[0]
    for key, value in (("{ROOT}", str(root)), ("{PLUGIN_PATH}", f"/x/{plugin}"), ("{PLUGIN}", plugin)):
        line = line.replace(key, value)
    return json.loads(line)


def isolation_notes(init: dict, root: Path, *, is_with_arm: bool) -> tuple[str, ...]:
    return runner.check_isolation(init, is_with_arm=is_with_arm, plugin_name="reporting",
                                  expected_model="claude-sonnet-5-5", sandbox_root=root)


def test_clean_init_events_pass(tmp_path: Path) -> None:
    root = tmp_path / "claude-eval-abc"

    assert isolation_notes(init_event("trace-with.jsonl", root), root, is_with_arm=True) == ()
    assert isolation_notes(init_event("trace-without.jsonl", root), root, is_with_arm=False) == ()


@pytest.mark.parametrize(
    ("trace", "is_with_arm", "mutate", "expected"),
    [
        ("trace-isolation-leak.jsonl", False, None, "memory"),
        ("trace-with.jsonl", True,
         lambda e: e["plugins"].append({"name": "someones-plugin", "path": "/p", "source": "x@market"}),
         "someones-plugin"),
        ("trace-with.jsonl", False, None, "reporting"),  # the skill under test in a without arm
        ("trace-without.jsonl", True, None, "not listed"),  # a with arm that lost the skill
        ("trace-with.jsonl", True, lambda e: e.update(model="claude-opus-5-5"), "model"),
    ],
)
def test_isolation_failures_are_named(tmp_path: Path, trace: str, is_with_arm: bool, mutate,
                                      expected: str) -> None:
    root = tmp_path / "claude-eval-abc"
    init = init_event(trace, root)
    if mutate:
        mutate(init)

    notes = isolation_notes(init, root, is_with_arm=is_with_arm)

    assert notes
    assert any(expected in note for note in notes)


def test_a_leaking_run_is_marked_in_the_parsed_batch(stub_claude: StubClaude, variant_dir: Path) -> None:
    stub_claude.respond({"aggregate": "aggregate-isolation-leak.json"})

    parsed = invoke_and_parse(variant_dir)

    leaking = [run for run in parsed.runs if not run.isolation_ok]
    assert [(run.case, run.arm, run.run_index) for run in leaking] == [("case-a", "rules", 1)]
    assert leaking[0].isolation_notes


# --- cleanup -----------------------------------------------------------------

def test_cleanup_removes_exactly_the_batch_roots(stub_claude: StubClaude, variant_dir: Path) -> None:
    decoy = stub_claude.sandbox_parent / "claude-eval-decoy"
    decoy.mkdir()
    parsed = invoke_and_parse(variant_dir)
    assert len(stub_claude.sandbox_roots()) == 12  # 11 traced runs + the decoy

    removed = runner.cleanup(parsed.trace_paths, runner.allowed_sandbox_parent())

    assert removed == 11
    assert stub_claude.sandbox_roots() == [decoy]


def test_cleanup_also_removes_announced_roots_that_no_run_points_at(stub_claude: StubClaude,
                                                                    variant_dir: Path) -> None:
    stub_claude.respond({"aggregate": "aggregate-ablation.json", "orphans": 2})

    result = runner.invoke(variant_dir, CONFIGS["C2"], runs=3, ceiling=25.0, jobs=4)

    assert len(stub_claude.sandbox_roots()) == 13  # 11 traced runs + 2 that never started
    assert len(result.kept_roots) == 13
    removed = runner.cleanup(runner.trace_paths(result.aggregate), runner.allowed_sandbox_parent(),
                             kept_roots=result.kept_roots)
    assert removed == 13
    assert stub_claude.sandbox_roots() == []


def test_an_announced_root_outside_the_temp_dir_is_refused(stub_claude: StubClaude,
                                                           tmp_path: Path) -> None:
    elsewhere = tmp_path / "claude-eval-abc"
    elsewhere.mkdir()

    with pytest.raises(runner.CleanupError):
        runner.cleanup((), runner.allowed_sandbox_parent(), kept_roots=(str(elsewhere),))
    assert elsewhere.exists()


@pytest.mark.parametrize("bad", ["wrong-name", "outside"])
def test_cleanup_refuses_any_other_path_before_deleting(stub_claude: StubClaude, variant_dir: Path,
                                                        tmp_path: Path, bad: str) -> None:
    parsed = invoke_and_parse(variant_dir)
    if bad == "wrong-name":
        root = stub_claude.sandbox_parent / "project"
    else:
        root = tmp_path / "elsewhere" / "claude-eval-abc"
    (root / "out").mkdir(parents=True)
    trace = root / "out" / "trace.jsonl"
    trace.write_text("{}\n")

    with pytest.raises(runner.CleanupError):
        runner.cleanup((*parsed.trace_paths, str(trace)), runner.allowed_sandbox_parent())

    assert trace.exists()
    assert len(stub_claude.sandbox_roots()) == 11  # nothing was deleted


# --- preflight ---------------------------------------------------------------

def sandboxed_case() -> suites.CaseInfo:
    return suites.CaseInfo("t", ("Bash(pytest:*)",), ("Bash(pytest:*)",), True, False)


@pytest.mark.parametrize("missing", ["bwrap", "socat"])
def test_preflight_names_the_missing_sandbox_tool(monkeypatch: pytest.MonkeyPatch, missing: str,
                                                  stub_claude: StubClaude) -> None:
    real_which = runner.shutil.which
    monkeypatch.setattr(runner.shutil, "which", lambda name: None if name == missing else real_which(name) or name)
    monkeypatch.setattr(runner.sys, "platform", "linux")

    with pytest.raises(runner.PreflightError, match="sudo apt install bubblewrap socat") as error:
        runner.preflight([sandboxed_case()])

    assert missing in str(error.value)
    assert error.value.exit_code == 6


def test_preflight_passes_when_no_case_needs_the_sandbox(monkeypatch: pytest.MonkeyPatch,
                                                         stub_claude: StubClaude) -> None:
    monkeypatch.setattr(runner.shutil, "which", lambda name: None if name in ("bwrap", "socat") else name)

    runner.preflight([suites.CaseInfo("r", ("Read",), (), False, False)])


def test_preflight_needs_claude_on_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", "")

    with pytest.raises(runner.PreflightError, match="claude"):
        runner.preflight([])
