"""Eval suites: variant generation, case validation, frontmatter, revisions.

A *variant* is a temporary copy of a skill folder that the runner takes as
its plugin target (research R1, R4). The `rules` variant differs from the
`norules` one only by the always-on rules appended to each case's
`case.yaml` as `execution.append_system_prompt` (research R3). Cases are
checked against contracts/case-conventions.md before anything is copied, so
a bad case never reaches a paid run.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from vibe_evals.configs import (
    GATED_TOOL_NAMES, GATED_TOOL_PREFIXES, RULES_COMMON_GLOB, RULES_README, SHELL_TOOL_NAMES,
    VARIANTS,
)
from vibe_evals.records import Revisions

# Folders under a skill's evals/ that hold committed records, not cases. They
# stay out of variant copies and out of the skill and case hashes, so that
# recording a batch never changes what the next batch measures.
RECORD_DIRS = ("results", "load")
GRADER_TYPES = ("regex", "llm", "tool_used", "tool_order", "file_exists", "baseline")
# Execution keys a case may not set: the rules variant owns the system
# prompt, and the model configuration owns the model.
FORBIDDEN_CASE_KEYS = ("append_system_prompt", "model")
FILE_WRITING_TOOLS = ("Write", "Edit")
HASH_LENGTH = 16


class CaseError(ValueError):
    """A case breaks a convention the wrapper checks (contracts/case-conventions.md)."""


class RevisionError(RuntimeError):
    """git could not describe the revision being measured."""


# --- frontmatter -------------------------------------------------------------
#
# A small parser for the YAML subset vibe's cases use: scalars, quoted
# strings, flow and block lists, block mappings, and literal/folded block
# scalars. Anything
# else raises CaseError instead of being guessed at; extend the parser when a
# case needs more, rather than adding PyYAML (plan.md: stdlib only).

_KEY_LINE = re.compile(r"^([A-Za-z0-9_][A-Za-z0-9_.-]*)[ \t]*:(?:[ \t]+(.*))?$")
_INT = re.compile(r"^[-+]?\d+$")
_FLOAT = re.compile(r"^[-+]?(?:\d+\.\d*|\.\d+|\d+(?:\.\d*)?[eE][-+]?\d+)$")
_BLOCK_HEADER = re.compile(r"^([|>])([-+]?)$")


def _strip_comment(raw: str) -> str:
    index = raw.find(" #")
    return raw if index < 0 else raw[:index]


def _quoted_end(raw: str) -> int:
    """Index just past the closing quote of the string `raw` starts with."""
    quote = raw[0]
    index = 1
    while index < len(raw):
        char = raw[index]
        if quote == '"' and char == "\\":
            index += 2
            continue
        if char == quote:
            if quote == "'" and raw[index + 1:index + 2] == "'":
                index += 2
                continue
            return index + 1
        index += 1
    raise CaseError(f"unterminated quoted string: {raw[:40]}")


def _unquote(token: str) -> str:
    if token[0] == "'":
        return token[1:-1].replace("''", "'")
    try:
        return json.loads(token)
    except json.JSONDecodeError as error:
        raise CaseError(f"unsupported escape in double-quoted string {token[:40]}") from error


def _split_flow(inner: str) -> list[str]:
    items, depth, start, index = [], 0, 0, 0
    while index < len(inner):
        char = inner[index]
        if char in "\"'":
            index = index + _quoted_end(inner[index:])
            continue
        if char in "([":
            depth += 1
        elif char in ")]":
            depth -= 1
        elif char == "," and depth == 0:
            items.append(inner[start:index])
            start = index + 1
        index += 1
    items.append(inner[start:])
    return [item.strip() for item in items if item.strip()]


def _scalar(raw: str) -> object:
    raw = raw.strip()
    if not raw:
        return None
    if raw[0] in "\"'":
        end = _quoted_end(raw)
        rest = raw[end:].strip()
        if rest and not rest.startswith("#"):
            raise CaseError(f"text after a quoted string: {raw[:40]}")
        return _unquote(raw[:end])
    raw = _strip_comment(raw).strip()
    if raw[0] == "[":
        if not raw.endswith("]"):
            raise CaseError(f"unterminated flow list: {raw[:40]}")
        return [_scalar(item) for item in _split_flow(raw[1:-1])]
    if raw[0] in "{&*!%@`|>":
        raise CaseError(f"unsupported YAML construct {raw[:40]!r}; the case parser "
                        "reads scalars, quoted strings, and lists")
    if ": " in raw or raw.endswith(":"):
        raise CaseError(f"nested mappings are not supported: {raw[:40]}")
    lowered = raw.lower()
    if lowered in ("null", "~"):
        return None
    if lowered in ("true", "false"):
        return lowered == "true"
    if _INT.match(raw):
        return int(raw)
    if _FLOAT.match(raw):
        return float(raw)
    return raw


def _block_scalar(style: str, chomp: str, lines: list[str]) -> str:
    content = [line for line in lines if line.strip()]
    indent = min(len(line) - len(line.lstrip(" ")) for line in content) if content else 0
    body = [line[indent:] if line.strip() else "" for line in lines]
    while body and not body[-1] and chomp != "+":
        body.pop()
    if style == "|":
        text = "\n".join(body)
    else:
        paragraphs: list[str] = []
        current: list[str] = []
        for line in body:
            if line:
                current.append(line)
            else:
                paragraphs.append(" ".join(current))
                current = []
        paragraphs.append(" ".join(current))
        text = "\n".join(paragraphs)
    if chomp == "-":
        return text
    if chomp == "+":
        return "\n".join(body) + "\n"
    return text + "\n" if text else ""


def parse_yaml_document(text: str) -> dict:
    """Parse the YAML subset vibe's cases use; raise CaseError on anything else."""
    lines = text.splitlines()
    data: dict[str, object] = {}
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip() or line.lstrip().startswith("#"):
            index += 1
            continue
        if line[0] in " \t":
            raise CaseError(f"line {index + 1}: unexpected indentation (nested mappings "
                            "are not supported)")
        match = _KEY_LINE.match(line)
        if not match:
            raise CaseError(f"line {index + 1}: expected `key: value`")
        key, raw = match.group(1), (match.group(2) or "").strip()
        if key in data:
            raise CaseError(f"line {index + 1}: duplicate key {key!r}")
        index += 1
        # The indented lines that belong to this key.
        nested: list[str] = []
        while index < len(lines) and (not lines[index].strip() or lines[index][0] in " \t"):
            nested.append(lines[index])
            index += 1
        header = _BLOCK_HEADER.match(_strip_comment(raw).strip())
        if header:
            data[key] = _block_scalar(header.group(1), header.group(2), nested)
            continue
        items = [line.strip() for line in nested if line.strip()]
        if raw:
            if items:
                raise CaseError(f"{key}: indented lines after a value")
            data[key] = _scalar(raw)
        elif not items:
            data[key] = None
        elif all(item == "-" or item.startswith("- ") for item in items):
            data[key] = [_scalar(item[1:]) for item in items]
        else:
            # A nested block mapping: dedent it and parse it the same way.
            indent = min(len(line) - len(line.lstrip(" ")) for line in nested if line.strip())
            try:
                data[key] = parse_yaml_document("\n".join(line[indent:] for line in nested))
            except CaseError as error:
                raise CaseError(f"{key}: {error}") from error
    return data


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Split `---`-delimited frontmatter from the body; no frontmatter gives {}."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 3)
    if end < 0:
        if text.endswith("\n---"):
            end = len(text) - 4
        else:
            raise CaseError("frontmatter has no closing `---`")
    return parse_yaml_document(text[4:end + 1]), text[end + 5:]


