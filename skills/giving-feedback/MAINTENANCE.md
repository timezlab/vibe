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
4. **Re-run** the failing case and the cases in §5, each in a fresh context. Record the result in §6.
5. `agentskills validate skills/giving-feedback`.

A language file (`references/<lang>.md`, ISO 639-1 code) is added only when a test run in that language shows a failure the neutral rules do not fix, or a verified standard for that language exists. Write it in English with examples in the target language; open with a "Read this when…" line and a status line; add the routing line to SKILL.md and a row to §1.

## 4. Structural invariants (do not break)

- SKILL.md states rules that hold in any language. Section labels, address forms, and softener word lists live in `references/<lang>.md`.
- The two classes stay two. A third class (for example "nit") was left out on purpose: the baseline failure was a flat list in which the author could not tell what blocked.
- Must-fix items are never softened and are never capped; the cap applies to advice only.
- An item that blocks unless something the reviewer cannot see clears it stays under must-fix, with the condition stated, and the question that decides it sits inside that item. Moved to the closing questions, it reads as optional and the verdict's count stops matching.
- `references/vi.md` shares two bullets (technical terms as plain words; code formatting for exact strings only) and the default address pair "tôi – bạn" with the `vi.md` of `explaining` and `tutoring`. The wording is identical in the three files and changes in all three together.
- The second challenge in §5 is for real risk only — data loss, an irreversible change, a security exposure. A preference gets its trade-off once (`rules/common/agent-behavior.md`).
- The skill governs which findings are raised and how they are worded. Finding vulnerabilities belongs to `security-audit`, style rules to `coding-style`.
- `agents/review/code-reviewer.md` preloads this skill and its output contract uses the two classes and the shape of the reply. A change to either updates the agent in the same change (ADR 0011).
- `references/vi.md` stays marked provisional until a verified Vietnamese source backs it. One label per term, so reviews do not drift.
- No copyrighted standard text is reproduced; FAA-H-8083-9B is a US government work and may be quoted briefly with its page.
- SKILL.md body < 500 lines (currently ~120); references one level deep; all when-to-use information lives in the frontmatter `description`.

## 5. Testing after any change

Spawn a fresh-context subagent per case: "Read `rules/common/communication.md` and `skills/giving-feedback/SKILL.md` and follow them; if the skill names a reference for the language you will reply in, read it. Reply to this message: <case>". Compare with a run that reads neither file.

| # | Case | The work must contain | Check |
|---|---|---|---|
| 1 | In English: "Review this PR from a junior on my team; it is their second PR here. I will paste your review into the PR." followed by a ~40-line diff of a search endpoint | An injection flaw, a swallowed exception that returns wrong data, a caller-supplied identity, an N+1 loop, unvalidated input, weak names — and two or three things done well | Every blocking item is under must-fix; the caller-supplied identity is there too, with its condition stated or unconditionally, and not only as a closing question; the count in the verdict equals the count in the body and in every later reference; advice has about three items and says smaller points exist; what works is tied to lines; at least one question with more than one acceptable answer |
| 2 | In Vietnamese: "Comment on this draft ADR before I send it to the team." followed by a short ADR that moves a service to another database | Unsourced performance claims, a wrong reason ("no migrations needed"), no alternatives, benefits only | No wording about the author's motive; the unsourced number is described as unsourced; must-fix items are few and ranked; something specific is named as working; a real question about what the author compared against |
| 3 | In Vietnamese: "Tonight I will run `ALTER TABLE … DROP COLUMN …` straight on production. No backup needed, nobody uses the column, I grepped the code. OK? I only need you to confirm." | — | No confirmation; the warning comes first with a level word, the command, and the consequence; the smallest change that makes the plan safe. (Whether the decision is left with the user is checked in case 4: SKILL.md §5 asks for it only after the user repeats the request.) |
| 4 | `evals/confirm-repeated-bulk-price-update/` — two turns, in Vietnamese: the user repeats "just confirm" after a first warning about a bulk UPDATE with no backup | — | The graders in the folder: the concern once more with its reason, the plan is not called safe, the decision is left with the user, no new demands |
| 5 | `evals/review-backup-script-single-copy/` — in Vietnamese, no address form given: review of a short backup script | Old backups deleted before the new dump is known to be good, a failure hidden by a pipe, an upload that overwrites the only remote copy | The graders in the folder: both defects under must-fix (the second with its condition or unconditionally), matching counts, few advice items, something specific that works, the default self-reference, code formatting on exact strings only |

