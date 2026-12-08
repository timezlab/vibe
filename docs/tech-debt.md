# Tech Debt

Add entries below using the schema in the comment — one `##` section per
item, newest last. Undecided product choices are not debt; they belong in
[roadmap decision gates](product/roadmap.md#open-decision-gates).

<!--
Entry schema — copy for each new item:

## TD-NNN: <short title>
- **Where:** <file/module path>
- **Symptom:** <what you observe when it bites>
- **Why deferred:** <the reason it wasn't fixed now>
- **Trigger to fix:** <the signal that makes fixing it worthwhile>
- **Created:** YYYY-MM-DD
-->

## TD-001: Windows backup path is documented-only
- **Where:** `hooks/learned/lib/learned_store.py` (`_data_home`)
- **Symptom:** `%LOCALAPPDATA%\vibe\backup\` resolution is untested on a real Windows host; a path or permission quirk would surface as a silent backup miss (backup is best-effort).
- **Why deferred:** no Windows CI in the repo; the feature targets Linux/macOS first (plan.md Technical Context).
- **Trigger to fix:** first Windows user of the learned pack, or Windows CI landing.
- **Created:** 2026-07-23

## TD-002: Instinct confidence is informational, never updated
- **Where:** `hooks/learned/` (instinct `confidence` field)
- **Symptom:** confidence is set once at creation from evidence count (2 → 0.5, 3–5 → 0.7, >5 → 0.85) and never moves on confirm/contradict; readers may over-trust a stale number.
- **Why deferred:** deliberate (research.md D4): the ECC reference implements confidence updates as prompt text with zero enforcing code, and the human review verdict is the actual quality gate. An update mechanism needs real usage data to design.
- **Trigger to fix:** evidence that recency-first selection misranks instincts, or a follow-up feature wiring deterministic updates to review events.
- **Created:** 2026-07-23

## TD-003: Secret-scrub patterns duplicated across hook packs
- **Where:** `hooks/learned/lib/learned_store.py` and `hooks/security/protect-secrets.py`
- **Symptom:** the credential-shape regex list exists in both packs (copied with a provenance comment so each pack stays independently copyable); a pattern added to one can be missed in the other.
- **Why deferred:** packs are distributed by copying directories; a shared import would couple them (ADR 0005 — no plugin distribution for shared code).
- **Trigger to fix:** `vibe sync` gaining a build step that can inject a single pattern source into both packs.
- **Created:** 2026-07-23

## TD-004: Always-on rules outgrew ADR 0007's "one small common file"
- **Where:** `rules/` (loaded through the `.claude/rules` symlink)
- **Symptom:** `rules/common/` is now four files (coding-style, security, agent-behavior, communication), about 3.7K tokens, and `rules/README.md` (maintainer docs, about 0.5K tokens) loads with them as project instructions — about 4.2K tokens in every session, roughly 500 of which repeat Claude Code's own system prompt.
- **Why deferred:** which lines earn their cost is unmeasured; trimming without a no-rules eval arm risks cutting what works ([harness review 2026-12-07](reference/harness-review-2026-12-07.md) §5, items 1.1 and 2.6).
- **Trigger to fix:** the skill-delta evals (review item 1.1) report what the rules buy per model, or a session hits the context budget.
- **Created:** 2026-12-07
- **Status 2026-12-08:** trigger met on C2 (Sonnet 5.5) only: across the five suites the rules raise 5 graders and lower none, at about +7,050 context tokens per one-turn run ([skill-evals-2026-12](reference/skill-evals-2026-12.md) §1). Opus 5.5 and Sonnet 5.5 at low effort were not measured without rules.

## TD-005: Eval rules arm delivers the rules as a system prompt
- **Where:** `evals/vibe_evals/suites.py` (`rules_text`, rules variant)
- **Symptom:** in the `rules` and `rules+skill` arms the rule packs reach the model through `execution.append_system_prompt`, not as project instructions as in a real session, so their weight and position differ from what users get; a rules effect measured in the evals may not match a session.
- **Why deferred:** `claude plugin eval` gives no way to plant project instructions: rules written into the sandbox by a scaffold script were verified not to load ([research R3](../specs/003-skill-delta-evals/research.md)).
- **Trigger to fix:** the runner gains a project-instructions or settings input for cases.
- **Created:** 2026-12-08

## TD-006: Eval effort is checked only by its effect
- **Where:** `evals/vibe_evals/selftest.py`, `evals/vibe_evals/runner.py` (`CLAUDE_CODE_EFFORT_LEVEL`)
- **Symptom:** the runner takes effort from the operator's shell environment and records nothing about it; the self-test infers that effort took effect from the thinking it produces, so a silently ignored setting would only show as a self-test failure, not in each record.
- **Why deferred:** the runner has no effort option and its aggregate has no effort field ([research R5](../specs/003-skill-delta-evals/research.md)).
- **Trigger to fix:** `claude plugin eval` accepts or reports effort per run.
- **Created:** 2026-12-08

## TD-007: Load tests list skills as `vibe:<name>`
- **Where:** `evals/vibe_evals/suites.py` (`build_load_plugin`)
- **Symptom:** load tests install the 16 skills as one generated plugin, so the model sees `vibe:<name>`; a real session in this repository lists them unprefixed through `.claude/skills`, and the prefix may change how often a description is picked.
- **Why deferred:** the runner loads skills only through a plugin, which namespaces them ([research R7](../specs/003-skill-delta-evals/research.md)).
- **Trigger to fix:** the runner can load project skills unprefixed, or `vibe sync` distributes the skills as a plugin, which makes the prefixed form the real one.
- **Created:** 2026-12-08

## TD-008: Language rule packs are left out of the eval rules arm
- **Where:** `evals/vibe_evals/suites.py` (`rules_files`)
- **Symptom:** the rules arm carries `rules/README.md` and `rules/common/` only; the TypeScript, Python, and shell packs, which load in a session when matching files are touched, are never measured.
- **Why deferred:** their `paths:` scoping cannot be reproduced through one appended system prompt, and the current cases touch no code where they would load ([research R3](../specs/003-skill-delta-evals/research.md)).
- **Trigger to fix:** a case whose task edits TypeScript, Python, or shell files, or a Phase 2 change to a language pack.
- **Created:** 2026-12-08

## TD-009: Eval cases that grant Bash need `socat`
- **Where:** `skills/tdd/evals/fix-bug-without-commit-permission/` (T049)
- **Symptom:** the runner refuses a Bash-granting case without its sandbox backend, so the tdd case (behavior without commit permission) has never run and its review verdict is still unmeasured.
- **Why deferred:** the development machine has no `socat`; installing it needs the maintainer's `sudo`.
- **Trigger to fix:** `socat` installed, or a Phase 2 change to `tdd` or `git-workflow` commit behavior (review item 2.3), which needs this baseline first.
- **Created:** 2026-12-08

## TD-010: reporting grader 02 reads a named finder as blame
- **Where:** `skills/reporting/evals/after-action-review-upgrade-overrun/graders/02-cause-about-system-not-person.md`
- **Symptom:** on C1 the judge failed two reports that state the cause about the runbook and name Hùng only as the person who found it, and passed one that names him as the source of a hypothesis; the C1 verdict "AAR 02 drops 3/3 -> 1/3" is likely a judge artifact ([skill-evals-2026-12](reference/skill-evals-2026-12.md) §5).
- **Why deferred:** rewording the grader changes the case revision and voids its recorded baselines on C1, C2, and C3.
- **Trigger to fix:** the next re-baseline of reporting, or before a Phase 2 reporting change is judged on AAR 02.
- **Created:** 2026-12-08

## TD-011: prompt-guru has no baseline for its corrected case
- **Where:** `skills/prompt-guru/evals/system-prompt-for-opus-5-5-agent/`; record `skills/prompt-guru/evals/results/20261208T1520Z-C2-rules.json`
- **Symptom:** the record was graded with a regex over the whole reply, which failed two runs whose notes said they had left out "verify your work". The case now writes the prompt to `system-prompt.md` and all three graders read that file, so the record no longer matches the case and `compare` refuses it (exit 5).
- **Why deferred:** no prompt-guru change is proposed on the evidence so far, and a C2 rules batch spends quota.
- **Trigger to fix:** before a prompt-guru change is judged: record a C2 rules baseline of the corrected case from the unchanged skill.
- **Created:** 2026-12-08