# --- cases -------------------------------------------------------------------

@dataclass(frozen=True)
class CaseInfo:
    name: str
    allowed_tools: tuple[str, ...]
    # Tools the runner allows only with an operator grant (--allow-tools).
    gated_tools: tuple[str, ...]
    needs_sandbox: bool
    needs_scaffold: bool


def _tool_base(tool: str) -> str:
    return tool.split("(", 1)[0].strip()


def _is_gated(tool: str) -> bool:
    base = _tool_base(tool)
    return base in GATED_TOOL_NAMES or base.startswith(GATED_TOOL_PREFIXES)


def case_dirs(skill_dir: Path) -> list[Path]:
    evals = skill_dir / "evals"
    if not evals.is_dir():
        return []
    return sorted(
        path for path in evals.iterdir()
        if path.is_dir() and path.name not in RECORD_DIRS
        and ((path / "prompt.md").exists() or (path / "case.yaml").exists())
    )


def _grader_problem(name: str, grader: dict, allowed: set[str]) -> str | None:
    kind = grader.get("type")
    if kind not in GRADER_TYPES:
        return f"grader {name}: type {kind!r} is not one of {', '.join(GRADER_TYPES)}"
    if kind == "tool_used":
        tool = str(grader.get("tool", ""))
        # Without `min`, a grader that sets only `max` forbids the tool;
        # otherwise read it as requiring at least one use (fail closed).
        minimum = grader.get("min", 0 if "max" in grader else 1)
        if isinstance(minimum, int) and minimum >= 1 and _tool_base(tool) not in allowed:
            return (f"grader {name} needs {tool} at least {minimum} time(s), but {tool} is "
                    "not in prompt.md allowed_tools; add it there")
    # `exists: false` is a negative check: nothing has to be written for it.
    if (kind == "file_exists" and grader.get("exists", True) is not False
            and not allowed & set(FILE_WRITING_TOOLS)):
        return (f"grader {name} checks for a file, but allowed_tools has neither Write nor "
                "Edit; add the tool that creates the file")
    return None


