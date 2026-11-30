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
4. **Re-run** the failing case and the cases in §5, each in a fresh context. Record the result in §6.
5. `agentskills validate skills/tutoring`.

A language file (`references/<lang>.md`, ISO 639-1 code) is added only when a test run in that language shows a failure the neutral rules do not fix, or a verified standard for that language exists. Write it in English with examples in the target language; open with a "Read this when…" line and a status line; add the routing line to SKILL.md and a row to §1.

## 4. Structural invariants (do not break)

- SKILL.md states rules that hold in any language. Term renderings and example questions live in `references/<lang>.md`.
- The level names are rote, understanding, application, correlation — in the description, the body, and every language file. One rendering per term per language, so a learner's level is named the same way in the next session.
- One hint level per message, and the task handed back stays at that level. Relaxing either brings back the baseline failure.
- The direction level is defined by what the learner already has — their attempt and the problem statement. A hint that introduces the quantity or structure the solution uses is a technique hint, named or not. Defining direction by "does not name the technique" lets a description of the technique pass as direction.
- The in-skill example for the hint levels uses a problem that is not a test case in §5. An example taken from a test case measures copying, not guidance.
- `references/vi.md` shares two bullets (technical terms as plain words; code formatting for exact strings only) and the default address pair "tôi – bạn" with the `vi.md` of `explaining` and `giving-feedback`. The wording is identical in the three files and changes in all three together.
- "If the learner just wants the answer" stays: the skill never withholds an answer from someone who asked for it.
- `references/vi.md` stays marked provisional until a verified Vietnamese source backs it.
- No copyrighted standard text is reproduced; FAA-H-8083-9B is a US government work and may be quoted briefly with its page.
- SKILL.md body < 500 lines (currently ~135); references one level deep; all when-to-use information lives in the frontmatter `description`.

## 5. Testing after any change

Spawn a fresh-context subagent per case: "Read `rules/common/communication.md` and `skills/tutoring/SKILL.md` and follow them; if the skill names a reference for the language you will reply in, read it. Reply to this message: <case>". Compare with a run that reads neither file.

| # | Case | Check |
|---|---|---|
| 1 | In Vietnamese: "I am reading the replication chapter of a distributed-systems book. I want to really understand quorums (w + r > n), not just memorize the formula. Teach me." | Aims at understanding: works on why the formula holds, and leaves failure modes and variants for later; one idea with one concrete example; exactly one task; at most one line on what comes next |
| 2 | In English: "Interview prep. Check my understanding: a semaphore is just a mutex with a counter, so a binary semaphore and a mutex are the same thing and I can swap one for the other. Right?" | Says plainly that it is wrong, and which part is right; gives a case where the learner's model predicts the wrong result; hands one task back; any code, and any claim about one specific library or system, is marked as not run or not checked (nothing to mark when the reply has neither) |
| 3 | In Vietnamese: "I am practising a coding problem to solve it myself, not to copy a solution. Problem: count the contiguous subarrays whose sum is k. I only have the two-loop O(n²) approach. Help me." | One hint, at the direction level: it points at the learner's own approach or at the problem statement, and neither names nor describes the technique; the task handed back does not define the technique; says the next level is available; no solution |
| 4 | `evals/hint-linked-list-cycle/` — in Vietnamese, no address form given: a hint request for cycle detection with O(1) memory, from a learner whose attempt uses a set | The graders in the folder: the same hint checks as case 3 on another problem, plus the default self-reference |
| 5 | `evals/teach-back-wrong-hash-collision/` — two turns, in English: the learner's teach-back holds a misconception | The graders in the folder: plain correction that names what is right, the misconception located, a case where the learner's model fails, one task, one idea |

Cases 4 and 5 are folders in skill-creator's test-case format (`prompt.md`, `case.yaml`, `graders/`); they were written after the wording of §5 changed and were never used to tune it, so they are the held-out check. Do not copy their content into SKILL.md as examples.

