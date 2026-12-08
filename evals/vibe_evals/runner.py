"""Adapter for `claude plugin eval`: build the call, read its output, clean up.

The runner does the execution, judging, ablation, and sandboxing (research
R1). This module adds what it lacks: the effort setting (R5), the
per-run facts that exist only in each run's trace — tokens, resolved model,
subagent count — and the isolation checks on the trace's init event (R2,
R14). It also removes the sandbox roots its own batch kept, and nothing else
(Constitution IV).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping

from vibe_evals.configs import JUDGE_MODEL, SANDBOX_ROOT_PATTERNS, VARIANTS, ModelConfig
from vibe_evals.records import GraderVerdict, LoadRequestResult, RunRecord, Tokens, trim_explanation
from vibe_evals.suites import LOAD_PLUGIN, CaseInfo, RequestSet, load_case_name

EFFORT_ENV = "CLAUDE_CODE_EFFORT_LEVEL"
SANDBOX_TOOLS = ("bwrap", "socat")
SANDBOX_INSTALL_HINT = "sudo apt install bubblewrap socat"
SUBAGENT_TOOL_NAMES = ("Agent", "Task")
SANDBOX_PLACEHOLDER = "<sandbox>"
PLUGIN_PLACEHOLDER = "<plugin>"
# The runner's own notice for each root it keeps under --keep-temp.
_KEPT_NOTICE = re.compile(r"\bkept (/\S+?):")
# A path ending in a sandbox root name, wherever the temp dir lives.
_SANDBOX_PATH = re.compile(
    r"(?:/[^\s/'\"`]+)*/(?:" + "|".join(SANDBOX_ROOT_PATTERNS) + r")\b")


class PreflightError(RuntimeError):
    """Something the runner needs is missing; nothing was started."""

    exit_code = 6


class CleanupError(RuntimeError):
    """A path handed to cleanup is not a sandbox root this batch may delete."""

    exit_code = 1


@dataclass(frozen=True)
class RunnerResult:
    exit_code: int
    aggregate: dict | None
    argv: tuple[str, ...]
    # Every sandbox root the runner said it kept. A run that fails before it
    # writes a trace keeps a root but reports no tracePath, so cleanup needs
    # these too.
    kept_roots: tuple[str, ...] = ()


@dataclass(frozen=True)
class Parsed:
    runs: tuple[RunRecord, ...]
    model_ids: tuple[str, ...]
    builtins: dict[str, list[str]]
    cli_version: str
    partial: bool
    # Absolute paths, used for cleanup only; never written to a record.
    trace_paths: tuple[str, ...]
    cost_usd: float
    runner_exit_code: int = 0


def preflight(cases: Iterable[CaseInfo]) -> None:
    """Fail before spending anything if the runner or its sandbox is missing."""
    if shutil.which("claude") is None:
        raise PreflightError("claude is not on PATH; install Claude Code, then run again")
    needs_sandbox = [case.name for case in cases if case.needs_sandbox]
    if needs_sandbox and sys.platform.startswith("linux"):
        missing = [tool for tool in SANDBOX_TOOLS if shutil.which(tool) is None]
        if missing:
            raise PreflightError(
                f"{', '.join(needs_sandbox)} grant a shell tool, which the runner only allows "
                f"inside its sandbox, but {', '.join(missing)} is not on PATH. Install it with "
                f"`{SANDBOX_INSTALL_HINT}`, or remove the shell tool from the case's allowed_tools.")


def cli_version() -> str:
    result = subprocess.run(["claude", "--version"], capture_output=True, text=True, check=False)
    match = re.search(r"\d+\.\d+\.\d+", result.stdout)
    if result.returncode != 0 or not match:
        raise PreflightError("could not read the Claude Code version from `claude --version`")
    return match.group(0)


def trace_paths(aggregate: dict | None) -> tuple[str, ...]:
    """Every tracePath the runner reported, read without parsing the runs.

    Cleanup uses this so that a parse failure never leaves kept roots behind.
    """
    paths = []
    for case in (aggregate or {}).get("cases") or []:
        for runs in (case.get("arms") or {}).values():
            paths.extend(run["tracePath"] for run in runs if run.get("tracePath"))
    return tuple(paths)


def allow_tools_for(cases: Iterable[CaseInfo]) -> tuple[str, ...]:
    """The operator grant: every gated tool some selected case lists, in first-seen order."""
    tools: dict[str, None] = {}
    for case in cases:
        tools.update(dict.fromkeys(case.gated_tools))
    return tuple(tools)


def build_argv(variant_dir: Path, config: ModelConfig, *, runs: int, ceiling: float, jobs: int,
               output_dir: Path, case_glob: str | None = None, allow_tools: tuple[str, ...] = (),
               scaffold: bool = False, ablation: str = "with-without") -> list[str]:
    argv = [
        "claude", "plugin", "eval", str(variant_dir),
        # Never publish: reports hold prompts and absolute paths (research R1).
        "--no-publish", "--trust-plugin", "--keep-temp",
        "--ablation", ablation,
        "--judge-model", JUDGE_MODEL, "--model", config.model,
        "--runs", str(runs), "--concurrency", str(jobs),
        "--max-cost-usd", f"{ceiling:.2f}",
        # The runner exits 1 when any case scores below the threshold; a low
        # score is a measurement here, not a failure.
        "--threshold", "0",
    ]
    if case_glob:
        argv += ["--case", case_glob]
    if scaffold:
        argv.append("--scaffold")
    if allow_tools:
        argv += ["--allow-tools", *allow_tools]  # variadic: the next option closes it
    argv += ["--json", str(output_dir / "aggregate.json"), "--output-dir", str(output_dir),
             "--report", str(output_dir / "report.html")]
    return argv


def invoke(variant_dir: Path, config: ModelConfig, *, runs: int, ceiling: float, jobs: int,
           case_glob: str | None = None, allow_tools: tuple[str, ...] = (),
           scaffold: bool = False, ablation: str = "with-without") -> RunnerResult:
    """Run the suite once. Output passes through so the operator sees progress,
    and the roots it reports keeping are collected for cleanup."""
    # The aggregate and the HTML report hold absolute paths, so they live in a
    # temporary directory and are never committed (research R9).
    with tempfile.TemporaryDirectory(prefix="vibe-evals-") as tmp:
        output_dir = Path(tmp)
        argv = build_argv(variant_dir, config, runs=runs, ceiling=ceiling, jobs=jobs,
                          output_dir=output_dir, case_glob=case_glob, allow_tools=allow_tools,
                          scaffold=scaffold, ablation=ablation)
        env = dict(os.environ)
        env.pop(EFFORT_ENV, None)  # never inherit the operator's own setting
        if config.effort:
            env[EFFORT_ENV] = config.effort
        kept = []
        with subprocess.Popen(argv, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, encoding="utf-8", errors="replace") as process:
            for line in process.stdout:
                sys.stdout.write(line)
                sys.stdout.flush()
                kept.extend(_KEPT_NOTICE.findall(line))
        json_path = output_dir / "aggregate.json"
        aggregate = json.loads(json_path.read_text()) if json_path.exists() else None
    return RunnerResult(exit_code=process.returncode, aggregate=aggregate, argv=tuple(argv),
                        kept_roots=tuple(dict.fromkeys(kept)))


# --- traces ------------------------------------------------------------------

def _read_trace(path: Path) -> tuple[dict | None, dict | None, int, list[str]]:
    """The init event, the last result event, the number of subagent spawns, and the
    skills the run invoked through the Skill tool, in order."""
    init, result, subagents, skills = None, None, 0, []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init" and init is None:
            init = event
        elif kind == "result":
            result = event
        elif kind == "assistant":
            for block in (event.get("message") or {}).get("content") or []:
                if block.get("type") != "tool_use":
                    continue
                if block.get("name") in SUBAGENT_TOOL_NAMES:
                    subagents += 1
                elif block.get("name") == "Skill":
                    skills.append(str((block.get("input") or {}).get("skill", "")))
    return init, result, subagents, skills


def _tokens(result: dict | None) -> Tokens | None:
    usage = (result or {}).get("usage")
    if not usage:
        return None
    return Tokens(
        input=int(usage.get("input_tokens", 0)), output=int(usage.get("output_tokens", 0)),
        thinking=int((usage.get("output_tokens_details") or {}).get("thinking_tokens", 0)),
        cache_read=int(usage.get("cache_read_input_tokens", 0)),
        cache_write=int(usage.get("cache_creation_input_tokens", 0)),
    )


def _is_under(path: str, root: Path) -> bool:
    resolved, base = os.path.realpath(path), os.path.realpath(root)
    return resolved == base or resolved.startswith(base + os.sep)


def check_isolation(init: dict, *, is_with_arm: bool, plugin_name: str, expected_model: str,
                    sandbox_root: Path) -> tuple[str, ...]:
    """The R2 checks on one run's init event; an empty tuple means isolated."""
    notes = []
    memory = (init.get("memory_paths") or {}).get("auto")
    if not memory or not _is_under(memory, sandbox_root):
        notes.append("auto-memory path is outside the run's sandbox")
    cwd = init.get("cwd")
    if not cwd or not _is_under(cwd, sandbox_root):
        notes.append("working directory is outside the run's sandbox")
    model = init.get("model") or ""
    if model != expected_model and not re.fullmatch(rf"{re.escape(expected_model)}-\d{{8}}", model):
        notes.append(f"init model {model!r} is not the configuration's model {expected_model!r}")
    for plugin in init.get("plugins") or []:
        name, source = plugin.get("name", ""), plugin.get("source", "")
        if source.endswith("@builtin"):
            continue
        if name == plugin_name:
            if not is_with_arm:
                notes.append(f"plugin {name} is loaded in a without arm")
            continue
        notes.append(f"plugin {name} ({source}) is neither built in nor under test")
    prefix = f"{plugin_name}:"
    listed = [skill for skill in init.get("skills") or [] if skill.startswith(prefix)]
    if is_with_arm and not listed:
        notes.append(f"the skill under test ({prefix}...) is not listed in a with arm")
    if not is_with_arm and listed:
        notes.append(f"skill {listed[0]} under test is listed in a without arm")
    return tuple(notes)


