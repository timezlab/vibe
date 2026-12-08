"""Variant generation, case validation, the frontmatter parser, and revisions."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from conftest import git
from vibe_evals import suites as s

CANARY = "VIBE-RULES-CANARY-0001"


def tree(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def without_records(files: dict[str, bytes]) -> dict[str, bytes]:
    """A skill tree minus its record folders (results/, load/), which variants leave out."""
    prefixes = tuple(f"evals/{folder}/" for folder in s.RECORD_DIRS)
    return {k: v for k, v in files.items() if not k.startswith(prefixes)}


def expected_rules_text(repo: Path) -> str:
    files = [repo / "rules" / "README.md", *sorted((repo / "rules" / "common").glob("*.md"))]
    blocks = [
        f"Contents of {f.relative_to(repo)} (project instructions, checked into the codebase):\n\n"
        f"{f.read_text().rstrip()}"
        for f in files
    ]
    return "\n\n".join(blocks)


def write_case(root: Path, prompt_frontmatter: str, graders: dict[str, str] | None = None,
               case_yaml: str = 'schema_version: "1.1"\nname: c\n') -> Path:
    case = root / "c"
    (case / "graders").mkdir(parents=True)
    (case / "case.yaml").write_text(case_yaml)
    (case / "prompt.md").write_text(f"---\n{prompt_frontmatter}---\n\nDo the thing.\n")
    for name, frontmatter in (graders or {"01-g.md": "type: llm\nfocus: trace\nweight: 1\n"}).items():
        (case / "graders" / name).write_text(f"---\n{frontmatter}---\n\nA claim.\n")
    return case


# --- build_variant -----------------------------------------------------------

def test_norules_variant_is_a_copy_named_after_the_skill(tmp_repo: Path, tmp_path: Path) -> None:
    skill = tmp_repo / "skills" / "reporting"
    record = skill / "evals" / "results" / "20261207T0505Z-C2-rules.json"
    record.parent.mkdir(parents=True)
    record.write_text("{}\n")

    out = s.build_variant(skill, "norules", tmp_path / "v", repo_root=tmp_repo)

    assert out == tmp_path / "v" / "reporting"
    assert tree(out) == without_records(tree(skill))


def test_rules_variant_appends_the_rules_to_each_case_yaml(tmp_repo: Path, tmp_path: Path) -> None:
    skill = tmp_repo / "skills" / "reporting"

    out = s.build_variant(skill, "rules", tmp_path / "v", repo_root=tmp_repo)

    source, built = without_records(tree(skill)), tree(out)
    assert built.keys() == source.keys()
    case_yamls = [k for k in source if k.endswith("/case.yaml")]
    assert len(case_yamls) == 2
    for key in source:
        if key not in case_yamls:
            assert built[key] == source[key], key
    for key in case_yamls:
        original = source[key].decode()
        text = built[key].decode()
        assert text.startswith(original)
        last_line = text[len(original):]
        assert last_line.startswith("execution: ") and last_line.endswith("\n")
        assert last_line.count("\n") == 1
        mapping = json.loads(last_line[len("execution: "):])
        assert mapping == {"append_system_prompt": expected_rules_text(tmp_repo)}


def test_rules_canary_is_one_final_line(tmp_repo: Path, tmp_path: Path) -> None:
    skill = tmp_repo / "skills" / "reporting"

    assert s.rules_text(tmp_repo, rules_canary=CANARY) == expected_rules_text(tmp_repo) + "\n\n" + CANARY
    out = s.build_variant(skill, "rules", tmp_path / "v", repo_root=tmp_repo, rules_canary=CANARY)
    case_yaml = next(out.glob("evals/*/case.yaml")).read_text()
    assert json.loads(case_yaml.splitlines()[-1][len("execution: "):])["append_system_prompt"].endswith(
        "\n" + CANARY)


def test_a_case_that_sets_execution_is_refused(tmp_repo: Path, tmp_path: Path) -> None:
    skill = tmp_repo / "skills" / "reporting"
    case_yaml = next(skill.glob("evals/*/case.yaml"))
    case_yaml.write_text(case_yaml.read_text() + "execution:\n  model: haiku\n")

    with pytest.raises(s.CaseError, match="execution"):
        s.build_variant(skill, "rules", tmp_path / "v", repo_root=tmp_repo)
    assert not (tmp_path / "v" / "reporting").exists()


def test_an_unknown_variant_is_refused(tmp_repo: Path, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="variant"):
        s.build_variant(tmp_repo / "skills" / "reporting", "both", tmp_path / "v", repo_root=tmp_repo)


# --- validate_case -----------------------------------------------------------

def test_the_existing_reporting_cases_validate(tmp_repo: Path) -> None:
    cases = s.case_dirs(tmp_repo / "skills" / "reporting")

    infos = [s.validate_case(case) for case in cases]

    assert [info.name for info in infos] == [
        "after-action-review-upgrade-overrun", "task-report-unspecified-choices"]
    # No existing case needs a shell, so none needs the runner's sandbox (T021).
    assert not any(info.needs_sandbox or info.needs_scaffold for info in infos)


def test_a_required_tool_missing_from_allowed_tools_is_refused(tmp_path: Path) -> None:
    case = write_case(tmp_path, "allowed_tools: [Read]\n",
                      {"01-spawns.md": "type: tool_used\ntool: Agent\nmin: 1\narm: both\n"})

    with pytest.raises(s.CaseError, match="Agent"):
        s.validate_case(case)


def test_a_forbidding_tool_grader_needs_no_grant(tmp_path: Path) -> None:
    case = write_case(tmp_path, "allowed_tools: [Read]\n",
                      {"01-no-bash.md": "type: tool_used\ntool: Bash\nmin: 0\nmax: 0\narm: both\n"})

    info = s.validate_case(case)

    assert not info.needs_sandbox


def test_file_exists_needs_write_or_edit(tmp_path: Path) -> None:
    case = write_case(tmp_path, "allowed_tools: [Read, Grep]\n",
                      {"01-file.md": "type: file_exists\npath: answer.md\n"})

    with pytest.raises(s.CaseError, match="Write"):
        s.validate_case(case)


def test_a_negative_file_check_needs_no_write_tool(tmp_path: Path) -> None:
    case = write_case(tmp_path, "allowed_tools: [Read]\n",
                      {"01-no-file.md": "type: file_exists\npath: answer.md\nexists: false\n"})

    assert s.validate_case(case).gated_tools == ()


def test_shell_tools_need_the_sandbox_and_gated_tools_are_collected(tmp_path: Path) -> None:
    case = write_case(tmp_path, "allowed_tools: [Read, Write, \"Bash(pytest:*)\", mcp__x__y]\n")

    info = s.validate_case(case)

    assert info.needs_sandbox
    assert info.gated_tools == ("Write", "Bash(pytest:*)", "mcp__x__y")


def test_scaffold_and_fixtures(tmp_path: Path) -> None:
    case = write_case(tmp_path, "allowed_tools: [Read]\n")
    (case / "fixtures").mkdir()
    (case / "fixtures" / "change.diff").write_text("diff\n")

    with pytest.raises(s.CaseError, match="scaffold.sh"):
        s.validate_case(case)

    (case / "scaffold.sh").write_text('#!/bin/sh\ncp -R "$(dirname "$0")/fixtures/." .\n')
    # The runner runs only a declared script; an undeclared one leaves the
    # workspace empty without an error (T053 pilot, 2026-12-08).
    with pytest.raises(s.CaseError, match="context.scaffold_script"):
        s.validate_case(case)

    with (case / "case.yaml").open("a") as case_yaml:
        case_yaml.write("context:\n  scaffold_script: scaffold.sh\n")
    assert s.validate_case(case).needs_scaffold


def test_prompt_md_may_not_set_the_system_prompt(tmp_path: Path) -> None:
    case = write_case(tmp_path, "allowed_tools: [Read]\nappend_system_prompt: hi\n")

    with pytest.raises(s.CaseError, match="append_system_prompt"):
        s.validate_case(case)


# --- frontmatter -------------------------------------------------------------

def test_frontmatter_parser_reads_the_constructs_vibe_uses() -> None:
    text = (
        "---\n"
        "# a comment\n"
        'schema_version: "1.1"\n'
        "name: some-case  # trailing comment\n"
        "max_turns: 20\n"
        "weight: 0.5\n"
        "passed: true\n"
        "nothing: null\n"
        "single: 'it''s'\n"
        'tools: [Read, "Bash(git:*)", Write]\n'
        "block_list:\n"
        "  - one\n"
        "  - two\n"
        "expected_outcome: |\n"
        "  line one\n"
        "\n"
        "  line two\n"
        "folded: >-\n"
        "  a\n"
        "  b\n"
        "pattern: '\\d+ (primes)?'\n"
        "---\n"
        "body\n"
    )

    data, body = s.parse_frontmatter(text)

    assert data == {
        "schema_version": "1.1", "name": "some-case", "max_turns": 20, "weight": 0.5,
        "passed": True, "nothing": None, "single": "it's",
        "tools": ["Read", "Bash(git:*)", "Write"], "block_list": ["one", "two"],
        "expected_outcome": "line one\n\nline two\n", "folded": "a b",
        "pattern": "\\d+ (primes)?",
    }
    assert body == "body\n"


def test_case_yaml_without_delimiters_parses() -> None:
    data = s.parse_yaml_document('schema_version: "1.1"\nname: x\n')

    assert data == {"schema_version": "1.1", "name": "x"}


@pytest.mark.parametrize(
    "construct",
    [
        "items:\n  - key: value\n",
        "flow: {a: 1}\n",
        "anchor: &a value\n",
        "alias: *a\n",
        "tagged: !!str 1\n",
        "  indented: at top\n",
        "no colon here\n",
        "dup: 1\ndup: 2\n",
    ],
)
def test_frontmatter_parser_refuses_what_it_does_not_support(construct: str) -> None:
    with pytest.raises(s.CaseError):
        s.parse_yaml_document(construct)


# --- revisions ---------------------------------------------------------------

def test_revisions_are_content_hashes_and_clean_on_a_fresh_commit(tmp_repo: Path) -> None:
    info = s.revisions(tmp_repo, tmp_repo / "skills" / "reporting")

    assert not info.dirty
    assert re.fullmatch(r"[0-9a-f]{16}", info.skill)
    assert re.fullmatch(r"[0-9a-f]{16}", info.rules)
    assert sorted(info.cases) == ["after-action-review-upgrade-overrun", "task-report-unspecified-choices"]


def test_a_record_does_not_dirty_or_change_the_skill(tmp_repo: Path) -> None:
    skill = tmp_repo / "skills" / "reporting"
    before = s.revisions(tmp_repo, skill)
    record = skill / "evals" / "results" / "x.json"
    record.parent.mkdir(parents=True)
    record.write_text("{}\n")

    assert not s.revisions(tmp_repo, skill).dirty
    git("add", "-A", cwd=tmp_repo)
    git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "r", cwd=tmp_repo)
    assert s.revisions(tmp_repo, skill) == before


@pytest.mark.parametrize("path", ["skills/reporting/SKILL.md", "rules/common/security.md",
                                  "skills/reporting/evals/task-report-unspecified-choices/prompt.md"])
def test_any_edit_to_what_runs_makes_the_tree_dirty(tmp_repo: Path, path: str) -> None:
    target = tmp_repo / path
    target.write_text(target.read_text() + "\nedited\n")

    info = s.revisions(tmp_repo, tmp_repo / "skills" / "reporting")

    assert info.dirty
    assert path in info.dirty_paths


def test_a_committed_skill_edit_changes_only_the_skill_hash(tmp_repo: Path) -> None:
    skill = tmp_repo / "skills" / "reporting"
    before = s.revisions(tmp_repo, skill)
    (skill / "SKILL.md").write_text((skill / "SKILL.md").read_text() + "\nedited\n")
    git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qam", "e", cwd=tmp_repo)

    after = s.revisions(tmp_repo, skill)

    assert after.skill != before.skill
    assert (after.rules, after.cases) == (before.rules, before.cases)
    assert after.as_revisions().skill == after.skill
