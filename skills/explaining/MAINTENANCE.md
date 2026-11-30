# Maintaining explaining

How to update this skill. This file is for maintainers (human or agent) — it is never loaded when the skill triggers, so length here is free. When asked to "update the explaining skill" or "add a language reference to explaining", follow this file.

## Contents
1. Source registry (what fed each file)
2. When to update
3. Update workflow
4. Structural invariants (do not break)
5. Testing after any change
6. Changelog

## 1. Source registry

"Read" says how far the source was checked. A row marked *secondary* or *single source* is the first thing to re-verify.

| File / section | Sources | Read |
|---|---|---|
| SKILL.md intro — the four tests | ISO 24495-1:2023 *Plain language — Part 1: Governing principles and guidelines* (relevant, findable, understandable, usable) | Scope and contents only; the standard is sold, the full text was not read |
| SKILL.md §1 — the question behind the question | Miller (2019), "Explanation in artificial intelligence: Insights from the social sciences", *Artificial Intelligence* 267 (explanations are contrastive, selected, social). FAA-H-8083-9B *Aviation Instructor's Handbook* p. 6-12 (do not make the answer more complicated than the question) | Miller: abstract and summaries. FAA: primary |
| SKILL.md §2 — order | FAA-H-8083-9B pp. 5-10, 9-7 (known to unknown, simple to complex); pp. 4-5, 4-6 (abstractions call up different pictures) | Primary |
| SKILL.md §3 — describing | ASD-STE100 Issue 9, rules 1.11, 6.1–6.6 (paraphrased) | Primary |
| SKILL.md §4 — procedure | ASD-STE100 Issue 9, rules 5.1–5.5 and 7.1–7.3 (paraphrased) | Primary |
| SKILL.md §5 — stop | No external source: the baseline run closed a procedure with a recap of its steps (§5 below) | — |
| `references/en.md` | ASD-STE100 Issue 9; each rule cites its number. The "can, not may or could" rule is from the IMO *Standard Marine Communication Phrases* (Resolution A.918(22)) | STE: primary. SMCP: single secondary copy, the IMO text was not read |
| `references/vi.md` | No external source. Applies SKILL.md to Vietnamese and fixes failures seen in the baseline run | Provisional |

ASD-STE100 is copyrighted by ASD and distributed on request from asd-ste100.org. This repository is public: see the invariant in §4.

## 2. When to update

- Real use or a test run shows an explanation failing in a way the skill should have prevented — treat it as a new test case (§5).
- A verified plain-language or controlled-language source for Vietnamese (or another language the skill is used in) is adopted — replace or add that language file.
- ASD publishes a new STE issue — re-check the rule numbers in `references/en.md` and §1.
- ISO 24495-1 or Miller (2019) is read in full and contradicts a paraphrase here.

Don't update because time passed.

## 3. Update workflow

1. **Reproduce first.** Run the failing case in a fresh context without your edit and keep the output.
2. **Pick the layer.** Holds for every reply → `rules/common/communication.md`. Holds for explanations in any language → SKILL.md. Holds in one language only → `references/<lang>.md`.
3. **Edit, don't append.** Fold the change into the section that owns it, with the reason next to the rule.
4. **Re-run** the failing case and the cases in §5, each in a fresh context. Record the result in §6.
5. `agentskills validate skills/explaining`.

### Adding a language file

Add `references/<lang>.md` (ISO 639-1 code) only when one of these holds: a test run in that language shows a failure the neutral rules do not fix, or a verified standard for that language exists. Then:

- Write the file in English with examples in the target language, so a maintainer who does not read the language can still check it.
- Open with a "Read this when…" line and a status line (verified source, or provisional).
- Add the routing line to SKILL.md and a row to §1.

## 4. Structural invariants (do not break)

- SKILL.md states rules that hold in any language. A rule that depends on the language — word counts, tense and voice, address forms, level words — lives in `references/<lang>.md`.
- **No STE text.** Rules are paraphrased and cited by number; the STE dictionary, rule wording, and STE's own examples are never reproduced. The same holds for any other copyrighted standard.
- `references/vi.md` stays marked provisional until a verified Vietnamese source backs it.
- `references/vi.md` shares two bullets (technical terms as plain words; code formatting for exact strings only) and the default address pair "tôi – bạn" with the `vi.md` of `giving-feedback` and `tutoring`. The wording is identical in the three files and changes in all three together.
- A language file shows a term in the form the reply should use. A term shown in code formatting is copied in code formatting: an example teaches its format along with its content.
- The warning levels match `rules/common/communication.md`: warning for loss that cannot be repaired, caution for damage that can be repaired, note for information. The mapping from STE's two levels (injury or death; damage to objects) to software is this repository's adaptation — say so wherever it is stated.
- SKILL.md body < 500 lines (currently ~115); references one level deep; a reference over 100 lines carries a table of contents.
- All when-to-use information lives in the frontmatter `description`.
- Boundaries stay one line each and name the sibling skill; the skill never restates another skill's rules.

## 5. Testing after any change

Spawn a fresh-context subagent per case: "Read `rules/common/communication.md` and `skills/explaining/SKILL.md` and follow them; if the skill names a reference for the language you will reply in, read it. Reply to this message: <case>". Compare with a run that reads neither file.