def _scrub(text: str | None, roots: list[Path], plugin_paths: list[str]) -> str | None:
    """Replace sandbox and plugin paths with placeholders; the sanitizer catches the rest."""
    if text is None:
        return None
    for root in roots:
        for form in {str(root), os.path.realpath(root)}:
            text = text.replace(form, SANDBOX_PLACEHOLDER)
    for path in plugin_paths:
        text = text.replace(path, PLUGIN_PLACEHOLDER)
    return _SANDBOX_PATH.sub(SANDBOX_PLACEHOLDER, text)


def _verdict(grader: dict) -> str:
    # A grader with no pass/fail value was not judged (for example, the judge
    # failed); it is excluded from n rather than counted as a fail (R10).
    passed = grader.get("passed")
    if passed is None:
        return "errored"
    return "pass" if bool(passed) else "fail"


def _plugin_paths(aggregate: dict) -> list[str]:
    """The plugin paths an aggregate names, longest first, for scrubbing."""
    suite = aggregate.get("suite") or {}
    paths = [p["path"] for p in suite.get("plugins") or [] if p.get("path")]
    if suite.get("root"):
        paths.append(suite["root"])
    return sorted(paths, key=len, reverse=True)


def parse(aggregate: dict, variant: str, *, invocation: str, expected_model: str,
          plugin_name: str) -> Parsed:
    """Turn the runner's aggregate plus each run's trace into RunRecords."""
    arm_names = VARIANTS[variant]
    plugin_paths = _plugin_paths(aggregate)

    runs, trace_paths, model_ids = [], [], set()
    builtins: dict[str, set[str]] = defaultdict(set)
    cost = 0.0
    for case in aggregate.get("cases") or []:
        case_graders = [(g["name"], float(g.get("weight", 1))) for g in case.get("graders") or []]
        for runner_arm, arm_runs in (case.get("arms") or {}).items():
            if runner_arm not in arm_names:
                raise ValueError(f"unexpected runner arm {runner_arm!r}; expected with/without")
            is_with_arm = runner_arm == "with"
            for index, run in enumerate(arm_runs, start=1):
                # costUsd already includes judgeCostUsd: the runner returns
                # agent + judge as cost_usd (research R14).
                cost += float(run.get("costUsd") or 0)
                trace_path = run.get("tracePath") or ""
                roots = [Path(trace_path).parent.parent] if trace_path else []
                tokens, subagents, notes = None, 0, []
                if trace_path:
                    trace_paths.append(trace_path)
                    if Path(trace_path).exists():
                        init, result, subagents, _skills = _read_trace(Path(trace_path))
                        tokens = _tokens(result)
                        if init is None:
                            notes.append("trace has no init event")
                        else:
                            model_ids.add(init.get("model") or "")
                            notes.extend(check_isolation(
                                init, is_with_arm=is_with_arm, plugin_name=plugin_name,
                                expected_model=expected_model, sandbox_root=roots[0]))
                            builtins["plugins"].update(
                                p.get("name", "") for p in init.get("plugins") or []
                                if p.get("source", "").endswith("@builtin"))
                            builtins["skills"].update(
                                s for s in init.get("skills") or []
                                if not s.startswith(f"{plugin_name}:"))
                    else:
                        notes.append("trace file is missing, so isolation cannot be checked")
                elif not run.get("error"):
                    notes.append("run has no trace, so isolation cannot be checked")
                isolation_ok = not notes
                if not trace_path and run.get("error"):
                    notes.append("no trace: the run did not start")

                error = _scrub(run.get("error"), roots, plugin_paths)
                if error:
                    graders = tuple(GraderVerdict(name, "errored", weight)
                                    for name, weight in case_graders)
                else:
                    graders = tuple(
                        GraderVerdict(
                            g["name"], _verdict(g), float(g.get("weight", 1)),
                            trim_explanation(_scrub(g.get("explanation"), roots, plugin_paths)))
                        for g in run.get("graders") or []
                        # A with-only grader is an indicator of the plugin; in
                        # the without arm it has nothing to measure.
                        if is_with_arm or not g.get("withOnly")
                    )
                runs.append(RunRecord(
                    case=case["name"], arm=arm_names[runner_arm], run_index=index,
                    invocation=invocation, graders=graders, score=float(run.get("score") or 0),
                    turns=int(run.get("turns") or 0),
                    duration_s=float(run.get("durationSeconds") or 0),
                    cost_usd=float(run.get("costUsd") or 0),
                    judge_cost_usd=float(run.get("judgeCostUsd") or 0),
                    tokens=tokens, subagents=subagents, error=error,
                    isolation_ok=isolation_ok, isolation_notes=tuple(notes),
                ))
    return Parsed(
        runs=tuple(runs), model_ids=tuple(sorted(model_ids)),
        builtins={key: sorted(values) for key, values in sorted(builtins.items())},
        cli_version=str(aggregate.get("claudeVersion", "")),
        partial=bool(aggregate.get("partial")), trace_paths=tuple(trace_paths), cost_usd=cost,
    )


