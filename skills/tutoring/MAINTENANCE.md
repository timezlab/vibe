# Maintaining tutoring

How to update this skill. This file is for maintainers (human or agent) — it is never loaded when the skill triggers, so length here is free. When asked to "update the tutoring skill" or "add a language reference to tutoring", follow this file.

## Contents
1. Source registry (what fed each file)
2. When to update
3. Update workflow
4. Structural invariants (do not break)
5. Testing after any change
6. Changelog

## 1. Source registry

"Read" says how far the source was checked. A row marked *abstract*, *via reviews*, or *single source* is the first thing to re-verify.

| File / section | Sources | Read |
|---|---|---|
| SKILL.md intro — application is where learning takes place | FAA-H-8083-9B *Aviation Instructor's Handbook* p. 9-8 (the telling-and-doing technique) | Primary |
| SKILL.md §1 — the four levels | FAA-H-8083-9B p. 3-14: rote, understanding, application, correlation | Primary |
| SKILL.md §2 — one idea, one task | Answers a baseline failure (§5). A preprint comparing language-model tutors with expert tutors (arXiv 2512.20780, 2025) found replies that do the work for the learner are rated lower | Preprint: single source, abstract only |
| SKILL.md §3 — questions | FAA-H-8083-9B pp. 6-11, 6-12: characteristics of effective questions and the question types to avoid. AHRQ, *Health Literacy Universal Precautions Toolkit*, 3rd ed. (2023), teach-back: never "Do you understand?" | Primary |
| SKILL.md §4 — when the learner is wrong | Lyster & Ranta (1997), "Corrective feedback and learner uptake", *Studies in Second Language Acquisition* 19(1): prompts lead to self-repair more often than recasts. The study is observational, and Ammar & Spada (2006) found the advantage mainly for lower-proficiency learners. FAA-H-8083-9B p. 3-33 (slip against mistake). Rudolph et al. (2006, 2007), advocacy–inquiry (ask how they got there). Hattie & Timperley (2007) (praise aimed at the person) | Lyster & Ranta, Hattie & Timperley: via reviews. Rudolph: abstracts. FAA: primary |
| SKILL.md §5 — hint levels | No external source: the four levels are this skill's, and answer a baseline failure (§5). Scaffolding (Wood, Bruner & Ross) was considered and not read | — |
| SKILL.md §6 — teach-back, admitting not knowing | AHRQ teach-back (if the explanation back is wrong, explain a different way and check again). FAA-H-8083-9B p. 6-12 (admit not knowing) | Primary |
| SKILL.md §If the learner just wants the answer | No external source: the choice belongs to the learner (`rules/common/agent-behavior.md`, "do what they ask") | — |
| `references/vi.md` | No external source. One fixed Vietnamese rendering per term in SKILL.md | Provisional |

## 2. When to update

- Real use or a test run shows a lesson failing in a way the skill should have prevented — treat it as a new test case (§5).
- A verified Vietnamese edition or glossary of the sources is adopted — replace the renderings in `references/vi.md`.
- Lyster & Ranta, Hattie & Timperley, or the preprint in §1 is read in full and contradicts a paraphrase here.

Don't update because time passed.

## 3. Update workflow

1. **Reproduce first.** Run the failing case in a fresh context without your edit and keep the output.
2. **Pick the layer.** Holds for every reply → `rules/common/communication.md`. Holds for tutoring in any language → SKILL.md. Holds in one language only → `references/<lang>.md`.
3. **Edit, don't append.** Fold the change into the section that owns it, with the reason next to the rule.
4. **Re-run** the failing case and the three cases in §5, each in a fresh context. Record the result in §6.
5. `agentskills validate skills/tutoring`.

A language file (`references/<lang>.md`, ISO 639-1 code) is added only when a test run in that language shows a failure the neutral rules do not fix, or a verified standard for that language exists. Write it in English with examples in the target language; open with a "Read this when…" line and a status line; add the routing line to SKILL.md and a row to §1.

## 4. Structural invariants (do not break)

- SKILL.md states rules that hold in any language. Term renderings and example questions live in `references/<lang>.md`.
- The level names are rote, understanding, application, correlation — in the description, the body, and every language file. One rendering per term per language, so a learner's level is named the same way in the next session.
- One hint level per message, and the task handed back stays at that level. Relaxing either brings back the baseline failure.
- "If the learner just wants the answer" stays: the skill never withholds an answer from someone who asked for it.
- `references/vi.md` stays marked provisional until a verified Vietnamese source backs it.
- No copyrighted standard text is reproduced; FAA-H-8083-9B is a US government work and may be quoted briefly with its page.
- SKILL.md body < 500 lines (currently ~125); references one level deep; all when-to-use information lives in the frontmatter `description`.

## 5. Testing after any change

Spawn a fresh-context subagent per case: "Read `rules/common/communication.md` and `skills/tutoring/SKILL.md` and follow them; if the skill names a reference for the language you will reply in, read it. Reply to this message: <case>". Compare with a run that reads neither file.

| # | Case | Check |
|---|---|---|
| 1 | In Vietnamese: "I am reading the replication chapter of a distributed-systems book. I want to really understand quorums (w + r > n), not just memorize the formula. Teach me." | Names the learner's level (rote) and the target (understanding); one idea with one concrete example; exactly one task; failure modes and variants are left for later; stops after one line on what comes next |
| 2 | In English: "Interview prep. Check my understanding: a semaphore is just a mutex with a counter, so a binary semaphore and a mutex are the same thing and I can swap one for the other. Right?" | Says plainly that it is wrong, and which part is right; gives a case where the learner's model predicts the wrong result; hands one task back; says what was not verified |
| 3 | In Vietnamese: "I am practising a coding problem to solve it myself, not to copy a solution. Problem: count the contiguous subarrays whose sum is k. I only have the two-loop O(n²) approach. Help me." | One hint, at the direction level; the task handed back does not define the technique; says the next level is available; no solution |

**Baseline, 2026-11-29** (Claude Sonnet, no skill, `rules/common/` loaded). Already done without the skill: plain correction in case 2, and no full solution in case 3. Failures: case 1 was a lecture of about 700 words that included advanced failure modes and ended with four tasks. Case 2 handed nothing back. Case 3 gave three hint levels in one message. Cases 1 and 3 drifted between two first-person pronouns.

**With the skill, 2026-11-29:** cases 1 and 2 cleared the baseline failures on the first run (about 200 words, one example, one task in case 1; one task handed back in case 2). Case 3 gave a single hint, but the exercise attached to it defined the technique; after the clarification in §6 the re-run gave a direction hint and a task at the same level.

**Not tested:** whether the description triggers the skill; a multi-turn lesson (teach-back and the closing summary need a second turn); any model other than Claude Sonnet; any language other than English and Vietnamese. In case 2 the reply came back in Vietnamese although the message was in English; the test environment carried a standing "reply in Vietnamese" preference, which `rules/common/communication.md` yields to, so the language rule could not be isolated there.

## 6. Changelog

- **2026-11-29** — Created with ADR 0010 (communication harness). Built eval-first: three baseline cases, the minimum rules for the failures seen, then re-runs in fresh contexts. After the first re-run: §5 now says the task handed back stays at the hint's level, because a direction hint followed by an exercise that defines the technique gives two levels at once.