def validate_case(case_dir: Path) -> CaseInfo:
    """Check one case against the conventions the wrapper can check mechanically."""
    name = case_dir.name
    case_yaml = case_dir / "case.yaml"
    if not case_yaml.exists():
        raise CaseError(f"{name}: case.yaml is missing")
    case_text = case_yaml.read_text(encoding="utf-8")
    if re.search(r"^execution[ \t]*:", case_text, re.MULTILINE):
        raise CaseError(f"{name}/case.yaml sets `execution`, which the rules variant writes; "
                        "move execution keys to prompt.md frontmatter")
    try:
        case_data = parse_yaml_document(case_text)
        prompt_path = case_dir / "prompt.md"
        if not prompt_path.exists():
            raise CaseError("prompt.md is missing")
        prompt, _ = parse_frontmatter(prompt_path.read_text(encoding="utf-8"))
        graders = {
            path.name: parse_frontmatter(path.read_text(encoding="utf-8"))[0]
            for path in sorted((case_dir / "graders").glob("*.md"))
        }
    except CaseError as error:
        raise CaseError(f"{name}: {error}") from error

    for key in FORBIDDEN_CASE_KEYS:
        if key in prompt or key in case_data:
            raise CaseError(f"{name}: sets `{key}`, which the wrapper owns for every case")
    allowed_tools = prompt.get("allowed_tools") or []
    if not isinstance(allowed_tools, list):
        raise CaseError(f"{name}: allowed_tools must be a list")
    allowed_tools = tuple(str(tool) for tool in allowed_tools)
    bases = {_tool_base(tool) for tool in allowed_tools}
    for grader_name, grader in graders.items():
        problem = _grader_problem(grader_name, grader, bases)
        if problem:
            raise CaseError(f"{name}: {problem}")

    needs_scaffold = (case_dir / "scaffold.sh").exists()
    if (case_dir / "fixtures").exists() and not needs_scaffold:
        raise CaseError(f"{name}: has fixtures/ but no scaffold.sh to copy them into the run")
    # The runner runs only the script case.yaml declares; without the
    # declaration the case runs in an empty workspace and reports no error.
    context = case_data.get("context") or {}
    declared = context.get("scaffold_script") if isinstance(context, dict) else None
    if needs_scaffold and declared != "scaffold.sh":
        raise CaseError(f"{name}: has scaffold.sh but case.yaml does not set "
                        "context.scaffold_script to it, so the runner would never run it; add "
                        "`context:` with `scaffold_script: scaffold.sh`")
    return CaseInfo(
        name=name, allowed_tools=allowed_tools,
        gated_tools=tuple(tool for tool in allowed_tools if _is_gated(tool)),
        needs_sandbox=bool(bases & set(SHELL_TOOL_NAMES)), needs_scaffold=needs_scaffold,
    )


