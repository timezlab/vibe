"""The campaign ledger and the budget gate (research R11, FR-019).

The ledger is the one eval file rewritten in place. Every paid invocation,
pilots included, adds its cost to `spent_usd`. Nothing beyond a pilot may
spend until the maintainer confirms a budget, and nothing paid may run
without a passed self-test for the installed CLI version (research R8).
"""

from __future__ import annotations

import dataclasses
import json
from collections import defaultdict
from pathlib import Path
from typing import Iterable

from vibe_evals.configs import CAMPAIGNS_DIR, PER_INVOCATION_CEILING_USD
from vibe_evals.records import CampaignLedger, RunRecord, write_ledger

COST_DIGITS = 6  # keeps float noise out of the committed totals


class BudgetRefusal(RuntimeError):
    """The confirmed budget does not cover this invocation."""

    exit_code = 4


class SelftestRequired(RuntimeError):
    """No passed self-test for this CLI version; paid runs would be unverified."""

    exit_code = 3


def ledger_path(repo_root: Path, campaign_id: str) -> Path:
    return repo_root / CAMPAIGNS_DIR / f"{campaign_id}.json"


def load_or_create(path: Path, campaign_id: str) -> CampaignLedger:
    """Read the ledger, or start a new one in memory; `save` writes it."""
    if path.exists():
        return CampaignLedger.from_dict(json.loads(path.read_text(encoding="utf-8")))
    return CampaignLedger(id=campaign_id, confirmed_budget_usd=None,
                          per_invocation_ceiling_usd=PER_INVOCATION_CEILING_USD, spent_usd=0.0,
                          selftest=None, invocations=())


def save(path: Path, ledger: CampaignLedger) -> None:
    write_ledger(path, ledger)


def confirm(ledger: CampaignLedger, usd: float) -> CampaignLedger:
    if usd <= 0:
        raise ValueError("the confirmed budget must be a positive amount in USD")
    return dataclasses.replace(ledger, confirmed_budget_usd=float(usd))


def _add_spend(ledger: CampaignLedger, cost_usd: float) -> float:
    return round(ledger.spent_usd + cost_usd, COST_DIGITS)


def record_invocation(ledger: CampaignLedger, *, invocation_id: str, config: str, variant: str,
                      runs: int, cost_usd: float, status: str, skill: str | None = None,
                      load_skills: list[str] | None = None) -> CampaignLedger:
    entry: dict = {"id": invocation_id}
    if skill is not None:
        entry["skill"] = skill
    else:
        entry["load"] = list(load_skills or [])
    entry.update(config=config, variant=variant, runs=runs,
                 cost_usd=round(cost_usd, COST_DIGITS), status=status)
    return dataclasses.replace(ledger, spent_usd=_add_spend(ledger, cost_usd),
                               invocations=(*ledger.invocations, entry))


def record_selftest(ledger: CampaignLedger, *, cli_version: str, passed: bool, date: str,
                    effort_thinking: dict[str, int], cost_usd: float) -> CampaignLedger:
    selftest = {"cli_version": cli_version, "passed": passed, "date": date,
                "effort_thinking": dict(effort_thinking)}
    return dataclasses.replace(ledger, selftest=selftest, spent_usd=_add_spend(ledger, cost_usd))


def estimate(runs: Iterable[RunRecord], *, target_runs: int) -> float:
    """Cost of bringing every (case, arm) up to `target_runs`.

    Each missing run is priced at the mean cost of the runs that (case, arm)
    already has; the pilot gives that first run (R11). A run's cost_usd
    already includes its judge's share (research R14).
    """
    costs: dict[tuple[str, str], list[float]] = defaultdict(list)
    for run in runs:
        costs[(run.case, run.arm)].append(run.cost_usd)
    total = 0.0
    for values in costs.values():
        remaining = max(0, target_runs - len(values))
        total += remaining * sum(values) / len(values)
    return total


def authorize(ledger: CampaignLedger, *, estimate_usd: float, is_pilot: bool,
              cli_version: str) -> None:
    """Raise unless this paid invocation may start."""
    selftest = ledger.selftest or {}
    if not (selftest.get("passed") and selftest.get("cli_version") == cli_version):
        raise SelftestRequired(
            f"no passed selftest for Claude Code {cli_version} in campaign {ledger.id}; "
            "run `evals/cli.py --campaign <id> selftest` first")
    if is_pilot:
        return
    if ledger.confirmed_budget_usd is None:
        raise BudgetRefusal(
            f"campaign {ledger.id} has no confirmed budget; read the pilot estimates, then run "
            "`evals/cli.py --campaign <id> budget --confirm <usd>`")
    remaining = ledger.confirmed_budget_usd - ledger.spent_usd
    if estimate_usd > remaining + 1e-9:
        raise BudgetRefusal(
            f"estimated USD {estimate_usd:.2f} exceeds the USD {remaining:.2f} left of the "
            f"confirmed USD {ledger.confirmed_budget_usd:.2f}; raise the budget with "
            "`budget --confirm` or narrow the run with --case/--config")


def ceiling_for_next(ledger: CampaignLedger) -> float:
    """The runner's --max-cost-usd for the next invocation."""
    if ledger.confirmed_budget_usd is None:
        return ledger.per_invocation_ceiling_usd
    remaining = round(ledger.confirmed_budget_usd - ledger.spent_usd, COST_DIGITS)
    if remaining <= 0:
        raise BudgetRefusal(f"campaign {ledger.id} has spent its confirmed budget")
    return min(ledger.per_invocation_ceiling_usd, remaining)
