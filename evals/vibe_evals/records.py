"""Committed eval records: shapes, privacy sanitizer, append-only writer.

These dataclasses are the single definition of each record's shape
(specs/003-skill-delta-evals/data-model.md describes the same fields for
readers). Records are committed, so every string passes `sanitize` before it
is written: a record holding an absolute path, an identity, or a
credential-shaped string is refused, never silently rewritten (FR-004, SC-008).
"""

from __future__ import annotations

import dataclasses
import getpass
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Union

SCHEMA_VERSION = 1
VERDICTS = ("pass", "fail", "errored")
EXPLANATION_LIMIT = 500


class SanitizeError(ValueError):
    """A record field matched a pattern that must never be committed."""


class RecordExistsError(FileExistsError):
    """A record with this batch id is already on disk; records are append-only."""


@dataclass(frozen=True)
class GraderVerdict:
    name: str
    verdict: str  # one of VERDICTS
    weight: float
    explanation: str | None = None

    @classmethod
    def from_dict(cls, data: dict) -> GraderVerdict:
        return cls(data["name"], data["verdict"], float(data["weight"]), data.get("explanation"))


@dataclass(frozen=True)
class Tokens:
    input: int
    output: int
    thinking: int
    cache_read: int
    cache_write: int

    @classmethod
    def from_dict(cls, data: dict) -> Tokens:
        return cls(**{field.name: int(data[field.name]) for field in dataclasses.fields(cls)})


@dataclass(frozen=True)
class RunRecord:
    case: str
    arm: str
    run_index: int
    invocation: str
    graders: tuple[GraderVerdict, ...]
    score: float
    turns: int
    duration_s: float
    cost_usd: float  # agent and judge together, as the runner reports it
    judge_cost_usd: float  # the judge's share of cost_usd
    tokens: Tokens | None
    subagents: int
    error: str | None
    isolation_ok: bool
    isolation_notes: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, data: dict) -> RunRecord:
        return cls(
            case=data["case"], arm=data["arm"], run_index=int(data["run_index"]),
            invocation=data["invocation"],
            graders=tuple(GraderVerdict.from_dict(g) for g in data["graders"]),
            score=float(data["score"]), turns=int(data["turns"]),
            duration_s=float(data["duration_s"]), cost_usd=float(data["cost_usd"]),
            judge_cost_usd=float(data["judge_cost_usd"]),
            tokens=Tokens.from_dict(data["tokens"]) if data.get("tokens") else None,
            subagents=int(data["subagents"]), error=data.get("error"),
            isolation_ok=bool(data["isolation_ok"]),
            isolation_notes=tuple(data.get("isolation_notes", ())),
        )


@dataclass(frozen=True)
class ConfigRef:
    id: str
    model: str
    effort: str | None
    model_id: str | None

    @classmethod
    def from_dict(cls, data: dict) -> ConfigRef:
        return cls(data["id"], data["model"], data.get("effort"), data.get("model_id"))


@dataclass(frozen=True)
class Revisions:
    skill: str
    rules: str
    cases: dict[str, str]

    @classmethod
    def from_dict(cls, data: dict) -> Revisions:
        return cls(data["skill"], data["rules"], dict(data["cases"]))


