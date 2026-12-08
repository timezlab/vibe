"""Fixed settings for skill-delta evals (specs/003-skill-delta-evals).

Adding a model configuration for a new release is a reviewed change to this
file; evals/README.md gives the procedure.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelConfig:
    id: str
    model: str
    # Set explicitly, even for a model's default, so the recorded value stays
    # true if the default changes (research R5). None leaves it unset, for the
    # echo model only.
    effort: str | None


CONFIGS: dict[str, ModelConfig] = {
    config.id: config
    for config in (
        ModelConfig("C1", "claude-opus-5-5", "medium"),
        ModelConfig("C2", "claude-sonnet-5-5", "high"),
        ModelConfig("C3", "claude-sonnet-5-5", "low"),
    )
}

# Stronger than Sonnet tier, and neither agent model under test. Sonnet 5
# misjudged a Vietnamese reply in calibration (research R6, revised).
JUDGE_MODEL = "claude-opus-5"
# Cheap model for the isolation self-test and the calibration echo cases. A
# full id, not an alias, so the isolation check can compare it to the init
# event's resolved model.
ECHO_MODEL = "claude-haiku-5-5"
ECHO_CONFIG = ModelConfig("echo", ECHO_MODEL, None)

# The runner always runs a with/without pair; each variant gives two arms
# (research R4).
VARIANTS: dict[str, dict[str, str]] = {
    "norules": {"with": "skill", "without": "bare"},
    "rules": {"with": "rules+skill", "without": "rules"},
}
ARMS = ("bare", "skill", "rules", "rules+skill")

PER_INVOCATION_CEILING_USD = 25.0
# Each self-test invocation is a single cheap run (research R8).
SELFTEST_CEILING_USD = 1.0
# A calibration invocation echoes a few prepared replies once each.
CALIBRATION_CEILING_USD = 1.0
MIN_BASELINE_RUNS = 3

# What a real session in this repo loads unconditionally (research R3).
RULES_README = "rules/README.md"
RULES_COMMON_GLOB = "rules/common/*.md"

# Names of the per-run sandbox roots the runner leaves under its temp dir
# with --keep-temp (research R14); cleanup deletes nothing else.
SANDBOX_ROOT_PATTERNS = (r"claude-eval-[A-Za-z0-9]+", r"e-[A-Za-z0-9]+")

# Tools a case can list that the runner only allows with an operator grant.
GATED_TOOL_NAMES = ("Bash", "PowerShell", "Write", "Edit", "NotebookEdit", "WebFetch")
GATED_TOOL_PREFIXES = ("mcp__",)
SHELL_TOOL_NAMES = ("Bash", "PowerShell")

CAMPAIGNS_DIR = "evals/campaigns"
SELFTEST_SKILL_DIR = "evals/selftest/probe-skill"
SELFTEST_RULES_CANARY = "VIBE-RULES-CANARY-0001"

# Every behavior record states what the measurement cannot see (Constitution
# II; research R3, R5).
LIMITATIONS = (
    "rules delivered via append_system_prompt, not as project instructions",
    "path-scoped language rule packs not included in the rules arms",
    "effort set via CLAUDE_CODE_EFFORT_LEVEL; checked by the self-test's behavior probe, not per run",
    "skill under test listed with a plugin namespace (<skill>:<skill>)",
)
LOAD_LIMITATIONS = LIMITATIONS[:3] + (
    "skills listed as vibe:<skill>; a real repo session lists them without a prefix",
)