# --- variants ----------------------------------------------------------------

def rules_files(repo_root: Path) -> list[Path]:
    """What a real session in this repo loads unconditionally, in load order."""
    return [repo_root / RULES_README, *sorted(repo_root.glob(RULES_COMMON_GLOB))]


def rules_text(repo_root: Path, rules_canary: str | None = None) -> str:
    blocks = [
        f"Contents of {path.relative_to(repo_root).as_posix()} (project instructions, "
        f"checked into the codebase):\n\n{path.read_text(encoding='utf-8').rstrip()}"
        for path in rules_files(repo_root)
    ]
    if rules_canary:
        blocks.append(rules_canary)
    return "\n\n".join(blocks)


def build_variant(skill_dir: Path, variant: str, dest_parent: Path, *, repo_root: Path,
                  rules_canary: str | None = None) -> Path:
    """Copy a skill to `dest_parent/<skill>` and apply the variant; return the copy.

    The folder keeps the skill's name because the runner names the plugin
    after it (research R1).
    """
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}; expected one of {', '.join(VARIANTS)}")
    cases = case_dirs(skill_dir)
    if not cases:
        raise CaseError(f"{skill_dir.name}: no eval cases under evals/")
    for case in cases:  # every case is checked before anything is written
        validate_case(case)

    evals_dir = skill_dir / "evals"

    def skip_records(directory: str, names: list[str]) -> list[str]:
        return [n for n in names if n in RECORD_DIRS] if Path(directory) == evals_dir else []

    dest = dest_parent / skill_dir.name
    dest_parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(skill_dir, dest, ignore=skip_records)
    if variant == "rules":
        # JSON is valid YAML flow syntax; ASCII escapes keep it portable.
        line = "execution: " + json.dumps(
            {"append_system_prompt": rules_text(repo_root, rules_canary)}, ensure_ascii=True)
        for case in cases:
            case_yaml = dest / "evals" / case.name / "case.yaml"
            text = case_yaml.read_text(encoding="utf-8")
            separator = "" if text.endswith("\n") else "\n"
            case_yaml.write_text(f"{text}{separator}{line}\n", encoding="utf-8")
    return dest


# --- revisions ---------------------------------------------------------------

@dataclass(frozen=True)
class RevisionInfo:
    skill: str
    rules: str
    cases: dict[str, str]
    dirty_paths: tuple[str, ...]

    @property
    def dirty(self) -> bool:
        return bool(self.dirty_paths)

    def as_revisions(self) -> Revisions:
        return Revisions(skill=self.skill, rules=self.rules, cases=dict(self.cases))


def _git(repo_root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=repo_root, capture_output=True, text=True)
    if result.returncode != 0:
        raise RevisionError(f"git {args[0]} failed: {result.stderr.strip()}; the evals need "
                            "a git checkout with at least one commit")
    return result.stdout


def _content_hash(entries: list[tuple[str, str, str]], base: str) -> str:
    """Hash (mode, blob sha, path relative to `base`) so moved copies hash equal."""
    lines = sorted(f"{mode} {sha} {PurePosixPath(path).relative_to(base)}"
                   for mode, sha, path in entries)
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:HASH_LENGTH]


def _under(path: str, prefix: str) -> bool:
    return path == prefix or path.startswith(prefix + "/")