@dataclass(frozen=True)
class BatchRecord:
    schema: int
    batch_id: str
    kind: str  # "behavior"
    skill: str
    config: ConfigRef
    variant: str
    judge_model: str
    cli_version: str
    revisions: Revisions
    builtins: dict[str, list[str]]
    runs_per_case: int
    runs: tuple[RunRecord, ...]
    status: str  # valid | partial | invalid
    status_reason: str | None
    analysis: dict | None
    limitations: tuple[str, ...]
    ledger: str
    created_at: str
    supersedes: str | None = None
    invocations: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, data: dict) -> BatchRecord:
        return cls(
            schema=int(data["schema"]), batch_id=data["batch_id"], kind=data["kind"],
            skill=data["skill"], config=ConfigRef.from_dict(data["config"]),
            variant=data["variant"], judge_model=data["judge_model"],
            cli_version=data["cli_version"], revisions=Revisions.from_dict(data["revisions"]),
            builtins={key: list(value) for key, value in data["builtins"].items()},
            runs_per_case=int(data["runs_per_case"]),
            runs=tuple(RunRecord.from_dict(run) for run in data["runs"]),
            status=data["status"], status_reason=data.get("status_reason"),
            analysis=data.get("analysis"), limitations=tuple(data.get("limitations", ())),
            ledger=data["ledger"], created_at=data["created_at"],
            supersedes=data.get("supersedes"), invocations=tuple(data.get("invocations", ())),
        )


@dataclass(frozen=True)
class LoadRequestResult:
    id: str
    lang: str
    expect: str  # load | no-load
    held_out: bool
    loads: int
    n: int
    errored: int
    other_vibe_skills_loaded: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, data: dict) -> LoadRequestResult:
        return cls(
            id=data["id"], lang=data["lang"], expect=data["expect"],
            held_out=bool(data["held_out"]), loads=int(data["loads"]), n=int(data["n"]),
            errored=int(data["errored"]),
            other_vibe_skills_loaded=tuple(data.get("other_vibe_skills_loaded", ())),
        )


@dataclass(frozen=True)
class LoadRecord:
    schema: int
    batch_id: str
    kind: str  # "load"
    skill: str
    config: ConfigRef
    judge_model: str
    cli_version: str
    revisions: dict[str, str]  # skills, rules, request_set
    listing: tuple[str, ...]
    held_out_only: bool  # the batch ran only the held-out requests
    runs_per_request: int  # the target; a pilot has fewer
    requests: tuple[LoadRequestResult, ...]
    aggregates: dict
    cost_usd: float  # this skill's share of every invocation the batch took
    status: str
    status_reason: str | None
    limitations: tuple[str, ...]
    ledger: str
    created_at: str
    supersedes: str | None  # the pilot or partial batch this one completes
    invocations: tuple[str, ...]

    @classmethod
    def from_dict(cls, data: dict) -> LoadRecord:
        return cls(
            schema=int(data["schema"]), batch_id=data["batch_id"], kind=data["kind"],
            skill=data["skill"], config=ConfigRef.from_dict(data["config"]),
            judge_model=data["judge_model"], cli_version=data["cli_version"],
            revisions=dict(data["revisions"]), listing=tuple(data["listing"]),
            held_out_only=bool(data["held_out_only"]), runs_per_request=int(data["runs_per_request"]),
            requests=tuple(LoadRequestResult.from_dict(req) for req in data["requests"]),
            aggregates=data["aggregates"], cost_usd=float(data["cost_usd"]), status=data["status"],
            status_reason=data.get("status_reason"),
            limitations=tuple(data.get("limitations", ())), ledger=data["ledger"],
            created_at=data["created_at"], supersedes=data.get("supersedes"),
            invocations=tuple(data.get("invocations", ())),
        )


@dataclass(frozen=True)
class Comparison:
    before: str
    after: str
    mismatch: tuple[str, ...]
    verdicts: tuple[dict, ...]
    summary: dict

    @classmethod
    def from_dict(cls, data: dict) -> Comparison:
        return cls(data["before"], data["after"], tuple(data["mismatch"]),
                   tuple(data["verdicts"]), data["summary"])


@dataclass(frozen=True)
class CampaignLedger:
    id: str
    confirmed_budget_usd: float | None
    per_invocation_ceiling_usd: float
    spent_usd: float
    selftest: dict | None
    invocations: tuple[dict, ...]

    @classmethod
    def from_dict(cls, data: dict) -> CampaignLedger:
        budget = data.get("confirmed_budget_usd")
        return cls(
            id=data["id"], confirmed_budget_usd=None if budget is None else float(budget),
            per_invocation_ceiling_usd=float(data["per_invocation_ceiling_usd"]),
            spent_usd=float(data["spent_usd"]), selftest=data.get("selftest"),
            invocations=tuple(data.get("invocations", ())),
        )


