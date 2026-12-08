#!/usr/bin/env python3
"""vibe skill-delta evals: a thin wrapper around `claude plugin eval`.

The contract is specs/003-skill-delta-evals/contracts/cli.md. Every paid
subcommand passes --no-publish, sets the configuration's effort, records the
runs with their provenance, enforces the campaign budget, and removes the
sandbox roots its runs kept. In the repository it writes only the records
and the campaign ledger (SC-010).
"""

from __future__ import annotations

import argparse
import dataclasses
import fnmatch
import json
import shlex
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from vibe_evals import analysis, budget, records, runner, selftest, suites
from vibe_evals.configs import (
    CALIBRATION_CEILING_USD, CONFIGS, ECHO_CONFIG, JUDGE_MODEL, LIMITATIONS, LOAD_LIMITATIONS,
    MIN_BASELINE_RUNS,
    SELFTEST_CEILING_USD,
    SELFTEST_RULES_CANARY, SELFTEST_SKILL_DIR, VARIANTS, ModelConfig,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BEHAVIOR_JOBS = 4
# A load run is three short turns, so it takes more concurrency (contracts/cli.md).
DEFAULT_LOAD_JOBS = 8
# Exit code when the runner reports runs that could not complete (contracts/cli.md).
RUNS_FAILED_EXIT = 7
# The order the self-test runs in: isolation on the echo model in both
# variants, then the effort probe at high and at low effort (research R8).
SELFTEST_PLAN = (
    ("isolation", "norules", ECHO_CONFIG, "with-without"),
    ("isolation", "rules", ECHO_CONFIG, "with-without"),
    ("effort", "norules", CONFIGS["C2"], "none"),
    ("effort", "norules", CONFIGS["C3"], "none"),
)
# Exit code when compare refuses two batches whose provenance differs (FR-011).
COMPARE_MISMATCH_EXIT = 5


class CliError(Exception):
    """A refusal or failure the operator can act on; carries its exit code."""

    def __init__(self, message: str, exit_code: int = 1) -> None:
        super().__init__(message)
        self.exit_code = exit_code


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _error(message: object) -> None:
    print(f"error: {message}", file=sys.stderr)


@dataclass(frozen=True)
class Context:
    repo: Path
    campaign: str | None
    configs: tuple[ModelConfig, ...]
    jobs: int
    dry_run: bool
    case_glob: str | None
    # Where to copy each raw aggregate (with the judged text) before cleanup;
    # always outside the repo, since it holds absolute paths and whole replies.
    save_aggregates: Path | None = None

    def ledger_path(self) -> Path:
        if not self.campaign:
            raise CliError("this subcommand spends or budgets money; pass --campaign <id>")
        return budget.ledger_path(self.repo, self.campaign)

    def ledger(self):
        return budget.load_or_create(self.ledger_path(), self.campaign)


@dataclass(frozen=True)
class BatchPlan:
    skill: str
    skill_dir: Path
    config: ModelConfig
    variant: str
    cases: tuple[suites.CaseInfo, ...]
    revisions: suites.RevisionInfo
    batch_id: str
    target_runs: int
    runs: int  # runs requested from the runner in this invocation
    base: records.BatchRecord | None  # the batch this invocation completes
    estimate_usd: float | None

    @property
    def invocation_id(self) -> str:
        return f"{self.skill}/{self.batch_id}"

    @property
    def record_path(self) -> Path:
        return self.skill_dir / "evals" / "results" / f"{self.batch_id}.json"


# --- shared steps ------------------------------------------------------------

def _variants(choice: str) -> tuple[str, ...]:
    return tuple(VARIANTS) if choice == "both" else (choice,)


def _prepare_skill(ctx: Context, skill: str) -> tuple[Path, tuple[suites.CaseInfo, ...],
                                                      suites.RevisionInfo]:
    skill_dir = ctx.repo / "skills" / skill
    if not (skill_dir / "SKILL.md").exists():
        raise CliError(f"unknown skill {skill!r}: skills/{skill}/SKILL.md does not exist")
    case_dirs = [case for case in suites.case_dirs(skill_dir)
                 if ctx.case_glob is None or fnmatch.fnmatchcase(case.name, ctx.case_glob)]
    if not case_dirs:
        raise CliError(f"{skill}: no eval case matches {ctx.case_glob or '*'}")
    cases = tuple(suites.validate_case(case) for case in case_dirs)
    info = suites.revisions(ctx.repo, skill_dir)
    if info.dirty:
        raise CliError(f"{skill}: a baseline must measure committed sources, but these paths "
                       f"have uncommitted changes: {', '.join(info.dirty_paths)}. Commit or "
                       "stash them, then run again.")
    selected = {case.name for case in cases}
    info = dataclasses.replace(info, cases={k: v for k, v in info.cases.items() if k in selected})
    return skill_dir, cases, info


def _new_batch_id(plan_skill_dir: Path, config: ModelConfig, variant: str) -> str:
    batch_id = records.make_batch_id(_now(), config.id, variant)
    if (plan_skill_dir / "evals" / "results" / f"{batch_id}.json").exists():
        # Checked before spending: a finished batch must never fail to be written.
        raise CliError(f"a record named {batch_id} already exists; batch ids have minute "
                       "precision, so wait a minute and run again")
    return batch_id


def _behavior_records(skill_dir: Path) -> list[records.BatchRecord]:
    found = []
    for path in sorted((skill_dir / "evals" / "results").glob("*.json")):
        try:
            record = records.read_record(path)
        except (ValueError, KeyError) as error:
            raise CliError(f"{path.relative_to(skill_dir.parent.parent)} is not a readable "
                           f"record ({error}); fix or remove it") from error
        if isinstance(record, records.BatchRecord):
            found.append(record)
    return found


def _argv_for_display(plan: BatchPlan, ctx: Context) -> str:
    placeholder = Path("<tmp>")
    argv = runner.build_argv(
        placeholder / plan.skill, plan.config, runs=plan.runs, ceiling=0.0, jobs=ctx.jobs,
        output_dir=placeholder, case_glob=ctx.case_glob,
        allow_tools=runner.allow_tools_for(plan.cases),
        scaffold=any(case.needs_scaffold for case in plan.cases))
    effort = f"{runner.EFFORT_ENV}={plan.config.effort} " if plan.config.effort else ""
    return effort + shlex.join(argv).replace("--max-cost-usd 0.00", "--max-cost-usd <ceiling>")


def _save_aggregate(ctx: Context, invocation: str, aggregate: dict) -> None:
    if ctx.save_aggregates is None:
        return
    ctx.save_aggregates.mkdir(parents=True, exist_ok=True)
    kept = ctx.save_aggregates / f"{invocation.replace('/', '__')}.json"
    kept.write_text(json.dumps(aggregate, ensure_ascii=False, indent=1), encoding="utf-8")


def _run_suite(ctx: Context, suite_dir: Path, *, variant: str, config: ModelConfig, runs: int,
               ceiling: float, invocation: str, cases, ablation: str,
               case_glob: str | None) -> runner.Parsed:
    """Invoke the runner on a prepared suite, parse it, and remove its kept roots."""
    result = runner.invoke(
        suite_dir, config, runs=runs, ceiling=ceiling, jobs=ctx.jobs, case_glob=case_glob,
        allow_tools=runner.allow_tools_for(cases),
        scaffold=any(case.needs_scaffold for case in cases), ablation=ablation)
    try:
        if result.aggregate is None:
            raise CliError(f"the runner exited {result.exit_code} without results; see its "
                           "output above")
        _save_aggregate(ctx, invocation, result.aggregate)
        parsed = runner.parse(result.aggregate, variant, invocation=invocation,
                              expected_model=config.model, plugin_name=suite_dir.name)
    finally:
        runner.cleanup(runner.trace_paths(result.aggregate), runner.allowed_sandbox_parent(),
                       kept_roots=result.kept_roots)
    if result.exit_code == 2 and not parsed.partial:
        parsed = dataclasses.replace(parsed, partial=True)
    return dataclasses.replace(parsed, runner_exit_code=result.exit_code)


def _invoke_and_parse(ctx: Context, *, skill_dir: Path, variant: str, config: ModelConfig,
                      runs: int, ceiling: float, invocation: str, cases, ablation: str,
                      case_glob: str | None, rules_canary: str | None = None) -> runner.Parsed:
    with tempfile.TemporaryDirectory(prefix="vibe-variant-") as tmp:
        variant_dir = suites.build_variant(skill_dir, variant, Path(tmp), repo_root=ctx.repo,
                                           rules_canary=rules_canary)
        return _run_suite(ctx, variant_dir, variant=variant, config=config, runs=runs,
                          ceiling=ceiling, invocation=invocation, cases=cases, ablation=ablation,
                          case_glob=case_glob)


def _status(plan: BatchPlan, parsed: runner.Parsed,
            all_runs: list[records.RunRecord]) -> tuple[str, str | None]:
    problems = []
    leaks = [run for run in parsed.runs if not run.isolation_ok]
    if leaks:
        details = "; ".join(f"{run.case} {run.arm} run {run.run_index}: "
                            f"{', '.join(run.isolation_notes)}" for run in leaks[:3])
        problems.append(f"isolation failed in {len(leaks)} run(s): {details}")
    if len(parsed.model_ids) > 1:
        problems.append(f"runs resolved to different models: {', '.join(parsed.model_ids)}")
    base = plan.base
    if base is not None:
        mismatch = []
        if base.cli_version != parsed.cli_version:
            mismatch.append("cli_version")
        if base.config.model_id and parsed.model_ids and parsed.model_ids != (base.config.model_id,):
            mismatch.append("config.model_id")
        if base.revisions != plan.revisions.as_revisions():
            mismatch.append("revisions")
        if base.judge_model != JUDGE_MODEL:
            mismatch.append("judge_model")
        if mismatch:
            problems.append(f"provenance differs from {base.batch_id}: {', '.join(mismatch)}")
    if problems:
        return "invalid", "; ".join(problems)
    if parsed.partial:
        return "partial", ("the runner stopped at its cost ceiling; run `run` again to "
                           "complete the batch")
    counts = Counter((run.case, run.arm) for run in all_runs)
    expected = [(case, arm) for case in plan.revisions.cases for arm in VARIANTS[plan.variant].values()]
    fewest = min(counts[pair] for pair in expected)
    if fewest < plan.target_runs:
        if base is None and plan.runs == 1:
            return "partial", f"pilot (1 of {plan.target_runs} runs)"
        return "partial", f"{fewest} of {plan.target_runs} runs for some cases"
    return "valid", None


def _execute(ctx: Context, plan: BatchPlan) -> int:
    ceiling = budget.ceiling_for_next(ctx.ledger())
    parsed = _invoke_and_parse(
        ctx, skill_dir=plan.skill_dir, variant=plan.variant, config=plan.config, runs=plan.runs,
        ceiling=ceiling, invocation=plan.invocation_id, cases=plan.cases, ablation="with-without",
        case_glob=ctx.case_glob)
    if parsed.runner_exit_code not in (0, 2):
        _refuse_failed_runs(ctx, plan, parsed)

    base_runs = list(plan.base.runs) if plan.base else []
    counts = Counter((run.case, run.arm) for run in base_runs)
    new_runs = []
    for run in parsed.runs:
        counts[(run.case, run.arm)] += 1
        new_runs.append(dataclasses.replace(run, run_index=counts[(run.case, run.arm)]))
    all_runs = base_runs + new_runs
    status, reason = _status(plan, parsed, all_runs)

    builtins = {key: set(values) for key, values in (plan.base.builtins if plan.base else {}).items()}
    for key, values in parsed.builtins.items():
        builtins.setdefault(key, set()).update(values)
    model_ids = set(parsed.model_ids) | ({plan.base.config.model_id} if plan.base and plan.base.config.model_id else set())
    record = records.BatchRecord(
        schema=records.SCHEMA_VERSION, batch_id=plan.batch_id, kind="behavior", skill=plan.skill,
        config=records.ConfigRef(plan.config.id, plan.config.model, plan.config.effort,
                                 next(iter(model_ids)) if len(model_ids) == 1 else None),
        variant=plan.variant, judge_model=JUDGE_MODEL, cli_version=parsed.cli_version,
        revisions=plan.revisions.as_revisions(),
        builtins={key: sorted(values) for key, values in sorted(builtins.items())},
        runs_per_case=plan.target_runs, runs=tuple(all_runs), status=status, status_reason=reason,
        analysis=None if status == "invalid" else analysis.analyze(all_runs),
        limitations=LIMITATIONS, ledger=ctx.campaign or "", created_at=_iso(_now()),
        supersedes=plan.base.batch_id if plan.base else None,
        invocations=(*(plan.base.invocations if plan.base else ()), plan.invocation_id),
    )
    # The money is spent whatever happens to the record, so the ledger goes first.
    ledger = budget.record_invocation(
        ctx.ledger(), invocation_id=plan.invocation_id, skill=plan.skill, config=plan.config.id,
        variant=plan.variant, runs=plan.runs, cost_usd=parsed.cost_usd, status=status)
    budget.save(ctx.ledger_path(), ledger)
    records.write_record(plan.record_path, record)

    where = plan.record_path.relative_to(ctx.repo)
    print(f"{plan.skill} {plan.config.id} {plan.variant}: {status}"
          f"{f' ({reason})' if reason else ''}; cost USD {parsed.cost_usd:.2f}; wrote {where}")
    if status == "partial" and plan.base is None:
        remaining = budget.estimate(all_runs, target_runs=plan.target_runs)
        print(f"  estimate for the remaining runs: USD {remaining:.2f}")
    if status == "invalid":
        return 3
    return 2 if parsed.partial else 0


def _refuse_failed_runs(ctx: Context, plan: BatchPlan, parsed: runner.Parsed) -> None:
    """Record the spend of an invocation whose runs the runner reports as failed, then stop.

    At --threshold 0 the runner exits non-zero (other than 2, the ceiling)
    only when runs could not complete, such as an API or usage-limit error
    (research R14). Those runs measured nothing, so no batch is written, and
    the remaining invocations are not started: they would fail the same way.
    """
    budget.save(ctx.ledger_path(), budget.record_invocation(
        ctx.ledger(), invocation_id=plan.invocation_id, skill=plan.skill, config=plan.config.id,
        variant=plan.variant, runs=plan.runs, cost_usd=parsed.cost_usd, status="failed"))
    failed = [run for run in parsed.runs if run.error]
    details = "; ".join(f"{run.case} {run.arm}: {run.error}" for run in failed[:3])
    raise CliError(
        f"{plan.skill} {plan.config.id} {plan.variant}: the runner exited "
        f"{parsed.runner_exit_code} with {len(failed)} failed run(s)"
        f"{f' ({details})' if details else ''}; nothing was recorded and the remaining "
        "invocations were not started. Fix the cause, then rerun.",
        exit_code=RUNS_FAILED_EXIT)


def _execute_all(ctx: Context, plans: list[BatchPlan]) -> int:
    code = 0
    for plan in plans:
        code = max(code, _execute(ctx, plan))
    return code


def _print_plans(ctx: Context, plans: list[BatchPlan], *, pilot: bool) -> None:
    total = 0.0
    for plan in plans:
        if pilot:
            cost = "estimate: measured by this pilot"
        else:
            total += plan.estimate_usd or 0.0
            cost = f"estimate USD {plan.estimate_usd:.2f}"
        print(f"{plan.skill} {plan.config.id} {plan.variant}: {plan.runs} run(s) per case and "
              f"arm, {cost}")
        print(f"  {_argv_for_display(plan, ctx)}")
    if not pilot:
        ledger = ctx.ledger()
        confirmed = ("not confirmed" if ledger.confirmed_budget_usd is None
                     else f"USD {ledger.confirmed_budget_usd:.2f}")
        print(f"total estimate USD {total:.2f}; spent USD {ledger.spent_usd:.2f} of {confirmed}")


# --- subcommands -------------------------------------------------------------

def cmd_pilot(ctx: Context, args: argparse.Namespace) -> int:
    plans = []
    for skill in args.skills:
        skill_dir, cases, info = _prepare_skill(ctx, skill)
        for config in ctx.configs:
            for variant in _variants(args.variant):
                plans.append(BatchPlan(
                    skill=skill, skill_dir=skill_dir, config=config, variant=variant, cases=cases,
                    revisions=info, batch_id=_new_batch_id(skill_dir, config, variant),
                    target_runs=MIN_BASELINE_RUNS, runs=1, base=None, estimate_usd=None))
    runner.preflight([case for plan in plans for case in plan.cases])
    budget.authorize(ctx.ledger(), estimate_usd=0.0, is_pilot=True, cli_version=runner.cli_version())
    if ctx.dry_run:
        _print_plans(ctx, plans, pilot=True)
        return 0
    return _execute_all(ctx, plans)


def cmd_run(ctx: Context, args: argparse.Namespace) -> int:
    if args.runs < 1:
        raise CliError("--runs must be at least 1")
    plans = []
    for skill in args.skills:
        skill_dir, cases, info = _prepare_skill(ctx, skill)
        existing = _behavior_records(skill_dir)
        for config in ctx.configs:
            for variant in _variants(args.variant):
                matching = [rec for rec in existing
                            if rec.config.id == config.id and rec.variant == variant]
                base = matching[-1] if matching else None
                if base is None or base.status == "invalid":
                    raise CliError(f"{skill} {config.id} {variant}: no pilot to complete; run "
                                   "`pilot` first")
                if base.revisions != info.as_revisions():
                    raise CliError(f"{skill} {config.id} {variant}: the skill, rules or cases "
                                   f"changed since {base.batch_id}; start again with `pilot`")
                counts = Counter((run.case, run.arm) for run in base.runs)
                pairs = [(case, arm) for case in info.cases for arm in VARIANTS[variant].values()]
                needed = args.runs - min(counts[pair] for pair in pairs)
                if needed <= 0:
                    print(f"{skill} {config.id} {variant}: {base.batch_id} already has "
                          f"{args.runs} runs per case")
                    continue
                plans.append(BatchPlan(
                    skill=skill, skill_dir=skill_dir, config=config, variant=variant, cases=cases,
                    revisions=info, batch_id=_new_batch_id(skill_dir, config, variant),
                    target_runs=args.runs, runs=needed, base=base,
                    estimate_usd=budget.estimate(base.runs, target_runs=args.runs)))
    if not plans:
        return 0
    runner.preflight([case for plan in plans for case in plan.cases])
    budget.authorize(ctx.ledger(), estimate_usd=sum(plan.estimate_usd for plan in plans),
                     is_pilot=False, cli_version=runner.cli_version())
    if ctx.dry_run:
        _print_plans(ctx, plans, pilot=False)
        return 0
    return _execute_all(ctx, plans)


# --- load --------------------------------------------------------------------

@dataclass(frozen=True)
class LoadPlan:
    config: ModelConfig
    skills: tuple[str, ...]
    request_sets: dict[str, suites.RequestSet]
    revisions: suites.LoadRevisionInfo
    batch_id: str
    target_runs: int
    runs: int  # runs per request requested from the runner in this invocation
    bases: dict[str, records.LoadRecord]  # per skill, the batch this invocation completes
    held_out_only: bool
    estimate_usd: float | None

    @property
    def invocation_id(self) -> str:
        return f"load/{self.batch_id}"

    def requests(self, skill: str) -> list[suites.LoadRequest]:
        return _in_scope(self.request_sets[skill], self.held_out_only)


def _in_scope(request_set: suites.RequestSet, held_out_only: bool) -> list[suites.LoadRequest]:
    return [request for request in request_set.requests if request.held_out or not held_out_only]


def _load_results_dir(repo: Path, skill: str) -> Path:
    return repo / "skills" / skill / "evals" / "load" / "results"


def _load_records(repo: Path, skill: str) -> list[records.LoadRecord]:
    found = []
    for path in sorted(_load_results_dir(repo, skill).glob("*.json")):
        try:
            record = records.read_record(path)
        except (ValueError, KeyError) as error:
            raise CliError(f"{path.relative_to(repo)} is not a readable record ({error}); fix or "
                           "remove it") from error
        if isinstance(record, records.LoadRecord):
            found.append(record)
    return found


def _runs_done(requests: Iterable[records.LoadRequestResult], scope: list[suites.LoadRequest]) -> int:
    """The fewest runs any request in scope has; an errored run counts, like in `run`."""
    done = {request.id: request.n + request.errored for request in requests}
    return min(done.get(request.id, 0) for request in scope)


def _load_scope(ctx: Context, args: argparse.Namespace) -> dict[str, suites.RequestSet]:
    names = [skill_dir.name for skill_dir in suites.load_skill_dirs(ctx.repo)]
    if args.all == bool(args.skills):
        raise CliError("name the skills to load-test, or pass --all, not both")
    scope = names if args.all else list(dict.fromkeys(args.skills))
    unknown = [skill for skill in scope if skill not in names]
    if unknown:
        raise CliError(f"unknown skill(s) {', '.join(unknown)}: no skills/<skill>/SKILL.md")
    paths = {skill: suites.request_set_path(ctx.repo / "skills" / skill) for skill in scope}
    missing = [skill for skill, path in paths.items() if not path.is_file()]
    if missing:
        raise CliError(f"no request set for {', '.join(missing)}; write "
                       "skills/<skill>/evals/load/requests.json (contracts/request-set.md)")
    # Every set is checked before anything is built or spent.
    return {skill: suites.validate_request_set(path) for skill, path in paths.items()}


def _new_load_batch_id(ctx: Context, config: ModelConfig, skills: Iterable[str]) -> str:
    batch_id = records.make_batch_id(_now(), config.id, "load")
    if any((_load_results_dir(ctx.repo, skill) / f"{batch_id}.json").exists() for skill in skills):
        raise CliError(f"a record named {batch_id} already exists; batch ids have minute "
                       "precision, so wait a minute and run again")
    return batch_id


def _plan_load(ctx: Context, args: argparse.Namespace, request_sets: dict[str, suites.RequestSet],
               info: suites.LoadRevisionInfo) -> list[LoadPlan]:
    """One plan per configuration: a pilot (`--runs 1`), or the completion of each skill's pilot."""

    def make(config: ModelConfig, skills: list[str], runs: int, bases: dict, estimate: float | None) -> LoadPlan:
        return LoadPlan(config=config, skills=tuple(skills), request_sets=request_sets, revisions=info,
                        batch_id=_new_load_batch_id(ctx, config, skills),
                        target_runs=MIN_BASELINE_RUNS if args.runs == 1 else args.runs,
                        runs=runs, bases=bases, held_out_only=args.held_out_only, estimate_usd=estimate)

    plans = []
    for config in ctx.configs:
        if args.runs == 1:
            plans.append(make(config, list(request_sets), 1, {}, None))
            continue
        bases: dict[str, records.LoadRecord] = {}
        needs: dict[str, int] = {}
        no_pilot = []
        for skill, request_set in request_sets.items():
            existing = [rec for rec in _load_records(ctx.repo, skill) if rec.config.id == config.id]
            base = existing[-1] if existing else None
            if base is None or base.status == "invalid":
                no_pilot.append(skill)
                continue
            if base.revisions != info.for_skill(skill):
                raise CliError(f"{skill} {config.id} load: the skills, rules or request set changed "
                               f"since {base.batch_id}; start again with `load --runs 1`")
            # A batch over every request holds the held-out ones, so it can be
            # completed for them alone; the reverse lacks the other requests.
            if base.held_out_only and not args.held_out_only:
                raise CliError(f"{skill} {config.id} load: {base.batch_id} ran only the held-out "
                               "requests; complete it with --held-out-only, or start again with "
                               "`load --runs 1`")
            needed = args.runs - _runs_done(base.requests, _in_scope(request_set, args.held_out_only))
            if needed <= 0:
                print(f"{skill} {config.id} load: {base.batch_id} already has {args.runs} runs per request")
                continue
            bases[skill], needs[skill] = base, needed
        if no_pilot:
            if not ctx.dry_run:
                raise CliError(f"{', '.join(no_pilot)} {config.id} load: no pilot to complete; run "
                               "`load --runs 1` first")
            print(f"{', '.join(no_pilot)} {config.id} load: no pilot yet; this is the pilot "
                  "`load --runs 1` would run")
            plans.append(make(config, no_pilot, 1, {}, None))
        if len(set(needs.values())) > 1:
            groups = ", ".join(f"{skill} needs {needed}" for skill, needed in needs.items())
            raise CliError(f"{config.id} load: the batches to complete need different numbers of runs "
                           f"({groups}); load them in separate calls")
        if needs:
            needed = next(iter(needs.values()))
            estimate = 0.0
            for skill, base in bases.items():
                # Each missing run is priced at the mean cost of the batch's runs so far (R11).
                runs_so_far = sum(request.n + request.errored for request in base.requests)
                per_run = base.cost_usd / runs_so_far if runs_so_far else 0.0
                estimate += per_run * needed * len(_in_scope(request_sets[skill], args.held_out_only))
            plans.append(make(config, list(needs), needed, bases, estimate))
    return plans


def _print_load_plans(ctx: Context, plans: list[LoadPlan]) -> None:
    total = 0.0
    for plan in plans:
        if plan.estimate_usd is None:
            cost = "estimate: measured by this pilot"
        else:
            total += plan.estimate_usd
            cost = f"estimate USD {plan.estimate_usd:.2f}"
        print(f"load {plan.config.id}: {plan.runs} run(s) per request, {cost}")
        for skill in plan.skills:
            print(f"  {skill}: {len(plan.requests(skill))} requests")
        argv = runner.build_argv(Path("<tmp>") / suites.LOAD_PLUGIN, plan.config, runs=plan.runs,
                                 ceiling=0.0, jobs=ctx.jobs, output_dir=Path("<tmp>"), ablation="none")
        effort = f"{runner.EFFORT_ENV}={plan.config.effort} " if plan.config.effort else ""
        print("  " + effort + shlex.join(argv).replace("--max-cost-usd 0.00", "--max-cost-usd <ceiling>"))
    if ctx.campaign and any(plan.estimate_usd is not None for plan in plans):
        ledger = ctx.ledger()
        confirmed = ("not confirmed" if ledger.confirmed_budget_usd is None
                     else f"USD {ledger.confirmed_budget_usd:.2f}")
        print(f"total estimate USD {total:.2f}; spent USD {ledger.spent_usd:.2f} of {confirmed}")


def _merge_requests(scope: list[suites.LoadRequest], base: records.LoadRecord | None,
                    new: tuple[records.LoadRequestResult, ...]) -> list[records.LoadRequestResult]:
    merged = {request.id: request for request in (base.requests if base else ())}
    for result in new:
        old = merged.get(result.id)
        if old is not None:
            result = dataclasses.replace(
                result, loads=old.loads + result.loads, n=old.n + result.n,
                errored=old.errored + result.errored,
                other_vibe_skills_loaded=tuple(sorted({*old.other_vibe_skills_loaded,
                                                       *result.other_vibe_skills_loaded})))
        merged[result.id] = result
    return [merged[request.id] for request in scope if request.id in merged]


def _load_status(plan: LoadPlan, base: records.LoadRecord | None, scope: list[suites.LoadRequest],
                 merged: list[records.LoadRequestResult], problems: list[str],
                 partial: bool) -> tuple[str, str | None]:
    if problems:
        return "invalid", f"{len(problems)} problem(s): {'; '.join(problems[:3])}"
    if partial:
        return "partial", "the runner stopped at its cost ceiling; run `load` again to complete the batch"
    fewest = _runs_done(merged, scope)
    if fewest < plan.target_runs:
        if base is None and plan.runs == 1:
            return "partial", f"pilot (1 of {plan.target_runs} runs)"
        return "partial", f"{fewest} of {plan.target_runs} runs for some requests"
    return "valid", None


def _rates_line(aggregates: dict) -> str:
    def rate(value: float | None) -> str:
        return "—" if value is None else f"{value:.2f}"
    part = aggregates.get("all") or {}
    return "; ".join(
        f"{label} " + " ".join(f"{lang} {rate((part.get(lang) or {}).get(key))}" for lang in ("en", "vi"))
        for label, key in (("should-load", "should_load_rate"), ("false-load", "false_load_rate")))


def _execute_load(ctx: Context, plan: LoadPlan) -> int:
    ceiling = budget.ceiling_for_next(ctx.ledger())
    plugin_skills = [skill_dir.name for skill_dir in suites.load_skill_dirs(ctx.repo)]
    sets = {skill: plan.request_sets[skill] for skill in plan.skills}
    with tempfile.TemporaryDirectory(prefix="vibe-load-") as tmp:
        plugin = suites.build_load_plugin(ctx.repo, list(sets.values()), Path(tmp),
                                          held_out_only=plan.held_out_only)
        result = runner.invoke(plugin, plan.config, runs=plan.runs, ceiling=ceiling, jobs=ctx.jobs,
                               ablation="none")
        try:
            if result.aggregate is None:
                raise CliError(f"the runner exited {result.exit_code} without results; see its "
                               "output above")
            _save_aggregate(ctx, plan.invocation_id, result.aggregate)
            split = runner.split_load(result.aggregate, sets, invocation=plan.invocation_id,
                                      expected_model=plan.config.model, plugin_skills=plugin_skills)
        finally:
            runner.cleanup(runner.trace_paths(result.aggregate), runner.allowed_sandbox_parent(),
                           kept_roots=result.kept_roots)

    def record_spend(status: str) -> None:
        budget.save(ctx.ledger_path(), budget.record_invocation(
            ctx.ledger(), invocation_id=plan.invocation_id, config=plan.config.id, variant="load",
            runs=plan.runs, cost_usd=split.cost_usd, status=status, load_skills=list(plan.skills)))

    if result.exit_code not in (0, 2):
        # As in `run`: these runs measured nothing, and the next call would fail the same way.
        record_spend("failed")
        details = "; ".join(split.errors[:3])
        raise CliError(f"load {plan.config.id}: the runner exited {result.exit_code} with "
                       f"{len(split.errors)} failed run(s){f' ({details})' if details else ''}; nothing "
                       "was recorded and the remaining invocations were not started. Fix the cause, "
                       "then rerun.", exit_code=RUNS_FAILED_EXIT)

    partial = split.partial or result.exit_code == 2
    shared_problems = list(split.problems)
    if len(split.model_ids) > 1:
        shared_problems.append(f"runs resolved to different models: {', '.join(split.model_ids)}")
    built = []
    for skill in plan.skills:
        base = plan.bases.get(skill)
        problems = list(shared_problems)
        model_id = split.model_ids[0] if len(split.model_ids) == 1 else None
        if base is not None:
            mismatch = [field for field, old, new in (
                ("cli_version", base.cli_version, split.cli_version),
                ("config.model_id", base.config.model_id, model_id or base.config.model_id),
                ("judge_model", base.judge_model, JUDGE_MODEL)) if old != new]
            if mismatch:
                problems.append(f"provenance differs from {base.batch_id}: {', '.join(mismatch)}")
            model_id = model_id or base.config.model_id
        scope = plan.requests(skill)
        merged = _merge_requests(scope, base, split.results.get(skill, ()))
        status, reason = _load_status(plan, base, scope, merged, problems, partial)
        built.append(records.LoadRecord(
            schema=records.SCHEMA_VERSION, batch_id=plan.batch_id, kind="load", skill=skill,
            config=records.ConfigRef(plan.config.id, plan.config.model, plan.config.effort, model_id),
            judge_model=JUDGE_MODEL, cli_version=split.cli_version,
            revisions=plan.revisions.for_skill(skill),
            listing=tuple(sorted({*(base.listing if base else ()), *split.listing})),
            held_out_only=plan.held_out_only, runs_per_request=plan.target_runs, requests=tuple(merged),
            aggregates={} if status == "invalid" else analysis.load_rates(merged),
            cost_usd=round((base.cost_usd if base else 0.0) + split.cost_by_skill.get(skill, 0.0), 6),
            status=status, status_reason=reason, limitations=LOAD_LIMITATIONS, ledger=ctx.campaign or "",
            created_at=_iso(_now()), supersedes=base.batch_id if base else None,
            invocations=(*(base.invocations if base else ()), plan.invocation_id)))

    statuses = {record.status for record in built}
    # The money is spent whatever happens to the records, so the ledger goes first.
    record_spend(next(s for s in ("invalid", "partial", "valid") if s in statuses))
    for record in built:
        path = _load_results_dir(ctx.repo, record.skill) / f"{record.batch_id}.json"
        records.write_record(path, record)
        print(f"{record.skill} {plan.config.id} load: {record.status}"
              f"{f' ({record.status_reason})' if record.status_reason else ''}; cost USD "
              f"{split.cost_by_skill.get(record.skill, 0.0):.2f}; wrote {path.relative_to(ctx.repo)}")
        if record.status != "invalid":
            print(f"  {_rates_line(record.aggregates)}")
    if "invalid" in statuses:
        return 3
    return 2 if partial else 0


def cmd_load(ctx: Context, args: argparse.Namespace) -> int:
    if args.runs < 1:
        raise CliError("--runs must be at least 1")
    request_sets = _load_scope(ctx, args)
    info = suites.load_revisions(ctx.repo, request_sets)
    if info.dirty and not ctx.dry_run:
        raise CliError(f"a load batch must measure committed sources, but these paths have "
                       f"uncommitted changes: {', '.join(info.dirty_paths)}. Commit or stash them, "
                       "then run again.")
    plans = _plan_load(ctx, args, request_sets, info)
    if not plans:
        return 0
    if ctx.campaign or not ctx.dry_run:
        runner.preflight([])  # load cases grant no shell tool, so only the runner is needed
        estimate = sum(plan.estimate_usd or 0.0 for plan in plans)
        budget.authorize(ctx.ledger(), estimate_usd=estimate,
                         is_pilot=all(plan.estimate_usd is None for plan in plans),
                         cli_version=runner.cli_version())
    if ctx.dry_run:
        if info.dirty:
            print(f"uncommitted, so a paid load would refuse: {', '.join(info.dirty_paths)}")
        _print_load_plans(ctx, plans)
        return 0
    code = 0
    for plan in plans:
        code = max(code, _execute_load(ctx, plan))
    return code


def cmd_budget(ctx: Context, args: argparse.Namespace) -> int:
    ledger = ctx.ledger()
    if args.confirm is not None:
        ledger = budget.confirm(ledger, args.confirm)
        budget.save(ctx.ledger_path(), ledger)
    confirmed = ("not confirmed" if ledger.confirmed_budget_usd is None
                 else f"USD {ledger.confirmed_budget_usd:.2f}")
    selftest_state = ledger.selftest or {}
    print(f"campaign {ledger.id}: spent USD {ledger.spent_usd:.2f}; budget {confirmed}; "
          f"per-invocation ceiling USD {ledger.per_invocation_ceiling_usd:.2f}; selftest "
          f"{'passed' if selftest_state.get('passed') else 'not passed'}"
          f"{' for ' + selftest_state['cli_version'] if selftest_state.get('cli_version') else ''}")
    return 0


def cmd_selftest(ctx: Context, args: argparse.Namespace) -> int:
    probe = ctx.repo / SELFTEST_SKILL_DIR
    cases = tuple(suites.validate_case(case) for case in suites.case_dirs(probe))
    if {case.name for case in cases} != {"isolation", "effort"}:
        raise CliError(f"{SELFTEST_SKILL_DIR} must hold the isolation and effort cases")
    runner.preflight(cases)
    version = runner.cli_version()
    if ctx.dry_run:
        for case, variant, config, ablation in SELFTEST_PLAN:
            argv = runner.build_argv(Path("<tmp>") / probe.name, config, runs=1,
                                     ceiling=SELFTEST_CEILING_USD, jobs=ctx.jobs,
                                     output_dir=Path("<tmp>"), case_glob=case, ablation=ablation)
            print(f"{case} {variant} {config.id}: {shlex.join(argv)}")
        return 0

    ceiling = min(SELFTEST_CEILING_USD, budget.ceiling_for_next(ctx.ledger()))
    isolation: dict[str, list[records.RunRecord]] = {}
    thinking: dict[str, int | None] = {}
    cost = 0.0
    problems = []
    for case, variant, config, ablation in SELFTEST_PLAN:
        try:
            parsed = _invoke_and_parse(
                ctx, skill_dir=probe, variant=variant, config=config, runs=1, ceiling=ceiling,
                invocation=f"selftest/{case}-{variant}-{config.id}", cases=cases,
                ablation=ablation, case_glob=case,
                rules_canary=SELFTEST_RULES_CANARY if variant == "rules" else None)
        except CliError as error:
            problems.append(f"{case} {variant} {config.id}: {error}")
            break
        cost += parsed.cost_usd
        if case == "isolation":
            isolation[variant] = list(parsed.runs)
        else:
            usage = [run.tokens for run in parsed.runs]
            thinking[config.id] = (sum(tokens.thinking for tokens in usage)
                                   if usage and all(usage) else None)
    problems += selftest.failures(isolation, thinking)

    ledger = budget.record_selftest(ctx.ledger(), cli_version=version, passed=not problems,
                                    date=_now().date().isoformat(), effort_thinking=thinking,
                                    cost_usd=cost)
    budget.save(ctx.ledger_path(), ledger)
    if problems:
        for problem in problems:
            _error(f"selftest: {problem}")
        return 3
    print(f"selftest passed for Claude Code {version}: rules and skill canaries where "
          f"expected, no user-level content, effort thinking {thinking}; cost USD {cost:.2f}")
    return 0


def cmd_calibrate(ctx: Context, args: argparse.Namespace) -> int:
    with tempfile.TemporaryDirectory(prefix="vibe-calibration-") as tmp:
        suite = suites.build_calibration(ctx.repo, args.target, Path(tmp))
        cases = tuple(suites.validate_case(case) for case in suites.case_dirs(suite.path))
        runner.preflight(cases)
        # Allowed before a confirmed budget, like a pilot: it costs a few cents
        # and gates the first baseline (T025).
        budget.authorize(ctx.ledger(), estimate_usd=0.0, is_pilot=True,
                         cli_version=runner.cli_version())
        if ctx.dry_run:
            argv = runner.build_argv(Path("<tmp>") / suite.path.name, ECHO_CONFIG, runs=1,
                                     ceiling=CALIBRATION_CEILING_USD, jobs=ctx.jobs,
                                     output_dir=Path("<tmp>"), ablation="none")
            print(f"{args.target}: {len(suite.expect)} replies; {shlex.join(argv)}")
            return 0
        invocation = f"calibrate/{args.target}/{_now():%Y%m%dT%H%MZ}"
        parsed = _run_suite(
            ctx, suite.path, variant="norules", config=ECHO_CONFIG, runs=1,
            ceiling=min(CALIBRATION_CEILING_USD, budget.ceiling_for_next(ctx.ledger())),
            invocation=invocation, cases=cases, ablation="none", case_glob=None)

    graded = {run.case: {g.name: g for g in run.graders} for run in parsed.runs}
    disagreements = [f"{run.case}: the run failed: {run.error}" for run in parsed.runs if run.error]
    for reply, expect in suite.expect.items():
        echo = graded.get(reply, {}).get(suites.ECHO_GRADER)
        if echo is None or echo.verdict != "pass":
            disagreements.append(f"{reply}: the echo was not verbatim "
                                 f"({echo.verdict if echo else 'not graded'}), so its verdicts "
                                 "are not evidence about the graders")
        for grader, expected in expect.items():
            verdict = graded.get(reply, {}).get(grader)
            got = verdict.verdict if verdict and verdict.verdict in ("pass", "fail") else "not graded"
            if got != expected:
                line = f"{reply}: {grader} expected {expected}, got {got}"
                if verdict and verdict.explanation:
                    line += f"\n    judge: {verdict.explanation[:300]}"
                disagreements.append(line)
    leaks = [run for run in parsed.runs if not run.isolation_ok]
    status = "failed" if disagreements or leaks else "passed"
    skill = args.target.partition("/")[0]
    budget.save(ctx.ledger_path(), budget.record_invocation(
        ctx.ledger(), invocation_id=invocation, skill=skill, config=ECHO_CONFIG.id,
        variant="calibrate", runs=1, cost_usd=parsed.cost_usd, status=status))
    judge = sum(run.judge_cost_usd for run in parsed.runs)
    agent = parsed.cost_usd - judge  # a run's cost_usd includes its judge (research R14)
    print(f"calibrate {args.target}: cost USD {parsed.cost_usd:.2f} "
          f"(agent USD {agent:.2f}, judge USD {judge:.2f})")
    for line in disagreements:
        _error(f"calibrate: {line}")
    if leaks:
        _error(f"calibrate: isolation failed in {len(leaks)} run(s); the verdicts cannot be trusted")
        return 3
    if disagreements:
        return 1
    checks = sum(len(expect) for expect in suite.expect.values())
    print(f"calibration passed for {args.target}: {checks} verdicts across "
          f"{len(suite.expect)} replies match, every echo verbatim")
    return 0


def _flags(entry: dict) -> list[str]:
    flags = []
    if any(arm["unstable"] for arm in entry["arms"].values()):
        flags.append("unstable")
    if entry["non_discriminating"]:
        flags.append("non-discriminating")
    if any(arm["insufficient"] for arm in entry["arms"].values()):
        flags.append("insufficient")
    return flags


def _grader_line(entry: dict, flags: list[str]) -> str:
    arms = "  ".join(f"{arm} {stat['passes']}/{stat['n']}" for arm, stat in entry["arms"].items())
    deltas = []
    for name, delta in entry["deltas"].items():
        if delta is None:  # the other variant has no valid batch on this configuration
            deltas.append(f"{name}: —")
        elif delta["changed"] is None:
            deltas.append(f"{name}: insufficient")
        else:
            deltas.append(f"{name}: {'changed ' + delta['direction'] if delta['changed'] else 'no change'}")
    flag_text = f"[{', '.join(flags)}] " if flags else ""
    return f"    {entry['case']}/{entry['grader']}  {flag_text}{arms}  {'; '.join(deltas)}"


def _token_cost_line(runs: list[records.RunRecord]) -> str:
    cost = analysis.rules_token_cost(runs)
    if all(value is None for value in cost.values()):
        return "  rules token cost per run: —"
    parts = [f"{case} {'—' if value is None else format(value, '+.0f')}" for case, value in cost.items()]
    return f"  rules token cost per run: {', '.join(parts)}"


def _report_group(skill: str, group: list[records.BatchRecord], note: str | None) -> None:
    """One configuration's report: one batch, or a norules and a rules batch read as four arms."""
    first = group[0]
    runs = [run for rec in group for run in rec.runs]
    print(f"{skill}  {first.config.id} {first.config.model_id or first.config.model} "
          f"effort={first.config.effort}  variant={'+'.join(rec.variant for rec in group)}  "
          f"{' + '.join(rec.batch_id for rec in group)}  "
          f"valid, {min(rec.runs_per_case for rec in group)} runs per case")
    if note:
        print(f"  {note}")
    print(_token_cost_line(runs))
    result = analysis.analyze(runs)
    entries = [(entry, _flags(entry)) for entry in result["graders"]]
    flagged = [pair for pair in entries if pair[1]]
    unflagged = [pair for pair in entries if not pair[1]]
    if flagged:
        print("  flagged:")
        for entry, flags in flagged:
            print(_grader_line(entry, flags))
    if unflagged:
        print("  not flagged:")
        for entry, flags in unflagged:
            print(_grader_line(entry, flags))
    unstable_cases = [case["case"] for case in result["cases"]
                      if any(arm["unstable"] for arm in case["arms"].values())]
    if unstable_cases:
        print(f"  unstable cases: {', '.join(unstable_cases)}")


def cmd_report(ctx: Context, args: argparse.Namespace) -> int:
    skills = args.skills or sorted(
        path.name for path in (ctx.repo / "skills").iterdir()
        if (path / "evals" / "results").is_dir())
    for skill in skills:
        latest: dict[str, dict[str, records.BatchRecord]] = {}
        for rec in _behavior_records(ctx.repo / "skills" / skill):
            if rec.status == "valid":
                latest.setdefault(rec.config.id, {})[rec.variant] = rec  # records are sorted by batch id
        if not latest:
            print(f"{skill}: no valid batch yet")
            continue
        for config_id in sorted(latest):
            by_variant = latest[config_id]
            batches = [by_variant[variant] for variant in VARIANTS if variant in by_variant]
            if len(batches) < 2:
                _report_group(skill, batches, None)
                continue
            mismatch = analysis.variant_mismatch(by_variant["norules"], by_variant["rules"])
            if not mismatch:
                _report_group(skill, batches, None)
                continue
            # Deltas across a different judge or case set would not be about the rules.
            note = f"not read with the other variant's batch: they differ in {', '.join(mismatch)}"
            for batch in batches:
                _report_group(skill, [batch], note)
    return 0


def _resolve_batch(ctx: Context, ref: str) -> records.BatchRecord:
    """A behavior batch from a record path, `<skill>/<batch-id>`, or a batch id only one skill has."""
    path = Path(ref)
    if ref.endswith(".json") and path.is_file():
        candidates = [path]
    else:
        skill, _, batch_id = ref.rpartition("/")
        candidates = sorted((ctx.repo / "skills").glob(f"{skill or '*'}/evals/results/{batch_id}.json"))
    if not candidates:
        raise CliError(f"no behavior batch {ref!r} under skills/*/evals/results/; pass "
                       "<skill>/<batch-id> or the path of a record file")
    if len(candidates) > 1:
        # Batch ids repeat across skills: one `run` over five skills gives
        # each the same id.
        names = ", ".join(f"{found.parents[2].name}/{found.stem}" for found in candidates)
        raise CliError(f"batch id {ref!r} matches more than one skill's batch ({names}); "
                       "pass <skill>/<batch-id>")
    record = records.read_record(candidates[0])
    if not isinstance(record, records.BatchRecord):
        raise CliError(f"{ref} is a load record; compare takes behavior batches")
    return record


def cmd_compare(ctx: Context, args: argparse.Namespace) -> int:
    before, after = _resolve_batch(ctx, args.before), _resolve_batch(ctx, args.after)
    comparison = analysis.compare(before, after)
    if args.json is not None:
        args.json.write_text(records.to_json(comparison), encoding="utf-8")
    if comparison.mismatch:
        _error(f"compare refused: {before.batch_id} and {after.batch_id} differ in "
               f"{', '.join(comparison.mismatch)}; only the skill revision may differ (FR-011)")
        return COMPARE_MISMATCH_EXIT
    print(f"compare {after.skill} {after.config.id} ({after.config.model_id}, effort "
          f"{after.config.effort}) {after.variant}: {before.batch_id} -> {after.batch_id}")
    for verdict in comparison.verdicts:
        print(f"  {verdict['case']}/{verdict['grader']}  {verdict['arm']}  "
              f"{verdict['before']} -> {verdict['after']}  {verdict['verdict']}")
    for arm, counts in comparison.summary.items():
        print(f"summary {arm}: " + ", ".join(f"{name} {count}" for name, count in counts.items()))
    return 0


HANDLERS = {
    "selftest": cmd_selftest, "pilot": cmd_pilot, "budget": cmd_budget, "run": cmd_run,
    "report": cmd_report, "calibrate": cmd_calibrate, "compare": cmd_compare, "load": cmd_load,
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="evals/cli.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--campaign", help="campaign id; the ledger is evals/campaigns/<id>.json")
    parser.add_argument("--config", action="append", choices=tuple(CONFIGS),
                        help="model configuration (repeatable; default: all)")
    parser.add_argument("-j", "--jobs", type=int,
                        help=f"runner --concurrency (default: {DEFAULT_LOAD_JOBS} for load, "
                             f"{DEFAULT_BEHAVIOR_JOBS} otherwise)")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the runner commands and the estimate; spend nothing")
    parser.add_argument("--case", help="limit pilot/run to case names matching this glob")
    parser.add_argument("--save-aggregates", type=Path, metavar="DIR",
                        help="copy each runner aggregate, including the text each judge saw, to DIR "
                             "(outside the repo) for spot-checking verdicts")
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT, help=argparse.SUPPRESS)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("selftest", help="check isolation, rules injection and effort (a few cents)")
    pilot = sub.add_parser("pilot", help="run each case once to start a batch and price it")
    pilot.add_argument("skills", nargs="+")
    pilot.add_argument("--variant", choices=("norules", "rules", "both"), default="both")
    budget_parser = sub.add_parser("budget", help="show the ledger or confirm a budget")
    budget_parser.add_argument("--confirm", type=float, metavar="USD")
    run = sub.add_parser("run", help="complete the batches a pilot started")
    run.add_argument("skills", nargs="+")
    run.add_argument("--variant", choices=("norules", "rules", "both"), default="both")
    run.add_argument("--runs", type=int, default=MIN_BASELINE_RUNS)
    report = sub.add_parser("report", help="print the latest valid batches, flagged graders first")
    report.add_argument("skills", nargs="*")
    calibrate = sub.add_parser("calibrate", help="check a case's graders against prepared replies")
    calibrate.add_argument("target", metavar="<skill>/<case>")
    compare = sub.add_parser("compare", help="per-grader verdicts between two batches of one skill")
    compare.add_argument("before", help="<skill>/<batch-id>, a batch id, or a record path")
    compare.add_argument("after", help="<skill>/<batch-id>, a batch id, or a record path")
    compare.add_argument("--json", type=Path, metavar="PATH",
                         help="also write the comparison as JSON, for a pull request")
    load = sub.add_parser("load", help="test whether each skill's description gets it loaded")
    load.add_argument("skills", nargs="*")
    load.add_argument("--all", action="store_true", help="every skill under skills/")
    load.add_argument("--held-out-only", action="store_true",
                      help="run only the requests marked held_out")
    load.add_argument("--runs", type=int, default=MIN_BASELINE_RUNS,
                      help="runs per request; 1 is the pilot")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config_ids = list(dict.fromkeys(args.config or CONFIGS))
    repo = args.repo_root.resolve()
    save_aggregates = args.save_aggregates.resolve() if args.save_aggregates else None
    if save_aggregates is not None and save_aggregates.is_relative_to(repo):
        _error(f"--save-aggregates {save_aggregates} is inside the repository; saved aggregates "
               "hold absolute paths and whole replies and must never be committed. Pick a "
               "directory outside it.")
        return 1
    ctx = Context(repo=repo, campaign=args.campaign,
                  configs=tuple(CONFIGS[config_id] for config_id in config_ids),
                  jobs=args.jobs or (DEFAULT_LOAD_JOBS if args.command == "load" else DEFAULT_BEHAVIOR_JOBS),
                  dry_run=args.dry_run, case_glob=args.case,
                  save_aggregates=save_aggregates)
    try:
        return HANDLERS[args.command](ctx, args)
    except (CliError, runner.PreflightError, runner.CleanupError, budget.BudgetRefusal,
            budget.SelftestRequired) as error:
        _error(error)
        return error.exit_code
    except (suites.CaseError, suites.RevisionError, records.SanitizeError,
            records.RecordExistsError, ValueError) as error:
        _error(error)
        return 1


if __name__ == "__main__":
    sys.exit(main())
