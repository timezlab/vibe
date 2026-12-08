# vibe

VIBE (Vibe Integrated Build Environment): canonical agent-harness content +
(planned) local multi-agent workspace app. Pre-alpha — no `vibe` CLI or web
app exists yet; this repo is skills + docs foundation today.

## Stack

Markdown skills/docs · GitHub Spec Kit (`specify` CLI) · planned app:
Node/TypeScript, node-pty, xterm.js, Dockview.

## Key rules

- Canonical sources only: `skills/`, `agents/`, `rules/`, and `hooks/` are
  the source of truth; `.agents/skills/`, `.claude/skills/`,
  `.claude/agents/`, and `.claude/rules/` are symlinks into them — never
  edit or copy content there (the real directories in `.agents/skills/`
  are third-party installs: `speckit-*`, `skill-creator`).
  `tests/test_skill_links.py` fails when a canonical skill is not linked. Hooks wire via `settings.json`, not
  symlinks (per-project opt-in).
- Generated platform outputs are build artifacts — regenerate, never
  hand-patch (constitution principle I).
- ADRs in `docs/decisions/` are append-only; reversing a decision = new ADR
  with supersession links.
- Docs update in the same change as the code that invalidates them.
- Don't present planned commands (`vibe`, `vibe ui`, `vibe sync`) as
  implemented.

## Commands

- Validate a skill: `uvx --from 'skills-ref==0.1.1' agentskills validate skills/<name>`
- Run tests: `pytest tests/` (hook packs and the eval wrapper; hermetic — no credentials needed); eval wrapper only: `pytest tests/evals`
- Read a skill's eval results: `python3 evals/cli.py report <skill>` (paid runs and `compare`: [evals/README.md](evals/README.md))
- Spec Kit: `specify check` · feature flow via `/speckit-specify` →
  `/speckit-plan` → `/speckit-tasks` → `/speckit-implement`
- Commits: `skill: <name> (<desc>)` for new skills, `fix(<name>): …` /
  `docs: …` / `chore: …` otherwise. No Co-Authored-By lines.

## Spec gate

Use Spec Kit only for work with ≥3 tasks / >2 days / changed contracts or a
debatable done condition — otherwise just make the change.
`specs/001-learned-context/` is complete; harness-adapters work in progress
claims `002` and skill-delta evals claim `003`, so the next qualifying
feature takes `specs/004-*`.

## Docs map

| When you need to… | Read |
|---|---|
| Understand the repo structure | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Find feature specs | [specs/](specs/) — `001-learned-context` (done: learned-context memory loop), `003-skill-delta-evals` (done except the tdd case, which waits for `socat`: measure what each skill adds; results in [skill-evals-2026-12](docs/reference/skill-evals-2026-12.md)) |
| Understand the learned-context hooks | [hooks/learned/README.md](hooks/learned/README.md) (review via `/instinct-review`, graduation via `/evolve`) |
| Understand product intent / scope | [docs/product/DESIGN.md](docs/product/DESIGN.md) |
| Check the roadmap or open decision gates | [docs/product/roadmap.md](docs/product/roadmap.md) |
| Understand why a technical choice was made | [docs/index.md](docs/index.md#decisions-adrs--append-only) |
| Check known debt/quirks | [docs/tech-debt.md](docs/tech-debt.md) |
| Measure what a skill changes, or compare a skill change | [evals/README.md](evals/README.md) — results in [docs/reference/skill-evals-2026-12.md](docs/reference/skill-evals-2026-12.md) |
| Contribute a skill | [CONTRIBUTING.md](CONTRIBUTING.md) |
| Standing principles for features | [.specify/memory/constitution.md](.specify/memory/constitution.md) |