Record = Union[BatchRecord, LoadRecord, Comparison, CampaignLedger]


def to_dict(record: Record) -> dict:
    return dataclasses.asdict(record)


def to_json(record: Record) -> str:
    return json.dumps(to_dict(record), sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def record_from_json(text: str) -> BatchRecord | LoadRecord:
    data = json.loads(text)
    if data.get("kind") == "behavior":
        return BatchRecord.from_dict(data)
    if data.get("kind") == "load":
        return LoadRecord.from_dict(data)
    raise ValueError(f"unknown record kind {data.get('kind')!r}; expected 'behavior' or 'load'")


def read_record(path: Path) -> BatchRecord | LoadRecord:
    return record_from_json(path.read_text())


def make_batch_id(now: datetime, config_id: str, variant: str) -> str:
    return f"{now:%Y%m%dT%H%M}Z-{config_id}-{variant}"


def trim_explanation(text: str | None) -> str | None:
    if text is None:
        return None
    return text[:EXPLANATION_LIMIT]


# Pattern classes that must never reach a committed file. Messages name the
# class and the field, never the matched value (rules/common/security.md).
_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("absolute path", re.compile(
        r"(?:^|[\s\"'`(=:,\[])/(?:home|Users|root|tmp|private|var|mnt|opt|srv)/")),
    ("windows path", re.compile(r"\b[A-Za-z]:\\")),
    ("sandbox root", re.compile(r"\bclaude-eval-[A-Za-z0-9]+")),
    ("email address", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")),
    ("api key", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}")),
    ("github token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}")),
    ("aws key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)

# OS account names that are also ordinary words; matching them would refuse
# honest records. Paths that contain them are caught as absolute paths anyway.
_GENERIC_USER_NAMES = frozenset({
    "root", "user", "users", "test", "admin", "runner", "ubuntu", "build",
    "ci", "dev", "developer", "node", "app", "guest", "vagrant", "ec2-user",
})


def _user_name_pattern() -> re.Pattern[str] | None:
    try:
        name = getpass.getuser()
    except (KeyError, OSError):  # no resolvable account: nothing to look for
        return None
    if len(name) < 4 or name.lower() in _GENERIC_USER_NAMES:
        return None
    return re.compile(rf"(?i)(?<![A-Za-z0-9]){re.escape(name)}(?![A-Za-z0-9])")


def _walk_strings(value: Any, path: str):
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from _walk_strings(key, f"{path}.<key>" if path else "<key>")
            yield from _walk_strings(item, f"{path}.{key}" if path else str(key))
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            yield from _walk_strings(item, f"{path}[{index}]")


def sanitize(record: Record) -> None:
    """Raise SanitizeError naming the first field that must not be committed."""
    patterns = list(_PATTERNS)
    user_pattern = _user_name_pattern()
    if user_pattern is not None:
        patterns.append(("user name", user_pattern))
    for field_path, text in _walk_strings(to_dict(record), ""):
        for pattern_class, pattern in patterns:
            if pattern.search(text):
                raise SanitizeError(
                    f"{field_path}: contains a {pattern_class}; refusing to write the record. "
                    "Scrub it at its source (research.md R9) and record the batch again."
                )


def write_record(path: Path, record: Record) -> None:
    """Write a new record; refuse to overwrite one (FR-003)."""
    sanitize(record)
    if path.exists():
        raise RecordExistsError(f"{path.name} already exists; records are append-only")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        handle.write(to_json(record))


def write_ledger(path: Path, ledger: CampaignLedger) -> None:
    """The campaign ledger is the one record rewritten in place."""
    sanitize(ledger)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(to_json(ledger), encoding="utf-8")