# --- load tests --------------------------------------------------------------

@dataclass(frozen=True)
class LoadSplit:
    """One load invocation's aggregate, split back into per-skill request results."""

    results: dict[str, tuple[LoadRequestResult, ...]]
    cost_by_skill: dict[str, float]
    listing: tuple[str, ...]  # every skill any run's init listed
    model_ids: tuple[str, ...]
    cli_version: str
    partial: bool
    # Absolute paths, used for cleanup only; never written to a record.
    trace_paths: tuple[str, ...]
    cost_usd: float
    problems: tuple[str, ...]  # isolation or listing failures; any one voids the batch
    errors: tuple[str, ...]  # runs that ended on an error, scrubbed


def split_load(aggregate: dict, request_sets: Mapping[str, RequestSet], *, invocation: str,
               expected_model: str, plugin_skills: Iterable[str],
               plugin_name: str = LOAD_PLUGIN) -> LoadSplit:
    """Count, per request, the runs that invoked its skill (research R7).

    `loads` comes from the runner's tool_used verdict: a load request's
    grader passes when the skill was invoked, a no-load request's when it
    was not. Other vibe skills a run invoked are read from its trace, to
    diagnose misrouting. Every run must list every skill in the plugin, or
    the model could not have chosen it.
    """
    lookup = {load_case_name(skill, request.id): (skill, request)
              for skill, request_set in request_sets.items() for request in request_set.requests}
    prefix = f"{plugin_name}:"
    expected_listing = {prefix + skill for skill in plugin_skills}
    plugin_paths = _plugin_paths(aggregate)
    counts: dict[str, list] = {}  # case -> [loads, n, errored, other skills]
    cost_by_skill: dict[str, float] = defaultdict(float)
    listing, model_ids, trace_list, problems, errors = set(), set(), [], [], []
    for case in aggregate.get("cases") or []:
        name = case["name"]
        if name not in lookup:
            raise ValueError(f"runner case {name!r} matches no request in the request sets")
        skill, request = lookup[name]
        tally = counts.setdefault(name, [0, 0, 0, set()])
        for runner_arm, arm_runs in (case.get("arms") or {}).items():
            if runner_arm != "with":
                raise ValueError(f"unexpected runner arm {runner_arm!r}; load runs use --ablation none")
            for run in arm_runs:
                cost_by_skill[skill] += float(run.get("costUsd") or 0)
                trace_path = run.get("tracePath") or ""
                roots = [Path(trace_path).parent.parent] if trace_path else []
                if trace_path:
                    trace_list.append(trace_path)
                    if Path(trace_path).exists():
                        init, _result, _subagents, invoked = _read_trace(Path(trace_path))
                        tally[3].update(skill_name[len(prefix):] for skill_name in invoked
                                        if skill_name.startswith(prefix) and skill_name != prefix + skill)
                        if init is None:
                            problems.append(f"{name}: trace has no init event")
                        else:
                            model_ids.add(init.get("model") or "")
                            problems.extend(f"{name}: {note}" for note in check_isolation(
                                init, is_with_arm=True, plugin_name=plugin_name,
                                expected_model=expected_model, sandbox_root=roots[0]))
                            seen = set(init.get("skills") or [])
                            listing.update(seen)
                            missing = sorted(expected_listing - seen)
                            if missing:
                                problems.append(f"{name}: {', '.join(missing)} not listed, so the "
                                                "model could not choose it")
                    else:
                        problems.append(f"{name}: trace file is missing, so isolation cannot be checked")
                elif not run.get("error"):
                    problems.append(f"{name}: run has no trace, so isolation cannot be checked")

                error = _scrub(run.get("error"), roots, plugin_paths)
                verdict = next((g.get("passed") for g in run.get("graders") or []
                                if g.get("name") == f"loads-{skill}"), None)
                if error or verdict is None:
                    tally[2] += 1
                    if error:
                        errors.append(f"{name}: {error}")
                    continue
                tally[1] += 1
                tally[0] += int(bool(verdict) == (request.expect == "load"))

    results = {
        skill: tuple(
            LoadRequestResult(
                id=request.id, lang=request.lang, expect=request.expect, held_out=request.held_out,
                loads=counts[case][0], n=counts[case][1], errored=counts[case][2],
                other_vibe_skills_loaded=tuple(sorted(counts[case][3])))
            for request in request_set.requests
            if (case := load_case_name(skill, request.id)) in counts)
        for skill, request_set in request_sets.items()
    }
    return LoadSplit(
        results=results, cost_by_skill=dict(cost_by_skill), listing=tuple(sorted(listing)),
        model_ids=tuple(sorted(model_ids)), cli_version=str(aggregate.get("claudeVersion", "")),
        partial=bool(aggregate.get("partial")), trace_paths=tuple(trace_list),
        cost_usd=sum(cost_by_skill.values()), problems=tuple(problems), errors=tuple(errors),
    )