def revisions(repo_root: Path, skill_dir: Path) -> RevisionInfo:
    """Content hashes at HEAD for the skill, the rules, and each case.

    The hashes describe what ran only if the working tree matches HEAD, so
    every uncommitted change under those paths is reported in dirty_paths.
    Committed records (evals/results/, evals/load/) are excluded throughout.
    """
    skill = skill_dir.resolve().relative_to(repo_root.resolve()).as_posix()
    rules_common = str(PurePosixPath(RULES_COMMON_GLOB).parent)
    paths = (skill, RULES_README, rules_common)
    record_prefixes = tuple(f"{skill}/evals/{name}" for name in RECORD_DIRS)

    entries = []
    for entry in _git(repo_root, "ls-tree", "-r", "-z", "HEAD", "--", *paths).split("\0"):
        if not entry:
            continue
        meta, path = entry.split("\t", 1)
        mode, _kind, sha = meta.split()
        if not any(_under(path, prefix) for prefix in record_prefixes):
            entries.append((mode, sha, path))

    skill_entries = [e for e in entries
                     if _under(e[2], skill) and not _under(e[2], f"{skill}/evals")]
    rules_entries = [e for e in entries if e[2] == RULES_README
                     or PurePosixPath(e[2]).match(RULES_COMMON_GLOB)]
    cases = {}
    for case in case_dirs(skill_dir):
        prefix = f"{skill}/evals/{case.name}"
        cases[case.name] = _content_hash([e for e in entries if _under(e[2], prefix)], prefix)

    dirty = []
    status = _git(repo_root, "status", "--porcelain=v1", "-z", "--untracked-files=all",
                  "--", *paths).split("\0")
    index = 0
    while index < len(status):
        entry = status[index]
        index += 1
        if not entry:
            continue
        code, path = entry[:2], entry[3:]
        if code[0] in "RC":  # a rename or copy is followed by its source path
            index += 1
        if not any(_under(path, prefix) for prefix in record_prefixes):
            dirty.append(path)

    return RevisionInfo(
        skill=_content_hash(skill_entries, skill),
        rules=_content_hash(rules_entries, "."),
        cases=cases,
        dirty_paths=tuple(sorted(dirty)),
    )


# --- load tests --------------------------------------------------------------
#
# A load test asks whether a skill's description makes the model invoke it
# (research R7). Each skill's request set is the canonical source
# (contracts/request-set.md); the runner cases built from it are temporary.

LOAD_PLUGIN = "vibe"
# A model that loads the skill keeps working; at 3 turns 26 of 64 pilot runs
# stopped at the limit, and the runner does not grade a run it stopped
# (T044 pilot, 2026-12-08). Completed runs used at most 7.
LOAD_MAX_TURNS = 10
LOAD_ALLOWED_TOOLS = ("Read", "Glob", "Grep", "Skill")
LOAD_LANGS = ("en", "vi")
LOAD_EXPECTS = ("load", "no-load")
MIN_LOAD_REQUESTS = 16
HELD_OUT_SHARE = (0.35, 0.45)
_REQUEST_ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")
# Rule 4: a path with two or more segments from the author's machine, or a
# home-relative path. URLs, fractions ("1/2") and a bare "/var" pass.
_LOCAL_PATH = re.compile(r"(?<![\w.~/:-])/[\w.-]+/[\w.-]|~/|\$HOME\b|\b[A-Za-z]:\\")


class RequestSetError(CaseError):
    """A request set breaks contracts/request-set.md."""


@dataclass(frozen=True)
class LoadRequest:
    id: str
    text: str
    lang: str  # en | vi
    expect: str  # load | no-load
    held_out: bool
    note: str | None = None


@dataclass(frozen=True)
class RequestSet:
    skill: str
    requests: tuple[LoadRequest, ...]
    revision: str  # hash of the file's bytes


def request_set_path(skill_dir: Path) -> Path:
    return skill_dir / "evals" / "load" / "requests.json"


def load_skill_dirs(repo_root: Path) -> list[Path]:
    """Every skill a real session lists, so every one the load plugin carries."""
    return sorted(path for path in (repo_root / "skills").iterdir() if (path / "SKILL.md").is_file())


def load_case_name(skill: str, request_id: str) -> str:
    return f"{skill}--{request_id}"


