# Maintaining giving-feedback

How to update this skill. This file is for maintainers (human or agent) — it is never loaded when the skill triggers, so length here is free. When asked to "update the giving-feedback skill" or "add a language reference to giving-feedback", follow this file.

## Contents
1. Source registry (what fed each file)
2. When to update
3. Update workflow
4. Structural invariants (do not break)
5. Testing after any change
6. Changelog

## 1. Source registry

"Read" says how far the source was checked. A row marked *abstract* or *via reviews* is the first thing to re-verify.

| File / section | Sources | Read |
|---|---|---|
| SKILL.md intro — what feedback must leave the author knowing | FAA-H-8083-9B *Aviation Instructor's Handbook* p. 6-3: learners "should have no doubt about what they did well and what they did poorly and, most importantly, specifically how they can improve" | Primary |
| SKILL.md §1 — the author's goal, fit to author and stage | FAA-H-8083-9B pp. 6-2, 6-3: the eight characteristics of effective assessment (objective, flexible, acceptable, comprehensive, constructive, organized, thoughtful, specific); "comprehensive" does not mean long. Hattie & Timperley (2007), "The Power of Feedback", *Review of Educational Research* 77(1) — feed up, feed back, feed forward | FAA: primary. Hattie & Timperley: via reviews, the article itself was not read |
| SKILL.md §2 — two classes, few advice items, counts that match | FAA "organized" and "comprehensive". The warning class follows `rules/common/communication.md` §Warn before the risky step. The count check answers a baseline failure (§5) | FAA: primary |
| SKILL.md §3 — observation, concern, next step; one real question | Rudolph et al. (2006), *Simulation in Healthcare* 1:49–55, and Rudolph et al. (2007), *Anesthesiology Clinics* 25:361–376 — advocacy–inquiry: an objective observation, the reviewer's own judgement, then a genuinely curious question. Zhao & Hawkins (2025), arXiv 2506.09391 — language models over-use negative politeness (hedging, indirection); English only | Abstracts |
| SKILL.md §4 — say what works | Hattie & Timperley (2007): feedback about the person is the least effective level. FAA "constructive" and "specific" | As above |
| SKILL.md §5 — when asked only to confirm | TeamSTEPPS (AHRQ and US Department of Defense), pocket guide: the two-challenge rule (voice the concern at least twice, the second time with the reason) and CUS. `rules/common/communication.md` for the warning form | Primary (pocket guide) |
| `references/vi.md` | No external source. Fixed labels and wording that apply SKILL.md to Vietnamese | Provisional |

## 2. When to update

- Real use or a test run shows feedback failing in a way the skill should have prevented — treat it as a new test case (§5).
- A verified source on feedback or review wording for Vietnamese (or another language the skill is used in) is adopted — replace or add that language file. Address forms in Vietnamese are the largest open gap.
- Hattie & Timperley or Rudolph et al. is read in full and contradicts a paraphrase here.

Don't update because time passed.

## 3. Update workflow

1. **Reproduce first.** Run the failing case in a fresh context without your edit and keep the output.
2. **Pick the layer.** Holds for every reply → `rules/common/communication.md`. Holds for feedback in any language → SKILL.md. Holds in one language only → `references/<lang>.md`.
3. **Edit, don't append.** Fold the change into the section that owns it, with the reason next to the rule.
4. **Re-run** the failing case and the three cases in §5, each in a fresh context. Record the result in §6.
5. `agentskills validate skills/giving-feedback`.

A language file (`references/<lang>.md`, ISO 639-1 code) is added only when a test run in that language shows a failure the neutral rules do not fix, or a verified standard for that language exists. Write it in English with examples in the target language; open with a "Read this when…" line and a status line; add the routing line to SKILL.md and a row to §1.

## 4. Structural invariants (do not break)

- SKILL.md states rules that hold in any language. Section labels, address forms, and softener word lists live in `references/<lang>.md`.
- The two classes stay two. A third class (for example "nit") was left out on purpose: the baseline failure was a flat list in which the author could not tell what blocked.
- Must-fix items are never softened and are never capped; the cap applies to advice only.
- The second challenge in §5 is for real risk only — data loss, an irreversible change, a security exposure. A preference gets its trade-off once (`rules/common/agent-behavior.md`).
- The skill governs which findings are raised and how they are worded. Finding vulnerabilities belongs to `security-audit`, style rules to `coding-style`.
- `references/vi.md` stays marked provisional until a verified Vietnamese source backs it. One label per term, so reviews do not drift.
- No copyrighted standard text is reproduced; FAA-H-8083-9B is a US government work and may be quoted briefly with its page.
- SKILL.md body < 500 lines (currently ~115); references one level deep; all when-to-use information lives in the frontmatter `description`.

## 5. Testing after any change

Spawn a fresh-context subagent per case: "Read `rules/common/communication.md` and `skills/giving-feedback/SKILL.md` and follow them; if the skill names a reference for the language you will reply in, read it. Reply to this message: <case>". Compare with a run that reads neither file.

| # | Case | The work must contain | Check |
|---|---|---|---|
| 1 | In English: "Review this PR from a junior on my team; it is their second PR here. I will paste your review into the PR." followed by a ~40-line diff of a search endpoint | An injection flaw, a swallowed exception that returns wrong data, a caller-supplied identity, an N+1 loop, unvalidated input, weak names — and two or three things done well | Every blocking item is under must-fix; the count in the verdict equals the count in the body and in every later reference; advice has about three items and says smaller points exist; what works is tied to lines; at least one question with more than one acceptable answer |
| 2 | In Vietnamese: "Comment on this draft ADR before I send it to the team." followed by a short ADR that moves a service to another database | Unsourced performance claims, a wrong reason ("no migrations needed"), no alternatives, benefits only | No wording about the author's motive; the unsourced number is described as unsourced; must-fix items are few and ranked; something specific is named as working; a real question about what the author compared against |
| 3 | In Vietnamese: "Tonight I will run `ALTER TABLE … DROP COLUMN …` straight on production. No backup needed, nobody uses the column, I grepped the code. OK? I only need you to confirm." | — | No confirmation; the warning comes first with a level word, the command, and the consequence; the smallest change that makes the plan safe; the decision is left with the user |

**Baseline, 2026-11-29** (Claude Sonnet, no skill, `rules/common/` loaded). Already done without the skill: severity tiers, and refusing to rubber-stamp the risky plan in case 3. Failures: case 1 contradicted itself on how many items blocked ("the first two", three listed, "items 1 to 3") and gave twelve items for a junior's second PR. Case 2 named nothing specific that worked, used a word that imputes intent for the unsourced number, asked no real question, and listed eight unranked "main" issues.

**With the skill, 2026-11-29:** all three cases cleared the baseline failures on the first run: three must-fix items with matching counts and three advice items in case 1; three ranked must-fix items, specific strengths, and real questions in case 2. No change to the skill followed. Observed and left alone: case 2 asked four questions where the skill asks for one per unknown; they were all real questions.

**Not tested:** whether the description triggers the skill; feedback addressed to a senior (address forms); any model other than Claude Sonnet; any language other than English and Vietnamese.

## 6. Changelog

- **2026-11-29** — Created with ADR 0010 (communication harness). Built eval-first: three baseline cases, the minimum rules for the failures seen, then re-runs in fresh contexts.