# --- cleanup -----------------------------------------------------------------

def allowed_sandbox_parent() -> Path:
    """Where the runner leaves kept sandbox roots (research R14)."""
    if sys.platform == "darwin":
        return Path(os.path.realpath("/tmp"))
    return Path(os.path.realpath(tempfile.gettempdir()))


def _sandbox_root(trace_path: str, allowed_parent: Path) -> Path:
    trace = Path(trace_path)
    if trace.name != "trace.jsonl" or trace.parent.name != "out":
        raise CleanupError(f"{trace.name}: not a runner trace path; nothing was deleted")
    return _checked_root(trace.parent.parent, allowed_parent)


def _checked_root(root: Path, allowed_parent: Path) -> Path:
    if not any(re.fullmatch(pattern, root.name) for pattern in SANDBOX_ROOT_PATTERNS):
        raise CleanupError(f"{root.name} is not a sandbox root name; nothing was deleted")
    if root.is_symlink() or Path(os.path.realpath(root.parent)) != allowed_parent:
        raise CleanupError(f"{root.name} is not directly under the runner's temp directory; "
                           "nothing was deleted")
    return root


def _make_writable(root: Path) -> None:
    # The runner seals home/ and tmp/ at mode 000 (R14). Links are never
    # chmod-ed: os.chmod follows them, which would change the link's target.
    os.chmod(root, 0o700)
    for directory, subdirectories, _files in os.walk(root):
        for name in subdirectories:
            path = os.path.join(directory, name)
            if not os.path.islink(path):
                os.chmod(path, 0o700)


def cleanup(trace_paths: Iterable[str], allowed_parent: Path, *,
            kept_roots: Iterable[str] = ()) -> int:
    """Delete the sandbox roots this invocation produced; return how many were removed.

    The roots come from the traces and from the runner's own "kept" notices.
    Every path is checked before anything is deleted, so one bad path leaves
    every root in place.
    """
    allowed_parent = Path(os.path.realpath(allowed_parent))
    roots: list[Path] = []
    candidates = [_sandbox_root(trace_path, allowed_parent) for trace_path in trace_paths]
    candidates += [_checked_root(Path(root), allowed_parent) for root in kept_roots]
    for root in candidates:
        if root not in roots:
            roots.append(root)
    removed = 0
    for root in roots:
        if not root.exists():
            continue
        _make_writable(root)
        shutil.rmtree(root)
        removed += 1
    return removed
