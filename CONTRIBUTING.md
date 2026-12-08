# Contributing

Thanks for helping build VIBE. The project is **pre-alpha**: today you can
contribute skills, rule packs, and documentation. CLI/app contributions open once those
packages exist (Phases 1–2 of the [roadmap](docs/product/roadmap.md)).

## Setup assumptions

- Git, and [uv](https://docs.astral.sh/uv/) for `uvx` (skill validation,
  Spec Kit CLI).
- Skills are edited at their canonical source under `skills/` —
  `.agents/skills/` and `.claude/skills/` are symlinks; never edit or copy
  content there.

## Add or update a skill

Place each skill in `skills/<skill-name>/` with at least a `SKILL.md`; add
`references/`, `scripts/`, or `assets/` only when the skill needs them at
runtime.

Minimum frontmatter:

```yaml
---
name: skill-name
description: Describe what the skill does and when an agent should use it.
---
```

Rules:

- Lowercase letters, numbers, hyphens for the name; ≤64 chars; matches the
  directory name.
- Description ≤1,024 chars and covers both capability and activation context.
  Lead with the situations that need the skill and why a model that knows the
  topic should still load it; leave the method to the body. Every description
  is in every session's skill listing, so CI caps their total (9,500 chars, in
  `.github/workflows/validate-skills.yml`).
- `SKILL.md` focused and under 500 lines; move detail into `references/`
  (one level deep) and link from `SKILL.md`.
- Runtime scripts self-contained, deterministic, explicit about dependencies;
  test every script that changes.
- No secrets, credentials, private URLs, or generated artifacts.
- New skill → add it to the skills list in [README.md](README.md).

Validate before opening a PR:

```bash
uvx --from 'skills-ref==0.1.1' agentskills validate skills/<skill-name>
```

## Change a skill's behavior

An edit that can change what an agent does with a skill — its `SKILL.md`,
`references/`, or `description` — needs eval evidence in the pull request.
A typo fix does not. The full procedure, including the paid steps and their
budget, is in [evals/README.md](evals/README.md); command details are in the
[CLI contract](specs/003-skill-delta-evals/contracts/cli.md). The decision
behind this section is [ADR 0012](docs/decisions/0012-gate-skill-behavior-changes-on-eval-comparisons.md).

1. **A baseline on main, from the unchanged skill.** Use the skill's latest
   batch under `skills/<skill>/evals/results/` when one exists.
2. **No behavior case yet? Add one first.** In the same pull request, add
   the case and record its before batch on the unchanged skill, then make
   the edit. Today this applies to `git-workflow`, `debugging`, and
   `research`.
3. **Attach a comparison.** Run the same suite on your branch with the same
   configuration, then compare the two batches:

   ```bash
   python3 evals/cli.py --campaign <id> --config C2 pilot <skill> --variant rules
   python3 evals/cli.py --campaign <id> --config C2 run <skill> --variant rules
   python3 evals/cli.py compare <skill>/<main-batch-id> <skill>/<branch-batch-id>
   ```

   The edited skill starts a new batch, so `run` needs the `pilot` first.
   Paste the verdicts into the pull request, or attach the file that
   `--json <path>` writes. Read a verdict in the `rules+skill` arm next to
   the `rules` arm, which never sees the skill: a change both arms show is
   noise, not your edit. Exit 5 means the two batches differ in more than
   the skill (judge, CLI version, configuration, or rules), so the verdicts
   would not be about your edit: record the baseline on main again with
   the current setup, then compare.
4. **Leave `held_out` requests alone.** Never edit a request marked
   `held_out` in `skills/<skill>/evals/load/requests.json` to raise a load
   rate. Description edits are judged on those requests only, so editing
   one turns the test set into training data.

## Add or update a rule pack

Rules are the thin, always-on layer (format:
[ADR 0007](docs/decisions/0007-adopt-claude-native-rule-packs.md); intro:
[rules/README.md](rules/README.md)):

- `rules/common/` loads unconditionally — every line costs every session,
  so keep files under ~100 lines and give each rule its why.
- Language packs (`rules/<language>/`) mirror `common/`'s filenames, open
  with an "extends" line, scope via `paths:` frontmatter, and override
  common on conflict.
- Deep guidance (patterns, setups, checklists) belongs in the companion
  skill, not the rules — rules say *what*, skills say *how*.

## Documentation rules

- **Docs ship in the same PR as the change that invalidates them.** A PR that
  changes behavior without updating the affected docs is incomplete.
- Where things go: product intent → `docs/product/` · technical decisions →
  a new ADR in `docs/decisions/` (append-only; supersede, don't edit) ·
  debt → `docs/tech-debt.md` · agent routing → `AGENTS.md` (≤150 lines).
- Every new doc under `docs/` gets a one-line entry in
  [docs/index.md](docs/index.md).
- Link to facts, don't duplicate them.

## Spec Kit gate

Use Spec Kit (`/speckit-specify` → `/speckit-plan` → `/speckit-tasks` →
`/speckit-implement`) only for work with **≥3 tasks, >2 days, changed
user-visible behavior/contracts, or a debatable done condition**. Below the
gate, just make the change. Standing principles:
[.specify/memory/constitution.md](.specify/memory/constitution.md).

## Commits and PRs

- `skill: <name> (<short description>)` for new skills;
  `fix(<name>): …`, `docs: …`, `chore: …` otherwise.
- Keep a PR to one skill or one repository concern.

Pre-PR checklist:

- [ ] Changed skills pass `agentskills validate`.
- [ ] Referenced files and commands exist (no planned command presented as
      implemented).
- [ ] Affected docs updated in this PR; new docs indexed in `docs/index.md`.
- [ ] Behavior changes explained, with representative test prompts when skill
      triggering changed.

By contributing, you agree your contribution is licensed under the
[MIT License](LICENSE).