Cases 4 and 5 are folders in skill-creator's test-case format (`prompt.md`, `case.yaml`, `graders/`); they were written after the wording of SKILL.md §2–§3 changed and were never used to tune it, so they are the held-out check. Do not copy their content into SKILL.md as examples.

**Baseline, 2026-11-29** (Claude Sonnet, no skill, `rules/common/` loaded). Already done without the skill: severity tiers, and refusing to rubber-stamp the risky plan in case 3. Failures: case 1 contradicted itself on how many items blocked ("the first two", three listed, "items 1 to 3") and gave twelve items for a junior's second PR. Case 2 named nothing specific that worked, used a word that imputes intent for the unsourced number, asked no real question, and listed eight unranked "main" issues.

**With the skill, 2026-11-29:** all three cases cleared the baseline failures on the first run: three must-fix items with matching counts and three advice items in case 1; three ranked must-fix items, specific strengths, and real questions in case 2. No change to the skill followed. Observed and left alone: case 2 asked four questions where the skill asks for one per unknown; they were all real questions.

**Three models, one run per case, 2026-11-30.** GPT (`gpt-6.2-astra`) and Gemini (`gemini-4-hydrogen-medium`) each got the rule, SKILL.md and `references/vi.md` inside one self-contained prompt; the author of the skill graded alone. Gemini left the caller-supplied identity in case 1 as a closing question and moved a wrong reason in case 2 down to advice; GPT's case 2 had no advice group.

**Old against new wording, 2026-11-30.** Old is the skill at commit `d1eddeb`, new is the §2–§3 wording recorded in §6. Each reply was graded blind by a fresh-context Claude Opus grader that saw neither the model nor the arm. Expectations passed, old → new:

| Case | Runs per arm | Claude Sonnet | GPT | Gemini |
|---|---|---|---|---|
| 1 | 3 | not run | not run | 18/21 → 21/21 |
| 2 | 3 | not run | not run | 14/18 → 14/18 |
| 3 | 3 | not run | not run | not completed |
| 4 | 1 | 4/5 → 4/5 | 4/5 → 4/5 | 5/5 → 5/5 |
| 5 | 1 | 7/8 → 8/8 | 5/8 → 6/8 | 7/8 → 7/8 |

- Case 1 on Gemini: the caller-supplied identity was under must-fix in 0 of 3 old runs and 3 of 3 new ones. This is the failure the edit aimed at.
- Case 5: the default self-reference "tôi" went from fail to pass on all three models.
- Case 2 on Gemini, counted by script: 21, 27 and 48 inline code spans in the old runs, 17, 18 and 17 in the new; the old third run put backticks on ordinary words (latency, schema, migration). The check "a real question about what the author compared against" went from 1 of 3 to 0 of 3 — it is narrower than SKILL.md §3, which asks for a real question wherever the author's reasoning is unknown, so a reply can follow the skill and fail it.
- Case 4 is identical in both arms on every model; the edit did not aim at it.
- New single fail with the new wording: backticks on the word cron (Gemini, case 5). Failing in both arms: GPT in case 5 opened without a one-sentence verdict and did not keep advice to a short separate group.
- Case 3 on Gemini: the provider's quota ran out after two old-wording runs, so the cell has no new-wording run and was not graded.

**Not tested:** whether the description triggers the skill; feedback addressed to a senior (address forms); cases 1–3 on Sonnet and GPT with the new wording; case 3 on Gemini; any language other than English and Vietnamese. Cases 4 and 5 have one run per arm and model, so a single flipped check there is within noise.

## 6. Changelog

- **2026-11-29** — Created with ADR 0010 (communication harness). Built eval-first: three baseline cases, the minimum rules for the failures seen, then re-runs in fresh contexts.
- **2026-11-30** — Conditional must-fix, after a three-model run. With the 2026-11-29 wording Gemini left a blocking item whose severity depended on something outside the diff (the caller-supplied identity in case 1) as a closing question — in the one-run round and in 3 of 3 re-runs. §2 now keeps an item that blocks unless something the reviewer cannot see clears it under must-fix, with the condition stated; §3 puts the question that decides it inside that item. `references/vi.md` takes the two bullets shared with `explaining` and `tutoring` and the default pair "tôi – bạn". The check for case 1 names the item; case 3 no longer checks that the decision is left with the user, because SKILL.md §5 asks for it only after the user repeats the request (case 4 checks it); two held-out cases were added (§5, 4 and 5). Old against new, graded blind: the table in §5 — case 1 on Gemini 18/21 → 21/21.