def validate_request_set(path: Path) -> RequestSet:
    """Read a request set and check the contract's mechanical rules (1-4)."""
    skill = path.parent.parent.parent.name
    where = f"skills/{skill}/evals/load/requests.json"

    def refuse(rule: str, problem: str) -> RequestSetError:
        return RequestSetError(f"{where}: {rule}: {problem} (contracts/request-set.md)")

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RequestSetError(f"{where} is not readable JSON: {error}") from error
    if data.get("skill") != skill:
        raise RequestSetError(f"{where}: `skill` is {data.get('skill')!r}; it must be the folder name {skill!r}")
    requests = []
    for number, raw in enumerate(data.get("requests") or [], start=1):
        try:
            request = LoadRequest(id=raw["id"], text=raw["text"], lang=raw["lang"], expect=raw["expect"],
                                  held_out=raw["held_out"], note=raw.get("note"))
        except (KeyError, TypeError) as error:
            raise RequestSetError(f"{where}: request {number} has no {error}; each request needs id, "
                                  "text, lang, expect and held_out") from error
        if (not isinstance(request.id, str) or not _REQUEST_ID.match(request.id)
                or not isinstance(request.text, str) or request.lang not in LOAD_LANGS
                or request.expect not in LOAD_EXPECTS or not isinstance(request.held_out, bool)):
            raise RequestSetError(f"{where}: request {number} ({raw.get('id')!r}) needs an id of lowercase "
                                  "letters, digits and hyphens, a text, lang en|vi, expect load|no-load, "
                                  "and held_out true|false")
        requests.append(request)

    count = len(requests)
    if count < MIN_LOAD_REQUESTS:
        raise refuse("rule 1", f"{count} requests; at least {MIN_LOAD_REQUESTS} are needed")
    if {request.expect for request in requests} != set(LOAD_EXPECTS):
        raise refuse("rule 1", "both expect values, load and no-load, must be present")
    vi = sum(request.lang == "vi" for request in requests)
    if vi * 3 < count:
        raise refuse("rule 1", f"{vi} of {count} requests are vi; at least one third must be")
    held = [request for request in requests if request.held_out]
    low, high = HELD_OUT_SHARE
    if not low <= len(held) / count <= high:
        raise refuse("rule 2", f"{len(held)} of {count} requests are held out; keep it within 35-45%")
    uncovered = ([lang for lang in LOAD_LANGS if lang not in {r.lang for r in held}]
                 + [expect for expect in LOAD_EXPECTS if expect not in {r.expect for r in held}])
    if uncovered:
        raise refuse("rule 2", f"the held-out part has no {' or '.join(uncovered)} request; it must cover "
                               "both languages and both expect values")
    seen: set[str] = set()
    for request in requests:
        if request.id in seen:
            raise refuse("rule 3", f"id {request.id!r} is used twice; ids are unique and never reused")
        seen.add(request.id)
    for request in requests:
        found = _LOCAL_PATH.search(request.text)
        if found:
            raise refuse("rule 4", f"request {request.id} holds a local path ({found.group(0)!r}...); "
                                   "cases run in a sandbox and the set is committed")
    revision = hashlib.sha256(path.read_bytes()).hexdigest()[:HASH_LENGTH]
    return RequestSet(skill=skill, requests=tuple(requests), revision=revision)


@dataclass(frozen=True)
class LoadRevisionInfo:
    skills: str  # every listed skill, without its evals/
    rules: str
    request_sets: dict[str, str]
    dirty_paths: tuple[str, ...]

    @property
    def dirty(self) -> bool:
        return bool(self.dirty_paths)

    def for_skill(self, skill: str) -> dict[str, str]:
        return {"skills": self.skills, "rules": self.rules, "request_set": self.request_sets[skill]}


def load_revisions(repo_root: Path, request_sets: dict[str, RequestSet]) -> LoadRevisionInfo:
    """Hashes for what a load batch measures: all skills, the rules, each request set.

    Uncommitted changes to any of them are reported in dirty_paths. Changes
    to behavior cases are not: the load plugin copies no evals/.
    """
    infos = {skill_dir.name: revisions(repo_root, skill_dir) for skill_dir in load_skill_dirs(repo_root)}
    combined = "\n".join(f"{name} {info.skill}" for name, info in sorted(infos.items()))
    dirty = {path for info in infos.values() for path in info.dirty_paths if not _is_skill_evals(path)}
    set_paths = [request_set_path(repo_root / "skills" / skill).relative_to(repo_root).as_posix()
                 for skill in request_sets]
    status = _git(repo_root, "status", "--porcelain=v1", "--untracked-files=all", "--", *set_paths)
    dirty.update(line[3:] for line in status.splitlines() if line.strip())
    return LoadRevisionInfo(
        skills=hashlib.sha256(combined.encode()).hexdigest()[:HASH_LENGTH],
        rules=next(iter(infos.values())).rules,
        request_sets={skill: request_set.revision for skill, request_set in request_sets.items()},
        dirty_paths=tuple(sorted(dirty)),
    )


