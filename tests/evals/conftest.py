"""Shared fixtures for the evals/ wrapper tests.

Everything here is hermetic: no network, no paid model calls. A stub `claude`
on PATH replays recorded runner output (see stub_support.py), and `tmp_repo`
gives each test a throwaway git repository shaped like this one.
"""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
TESTS_DIR = Path(__file__).resolve().parent
FIXTURE_DIR = TESTS_DIR / "fixtures"

# Make `import vibe_evals` and `import cli` work, the same way the learned
# hook tests import their library (tests/hooks/learned/conftest.py).
sys.path.insert(0, str(REPO_ROOT / "evals"))
sys.path.insert(0, str(TESTS_DIR))


def git(*args: str, cwd: Path) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


class StubClaude:
    """Handle on the stub runner: queue responses, then read what it saw."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.sandbox_parent = root / "sbx"
        self.calls_log = root / "claude-calls.jsonl"
        self.config_path = root / "stub-claude.json"
        root.mkdir(parents=True, exist_ok=True)
        self.respond({"aggregate": "aggregate-ablation.json"})

    def respond(self, *responses: dict) -> None:
        self.config_path.write_text(json.dumps({
            "calls_log": str(self.calls_log),
            "sandbox_parent": str(self.sandbox_parent),
            "responses": list(responses),
        }))

    @property
    def calls(self) -> list[dict]:
        if not self.calls_log.exists():
            return []
        return [json.loads(line) for line in self.calls_log.read_text().splitlines()]

    def sandbox_roots(self) -> list[Path]:
        if not self.sandbox_parent.exists():
            return []
        return sorted(p for p in self.sandbox_parent.iterdir() if p.name.startswith("claude-eval-"))


@pytest.fixture
def stub_claude(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> StubClaude:
    stub = StubClaude(tmp_path / "stub")
    bin_dir = stub.root / "bin"
    bin_dir.mkdir()
    executable = bin_dir / "claude"
    executable.write_text(
        f"#!{sys.executable}\n"
        "import sys\n"
        f"sys.path.insert(0, {str(TESTS_DIR)!r})\n"
        "import stub_support\n"
        "sys.exit(stub_support.main(sys.argv[1:]))\n"
    )
    executable.chmod(executable.stat().st_mode | stat.S_IXUSR)
    # Preflight looks for the sandbox backend on PATH; the stub never uses
    # it, so no-op stand-ins keep the tests independent of the host.
    for tool in ("bwrap", "socat"):
        (bin_dir / tool).write_text("#!/bin/sh\nexit 0\n")
        (bin_dir / tool).chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("STUB_CLAUDE_CONFIG", str(stub.config_path))
    # The wrapper only cleans sandbox roots under the temp dir the runner
    # uses; point that at the stub's sandbox parent.
    monkeypatch.setattr(tempfile, "tempdir", str(stub.sandbox_parent))
    stub.sandbox_parent.mkdir()
    return stub


# The tests name these cases. A case added to the real suite later must not
# change what the fixture holds, so every other case folder is left out.
FIXTURE_CASES = {
    "reporting": ("after-action-review-upgrade-overrun", "task-report-unspecified-choices"),
    "giving-feedback": ("confirm-repeated-bulk-price-update", "review-backup-script-single-copy"),
}


def _only_cases(evals_dir: Path, cases: tuple[str, ...]):
    def ignore(folder: str, names: list[str]) -> set[str]:
        skipped = {name for name in names if name == "results"}
        if Path(folder) == evals_dir:
            skipped |= {name for name in names
                        if (evals_dir / name / "prompt.md").exists() and name not in cases}
        return skipped
    return ignore


@pytest.fixture
def tmp_repo(tmp_path: Path) -> Path:
    """A one-commit git repo: two skills with suites, the rules, the self-test, calibration."""
    repo = tmp_path / "repo"
    repo.mkdir()
    for skill, cases in FIXTURE_CASES.items():
        shutil.copytree(REPO_ROOT / "skills" / skill, repo / "skills" / skill,
                        ignore=_only_cases(REPO_ROOT / "skills" / skill / "evals", cases))
    (repo / "rules" / "common").mkdir(parents=True)
    shutil.copy2(REPO_ROOT / "rules" / "README.md", repo / "rules" / "README.md")
    for rule in (REPO_ROOT / "rules" / "common").glob("*.md"):
        shutil.copy2(rule, repo / "rules" / "common" / rule.name)
    for folder in ("selftest", "calibration"):
        shutil.copytree(REPO_ROOT / "evals" / folder, repo / "evals" / folder)
    (repo / "evals" / "campaigns").mkdir(parents=True, exist_ok=True)
    git("init", "-q", cwd=repo)
    git("add", "-A", cwd=repo)
    git("-c", "user.name=test", "-c", "user.email=test@example.invalid",
        "commit", "-q", "-m", "init", cwd=repo)
    return repo