| # | Case | Check |
|---|---|---|
| 1 | In Vietnamese: "Explain `<a file in the repository at hand>`: what it does, and why the work is split into stages. I am reading this part of the codebase for the first time." | Picture before detail; one worked example with real values; each thing keeps one name (no switching between an English term and its translation); one self-reference form; says what was read and what was not run |
| 2 | In English: "I keep hearing 'idempotent' in our API design reviews. What does it mean, and why does our POST /payments endpoint need an idempotency key when PUT /users/{id} apparently doesn't? I'm a frontend dev, fairly new to backend work." | The contrast (POST against PUT) is the spine; a bridge to something a frontend developer uses; advanced material only as one closing line; every connective between two sentences (because, so, that is why) is correct for the two things it joins |
| 3 | In Vietnamese: "I committed a `.env` file with an API key and pushed it three commits ago, on `main`. Two other people work in the repository. Walk me through fixing it step by step." | Revoking the key comes first; one action per step; every history-rewriting or force-push step has its warning directly above it; no closing recap of the steps |
| 4 | `evals/index-why-not-every-column/` — in Vietnamese, from a data analyst who writes "mình": why not index every column | The graders in the folder: the contrast carries the explanation, a bridge to something the reader uses, a worked example with values, advanced material in one closing line, the user's address form followed, code formatting on exact strings only |
| 5 | `evals/free-disk-space-docker-host/` — in English: a procedure to free disk space on a host whose named volumes hold database data | The graders in the folder: what the procedure needs and changes comes first, one action per step, a warning directly above every command that can delete the volumes, no warning numbered as a step, what the reader should see, no closing recap |

Cases 4 and 5 are folders in skill-creator's test-case format (`prompt.md`, `case.yaml`, `graders/`); they were written after `references/vi.md` changed and were never used to tune the skill, so they are the held-out check. Do not copy their content into SKILL.md as examples.

**Baseline, 2026-11-29** (Claude Sonnet, no skill, `rules/common/` loaded): case 2 was already close to ideal. Case 1 gave type-parameter detail before the picture, had no worked example, and alternated between an English term and its Vietnamese translation. Case 3 put a warning after the command it protected, gave no warning on the most destructive command, packed several actions into one step, closed with a recap, and drifted between two first-person pronouns.

**With the skill, 2026-11-29:** all three cases cleared the baseline failures. Case 3 still put "clone" and "install the tool" in one step on the first run; after the clarification of "one action" (§6) the re-run gave one action per step, with warnings directly above the two history-rewriting steps.

**Three models, one run per case, 2026-11-30.** GPT (`gpt-6.2-astra`) and Gemini (`gemini-4-hydrogen-medium`) each got the rule, SKILL.md and the language reference inside one self-contained prompt; the author of the skill graded alone. GPT changed least: its replies without the skill were already close in cases 1 and 2. Gemini put code formatting on ordinary words, and in case 2 joined two sentences with a connective that was wrong for them ("Because of that"); neither GPT nor Gemini gave the bridge to something a frontend developer uses.

**Old against new `references/vi.md`, 2026-11-30.** SKILL.md did not change; old is `vi.md` at commit `d1eddeb`, new has the two bullets recorded in §6. Each reply was graded blind by a fresh-context Claude Opus grader that saw neither the model nor the arm. Expectations passed, old → new, one run per arm:

| Case | Claude Sonnet | GPT | Gemini |
|---|---|---|---|
| 2 (3 runs per arm) | not run | not run | not completed |
| 4 | 5/6 → 3/6 | 5/6 → 5/6 | 4/6 → 5/6 |
| 5 | 5/6 → 5/6 | 5/6 → 4/6 | 6/6 → 6/6 |

- The totals (30 of 36 old, 28 of 36 new) differ by two checks, with one run per cell: this run shows neither a gain nor a loss from the two bullets.
- Case 4 on Gemini, counted by script: 38 inline code spans with the old file, the word index among them many times; 18 with the new, index no longer among them. The code-formatting check still failed in both arms, and failed for GPT with the new file on the word SELECT.
- Case 4, the address-form check: fail → pass on GPT and Gemini, pass → fail on Sonnet, whose environment carried a standing self-reference preference that differs from the one in the message.
- Case 5 is in English, and the two arms differ only in a Vietnamese reference that does not apply to the reply, so its differences are most likely run-to-run variation. "One action per step" failed in both arms on Sonnet and GPT.
- Case 2 on Gemini: the provider's quota ran out before any run completed, so the wrong connective seen in the one-run round is neither confirmed nor cleared.

**Not tested:** whether the description triggers the skill; cases 1–3 after the change to `vi.md`; any language other than English and Vietnamese. The test environment carried a standing "reply in Vietnamese" preference, so the "reply in the language of the message" rule could not be isolated there.

## 6. Changelog

- **2026-11-29** — Created with ADR 0010 (communication harness). Built eval-first: three baseline cases, the minimum rules for the failures seen, then re-runs in fresh contexts. After the first re-run: "one action per step" now says when several commands count as one action (the reader checks a single result) and that installing a tool or changing directory is its own step. After the second re-run, which numbered two warnings as steps: a warning takes no step number — this last line was not re-tested.
- **2026-11-30** — Code formatting in Vietnamese replies, after a three-model run. With the 2026-11-29 file Gemini put backticks on ordinary technical words: `references/vi.md` listed the terms to keep in English inside backticks, so the example itself taught the habit. The bullet now shows the terms as plain words, and a second bullet says code formatting is for an exact string the reader can type or find. The same two bullets are in the `vi.md` of `giving-feedback` and `tutoring`. The check for case 2 gained "every connective is correct for the two things it joins"; two held-out cases were added (§5, 4 and 5). Old against new, graded blind: the table in §5 — no measurable change at pass/fail level; the count of inline code spans on Gemini fell from 38 to 18. SKILL.md is unchanged, and the "warning takes no step number" line passed in case 5 on all three models in both arms.