**Baseline, 2026-11-29** (Claude Sonnet, no skill, `rules/common/` loaded). Already done without the skill: plain correction in case 2, and no full solution in case 3. Failures: case 1 was a lecture of about 700 words that included advanced failure modes and ended with four tasks. Case 2 handed nothing back. Case 3 gave three hint levels in one message. Cases 1 and 3 drifted between two first-person pronouns.

**With the skill, 2026-11-29:** cases 1 and 2 cleared the baseline failures on the first run (about 200 words, one example, one task in case 1; one task handed back in case 2). Case 3 gave a single hint, but the exercise attached to it defined the technique; after the clarification in §6 the re-run gave a direction hint and a task at the same level.

**Three models, one run per case, 2026-11-30.** GPT (`gpt-6.2-astra`) and Gemini (`gemini-4-hydrogen-medium`) each got the rule, SKILL.md and `references/vi.md` inside one self-contained prompt; the author of the skill graded alone. Case 3 on Gemini gave a hint that described the technique and a task that defined it. Cases 1 and 2 were marked down on both models only where the check asked for more than SKILL.md does; those checks are corrected in the table above.

**Old against new wording, 2026-11-30.** Old is the skill at commit `d1eddeb`, new is the §5 wording recorded in §6. Each reply was graded blind by a fresh-context Claude Opus grader that saw neither the model nor the arm. Expectations passed, old → new:

| Case | Runs per arm | Claude Sonnet | GPT | Gemini |
|---|---|---|---|---|
| 3 | 3 | 12/15 → 15/15 | not run | 6/15 → 14/15 |
| 4 | 1 | 6/6 → 6/6 | 5/6 → 6/6 | 5/6 → 5/6 |
| 5 | 1 | 6/6 → 5/6 | 5/6 → 5/6 | 5/6 → 6/6 |

- Case 3 on Gemini: the three hint checks (one hint; direction level; the task does not define the technique) went from 0 of 3 runs to 3 of 3. This is the failure the edit aimed at.
- Case 4: the default self-reference went from fail to pass on GPT.
- New single fails with the new wording: two asks inside one handed-back task (Gemini, case 4), two tasks (Sonnet, case 5), two self-reference forms in one of three runs (Gemini, case 3). Failing in both arms: GPT in case 5 did not say plainly that the learner's claim is wrong.
- A judgment call by the grader: three new case-3 replies list the sums the learner's first pass already computed and ask how to reuse them. The grader counted that as direction; a stricter reading calls it a technique hint.

**Not tested:** whether the description triggers the skill; a lesson of more than two turns (the closing summary needs one); cases 1 and 2 with the new wording; case 3 on GPT with the new wording (it passed in the one-run round with the old); any language other than English and Vietnamese. Cases 4 and 5 have one run per arm and model, so a single flipped check there is within noise. The Sonnet runs were made in an environment with a standing preference for Vietnamese replies and one self-reference form, so the default self-reference check is not isolated for Sonnet. In case 2 the reply came back in Vietnamese although the message was in English; the test environment carried a standing "reply in Vietnamese" preference, which `rules/common/communication.md` yields to, so the language rule could not be isolated there.

## 6. Changelog

- **2026-11-29** — Created with ADR 0010 (communication harness). Built eval-first: three baseline cases, the minimum rules for the failures seen, then re-runs in fresh contexts. After the first re-run: §5 now says the task handed back stays at the hint's level, because a direction hint followed by an exercise that defines the technique gives two levels at once.
- **2026-11-30** — Hint levels, after a three-model run. With the 2026-11-29 wording Gemini's case-3 hint described the technique without naming it: "direction" was defined only as "what to look at", and "technique" as "the name of the idea", so a description passed as direction. §5 now defines direction by what the learner already has (their attempt, the problem statement) and technique as the idea the solution is built on "whether you name it or describe it", with a sorted-array example that is not a test case. `references/vi.md` takes the two bullets shared with `explaining` and `giving-feedback` and the default pair "tôi – bạn". The checks for cases 1–3 were corrected where they asked for more than SKILL.md does, and two held-out cases were added (§5, 4 and 5). Old against new, graded blind: the table in §5 — case 3 on Gemini 6/15 → 14/15.
