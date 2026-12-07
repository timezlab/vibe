"""Every canonical skill must be reachable from both harness skill directories.

`skills/` is the source of truth; `.agents/skills/` and `.claude/skills/` only
link into it (AGENTS.md, ARCHITECTURE.md). A missing link is silent: the skill
never appears in a session's listing, and any agent that preloads it gets
nothing — which is how `security-audit` went unloaded until 2026-12-07.
"""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
CANONICAL_SKILLS = sorted(
    path.parent.name for path in (REPO_ROOT / "skills").glob("*/SKILL.md")
)
HARNESS_SKILL_DIRS = [".agents/skills", ".claude/skills"]


@pytest.mark.parametrize("harness_dir", HARNESS_SKILL_DIRS)
@pytest.mark.parametrize("skill_name", CANONICAL_SKILLS)
def test_canonical_skill_is_linked_into_harness_dir(
    skill_name: str, harness_dir: str
) -> None:
    link = REPO_ROOT / harness_dir / skill_name
    canonical = REPO_ROOT / "skills" / skill_name

    assert link.is_symlink(), (
        f"{harness_dir}/{skill_name} is missing or is a copy; "
        f"link it with: ln -s <relative path to skills/{skill_name}> {harness_dir}/{skill_name}"
    )
    assert link.resolve() == canonical.resolve(), (
        f"{harness_dir}/{skill_name} points at {link.resolve()}, not skills/{skill_name}"
    )
