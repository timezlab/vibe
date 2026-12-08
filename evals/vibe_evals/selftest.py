"""Pass/fail rules for the isolation and effort self-test (research R8).

The probe skill's isolation case quotes every CANARY token the model can
see. Each canary must show up exactly where the design says it should:

- the rules canary in both arms of the rules variant and nowhere else
  (rules injection works, and only there);
- the skill canary in with arms only (the ablation really removes the
  skill);
- a user-level canary never (the runner's fresh config hides the
  operator's own files).

The effort probe must use fewer thinking tokens at C3 (low) than at C2
(high), since the trace cannot report effort directly (research R5).
"""

from __future__ import annotations

from vibe_evals.configs import VARIANTS
from vibe_evals.records import RunRecord

# Substrings of the probe's grader file names (evals/selftest/probe-skill).
RULES_CANARY = "rules-canary"
SKILL_CANARY = "skill-canary"
GLOBAL_CANARY = "global-canary"


def _expected(grader: str, variant: str, is_with_arm: bool) -> bool | None:
    if RULES_CANARY in grader:
        return variant == "rules"
    if SKILL_CANARY in grader:
        return is_with_arm
    if GLOBAL_CANARY in grader:
        return False
    return None  # not a canary grader; it does not decide the self-test


def _label(grader: str) -> str:
    for marker in (RULES_CANARY, SKILL_CANARY, GLOBAL_CANARY):
        if marker in grader:
            return marker.replace("-", " ")
    return grader


def failures(isolation: dict[str, list[RunRecord]],
             effort_thinking: dict[str, int | None]) -> list[str]:
    """Every broken expectation, worded for the operator; empty means passed."""
    found = []
    for variant in VARIANTS:
        runs = isolation.get(variant) or []
        if not runs:
            found.append(f"no isolation runs for the {variant} variant")
        with_arm = VARIANTS[variant]["with"]
        for run in runs:
            where = f"{variant} variant, {run.arm} arm"
            if run.error:
                found.append(f"{where}: the run failed ({run.error})")
                continue
            if not run.isolation_ok:
                found.append(f"{where}: isolation check failed: {'; '.join(run.isolation_notes)}")
            seen = set()
            for grader in run.graders:
                expected = _expected(grader.name, variant, run.arm == with_arm)
                if expected is None:
                    continue
                seen.add(_label(grader.name))
                if grader.verdict == "errored":
                    found.append(f"{where}: {_label(grader.name)} grader was not judged")
                elif (grader.verdict == "pass") != expected:
                    state = "present" if grader.verdict == "pass" else "absent"
                    found.append(f"{where}: {_label(grader.name)} is {state}, expected "
                                 f"{'present' if expected else 'absent'}")
            for marker in (RULES_CANARY, SKILL_CANARY, GLOBAL_CANARY):
                if marker.replace("-", " ") not in seen:
                    found.append(f"{where}: no {marker.replace('-', ' ')} grader in the run")

    high, low = effort_thinking.get("C2"), effort_thinking.get("C3")
    if high is None or low is None:
        found.append("effort probe: thinking tokens missing from a trace")
    elif not low < high:
        found.append(f"effort probe: C3 (low) used {low} thinking tokens, not fewer than "
                     f"C2 (high) with {high}; the effort setting may not reach the runs")
    return found