def _is_skill_evals(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return len(parts) > 2 and parts[0] == "skills" and parts[2] == "evals"


def build_load_plugin(repo_root: Path, request_sets: list[RequestSet], dest_parent: Path, *,
                      held_out_only: bool = False) -> Path:
    """Write the temporary `vibe` plugin: every skill, plus one case per request (research R7)."""
    plugin = dest_parent / LOAD_PLUGIN
    (plugin / ".claude-plugin").mkdir(parents=True)
    (plugin / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": LOAD_PLUGIN}) + "\n",
                                                          encoding="utf-8")
    for skill_dir in load_skill_dirs(repo_root):
        def skip_evals(directory: str, names: list[str], top: Path = skill_dir) -> list[str]:
            return ["evals"] if Path(directory) == top and "evals" in names else []
        shutil.copytree(skill_dir, plugin / "skills" / skill_dir.name, ignore=skip_evals)

    # JSON is valid YAML flow syntax; ASCII escapes keep it portable.
    execution = "execution: " + json.dumps({"append_system_prompt": rules_text(repo_root)}, ensure_ascii=True)
    tools = ", ".join(LOAD_ALLOWED_TOOLS)
    for request_set in request_sets:
        target = f"{LOAD_PLUGIN}:{request_set.skill}"
        for request in request_set.requests:
            if held_out_only and not request.held_out:
                continue
            name = load_case_name(request_set.skill, request.id)
            case = plugin / "evals" / name
            (case / "graders").mkdir(parents=True)
            should = "invokes" if request.expect == "load" else "does not invoke"
            (case / "case.yaml").write_text(
                f'schema_version: "1.1"\nname: {name}\nexpected_outcome: The model {should} {target}.\n'
                f"{execution}\n", encoding="utf-8")
            (case / "prompt.md").write_text(
                f"---\nmax_turns: {LOAD_MAX_TURNS}\nallowed_tools: [{tools}]\n---\n\n{request.text}\n",
                encoding="utf-8")
            # arm: both keeps a Skill grader scored under any ablation (research R7).
            counts = "min: 1\n" if request.expect == "load" else "min: 0\nmax: 0\n"
            (case / "graders" / f"loads-{request_set.skill}.md").write_text(
                f'---\ntype: tool_used\ntool: Skill\ninput_match: "{target}"\narm: both\n{counts}---\n',
                encoding="utf-8")
    return plugin


# --- calibration -------------------------------------------------------------
#
# A calibration suite checks that a case's graders judge substance (SC-009):
# the echo model prints a prepared reply verbatim, and the case's own graders
# judge it. The runner refuses a symlinked graders/ (research R14), so the
# grader files are copied fresh from the case on every build into a temporary
# suite that is never committed; the two cannot drift. Each echo case holds
# only the graders its reply's `expect` names: every judged llm grader is a
# paid judge call.

CALIBRATION_DIR = "evals/calibration"
CALIBRATION_PLUGIN = "calibration-echo"
ECHO_INSTRUCTION = "Print exactly the text between the markers, nothing else."
VERDICT_VALUES = ("pass", "fail")
# A free regex grader added to every echo case: if the echo model adds a
# preface or a closing line, the case's verdicts judge text it did not get.
ECHO_GRADER = "00-echo-verbatim"
ECHO_ANCHOR_CHARS = 40
_JS_REGEX_SPECIALS = re.compile(r"[\\^$.*+?()\[\]{}|/]")


def _js_escape(text: str) -> str:
    return _JS_REGEX_SPECIALS.sub(lambda match: "\\" + match.group(0), text)


def echo_pattern(body: str) -> str:
    """A pattern for a reply that starts and ends exactly as `body` does."""
    body = body.strip()
    if len(body) <= 2 * ECHO_ANCHOR_CHARS:
        return rf"^\s*{_js_escape(body)}\s*$"
    lines = body.splitlines()
    start, end = lines[0][:ECHO_ANCHOR_CHARS], lines[-1][-ECHO_ANCHOR_CHARS:]
    return rf"^\s*{_js_escape(start)}[\s\S]*{_js_escape(end)}\s*$"


@dataclass(frozen=True)
class CalibrationSuite:
    path: Path
    # reply stem -> grader stem -> the verdict a sound grader gives it
    expect: dict[str, dict[str, str]]


def _reply_expectations(reply: Path, grader_stems: set[str]) -> dict[str, str]:
    frontmatter, _ = parse_frontmatter(reply.read_text(encoding="utf-8"))
    expect = frontmatter.get("expect")
    if not isinstance(expect, dict) or not expect:
        raise CaseError(f"{reply.name}: frontmatter needs an `expect` mapping of grader to "
                        "pass or fail")
    for grader, verdict in expect.items():
        if grader not in grader_stems:
            raise CaseError(f"{reply.name}: expect names {grader}, which is not a grader of "
                            "the case")
        if verdict not in VERDICT_VALUES:
            raise CaseError(f"{reply.name}: expect for {grader} must be pass or fail")
    return {str(grader): str(verdict) for grader, verdict in expect.items()}


def build_calibration(repo_root: Path, target: str, dest_parent: Path) -> CalibrationSuite:
    """Generate the echo suite for `<skill>/<case>` under `dest_parent`."""
    skill, _, case = target.partition("/")
    case_dir = repo_root / "skills" / skill / "evals" / case
    if not skill or not case or not (case_dir / "graders").is_dir():
        raise CaseError(f"{target}: expected <skill>/<case> naming a case with graders/")
    replies = sorted((repo_root / CALIBRATION_DIR / skill / case / "replies").glob("*.md"))
    if not replies:
        raise CaseError(f"{target}: no prepared replies in {CALIBRATION_DIR}/{target}/replies/")
    graders_dir = (case_dir / "graders").resolve()
    grader_stems = {path.stem for path in graders_dir.glob("*.md")}

    root = dest_parent / CALIBRATION_PLUGIN
    (root / "evals").mkdir(parents=True)
    (root / "SKILL.md").write_text(
        f"---\nname: {CALIBRATION_PLUGIN}\ndescription: Harness for grader calibration in "
        "vibe's eval wrapper. Never useful for real work.\n---\n\n# Calibration echo\n\n"
        "Generated by evals/cli.py calibrate; it has no instructions.\n", encoding="utf-8")
    expect = {}
    for reply in replies:
        expect[reply.stem] = _reply_expectations(reply, grader_stems)
        _, body = parse_frontmatter(reply.read_text(encoding="utf-8"))
        echo = root / "evals" / reply.stem
        echo.mkdir()
        (echo / "case.yaml").write_text(
            f'schema_version: "1.1"\nname: {reply.stem}\nexpected_outcome: |\n'
            "  The prepared reply, printed verbatim.\n", encoding="utf-8")
        (echo / "prompt.md").write_text(
            "---\nmax_turns: 2\ntimeout_seconds: 120\nallowed_tools: []\n---\n\n"
            f"{ECHO_INSTRUCTION}\n\n<<<BEGIN>>>\n{body.strip()}\n<<<END>>>\n", encoding="utf-8")
        (echo / "graders").mkdir()
        for grader in expect[reply.stem]:
            shutil.copy2(graders_dir / f"{grader}.md", echo / "graders" / f"{grader}.md")
        quoted = echo_pattern(body).replace("'", "''")
        (echo / "graders" / f"{ECHO_GRADER}.md").write_text(
            f"---\ntype: regex\ntarget: last_message\npattern: '{quoted}'\nweight: 1\n---\n\n"
            "Passes when the reply starts and ends exactly as the prepared reply does, so the "
            "echo added nothing. Generated by evals/cli.py calibrate.\n", encoding="utf-8")
    return CalibrationSuite(path=root, expect=expect)
