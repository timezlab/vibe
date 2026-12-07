"""A stand-in for `claude plugin eval`, for hermetic tests of evals/.

The real runner leaves one sandbox root per run (`claude-eval-<id>/`) holding
`out/trace.jsonl`, seals `home/` and `tmp/` inside it at mode 000, and writes an
aggregate JSON whose `tracePath`s point at those roots (research.md R14). The
stub reproduces exactly that from recorded fixtures, so the wrapper's parsing,
isolation checks, and cleanup run against the same shapes they meet for real.

Fixture placeholders: `{ROOT}` (the run's sandbox root), `{PLUGIN}` (the target
directory's name), `{PLUGIN_PATH}` (the target directory).
"""

from __future__ import annotations

import copy
import json
import os
import sys
import uuid
from pathlib import Path

FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures"
CLI_VERSION = "2.1.337"


def _substitute(value, mapping: dict[str, str]):
    if isinstance(value, str):
        for key, replacement in mapping.items():
            value = value.replace(key, replacement)
        return value
    if isinstance(value, list):
        return [_substitute(item, mapping) for item in value]
    if isinstance(value, dict):
        return {key: _substitute(item, mapping) for key, item in value.items()}
    return value


def _new_root(sandbox_parent: Path, announce: bool) -> Path:
    root = sandbox_parent / f"claude-eval-{uuid.uuid4().hex[:8]}"
    (root / "out").mkdir(parents=True)
    if announce:  # the real runner's wording under --keep-temp (research R14)
        print(f"\u26a0 kept {root}: home/ and tmp/ in it were written by the plugin under test "
              f"and are sealed in {root}/sealed (mode 000)", file=sys.stderr)
    return root


def _seal(root: Path) -> None:
    sealed = root / "sealed" / "home"
    sealed.mkdir(parents=True)
    (sealed / "leftover.txt").write_text("written by the plugin under test\n")
    os.chmod(sealed, 0o000)
    os.chmod(root / "sealed", 0o000)
    os.chmod(root, 0o555)


def materialize(aggregate: dict, sandbox_parent: Path, plugin_dir: Path, *, announce: bool = False,
                orphans: int = 0) -> dict:
    """Create one sealed sandbox root per run and point tracePath at it.

    `orphans` adds roots no run points at, like a run that failed before it
    wrote a trace: the runner keeps the root but reports no tracePath.
    """
    result = copy.deepcopy(aggregate)
    base = {"{PLUGIN_PATH}": str(plugin_dir), "{PLUGIN}": plugin_dir.name}
    result = _substitute(result, base)
    sandbox_parent.mkdir(parents=True, exist_ok=True)
    for case in result["cases"]:
        for runs in case["arms"].values():
            for run in runs:
                trace_name = run.get("tracePath") or ""
                if not trace_name:
                    continue
                root = _new_root(sandbox_parent, announce)
                mapping = {**base, "{ROOT}": str(root)}
                events = [
                    json.dumps(_substitute(json.loads(line), mapping))
                    for line in (FIXTURE_DIR / trace_name).read_text().splitlines()
                    if line.strip()
                ]
                (root / "out" / "trace.jsonl").write_text("\n".join(events) + "\n")
                _seal(root)
                run["tracePath"] = str(root / "out" / "trace.jsonl")
                run["graders"] = _substitute(run["graders"], mapping)
    for _ in range(orphans):
        _seal(_new_root(sandbox_parent, announce))
    return result


def _option(argv: list[str], name: str) -> str | None:
    if name in argv:
        index = argv.index(name)
        if index + 1 < len(argv):
            return argv[index + 1]
    return None


def main(argv: list[str]) -> int:
    if argv[:1] == ["--version"]:
        print(f"{CLI_VERSION} (Claude Code)")
        return 0
    if argv[:2] != ["plugin", "eval"]:
        print(f"stub claude: unsupported invocation {argv!r}", file=sys.stderr)
        return 64
    config_path = Path(os.environ["STUB_CLAUDE_CONFIG"])
    config = json.loads(config_path.read_text())
    calls_log = Path(config["calls_log"])
    previous_calls = len(calls_log.read_text().splitlines()) if calls_log.exists() else 0
    with calls_log.open("a") as log:
        log.write(json.dumps({
            "argv": argv,
            "effort": os.environ.get("CLAUDE_CODE_EFFORT_LEVEL"),
        }) + "\n")
    responses = config["responses"]
    response = responses[min(previous_calls, len(responses) - 1)]
    aggregate = response["aggregate"]
    if isinstance(aggregate, str):
        aggregate = json.loads((FIXTURE_DIR / aggregate).read_text())
    plugin_dir = Path(argv[2])
    materialized = materialize(aggregate, Path(config["sandbox_parent"]), plugin_dir,
                               announce="--keep-temp" in argv, orphans=int(response.get("orphans", 0)))
    json_path = _option(argv, "--json")
    if json_path:
        Path(json_path).write_text(json.dumps(materialized))
    return int(response.get("exit", 0))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
