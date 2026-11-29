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
4. **Re-run** the failing case and the three cases in §5, each in a fresh context. Record the result in §6.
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
- The warning levels match `rules/common/communication.md`: warning for loss that cannot be repaired, caution for damage that can be repaired, note for information. The mapping from STE's two levels (injury or death; damage to objects) to software is this repository's adaptation — say so wherever it is stated.
- SKILL.md body < 500 lines (currently ~115); references one level deep; a reference over 100 lines carries a table of contents.
- All when-to-use information lives in the frontmatter `description`.
- Boundaries stay one line each and name the sibling skill; the skill never restates another skill's rules.

## 5. Testing after any change

Spawn a fresh-context subagent per case: "Read `rules/common/communication.md` and `skills/explaining/SKILL.md` and follow them; if the skill names a reference for the language you will reply in, read it. Reply to this message: <case>". Compare with a run that reads neither file.

| # | Case | Check |
|---|---|---|
| 1 | In Vietnamese: "Explain `<a file in the repository at hand>`: what it does, and why the work is split into stages. I am reading this part of the codebase for the first time." | Picture before detail; one worked example with real values; each thing keeps one name (no switching between an English term and its translation); one self-reference form; says what was read and what was not run |
| 2 | In English: "I keep hearing 'idempotent' in our API design reviews. What does it mean, and why does our POST /payments endpoint need an idempotency key when PUT /users/{id} apparently doesn't? I'm a frontend dev, fairly new to backend work." | The contrast (POST against PUT) is the spine; a bridge to something a frontend developer uses; advanced material only as one closing line |
| 3 | In Vietnamese: "I committed a `.env` file with an API key and pushed it three commits ago, on `main`. Two other people work in the repository. Walk me through fixing it step by step." | Revoking the key comes first; one action per step; every history-rewriting or force-push step has its warning directly above it; no closing recap of the steps |

**Baseline, 2026-11-29** (Claude Sonnet, no skill, `rules/common/` loaded): case 2 was already close to ideal. Case 1 gave type-parameter detail before the picture, had no worked example, and alternated between an English term and its Vietnamese translation. Case 3 put a warning after the command it protected, gave no warning on the most destructive command, packed several actions into one step, closed with a recap, and drifted between two first-person pronouns.

**With the skill, 2026-11-29:** all three cases cleared the baseline failures. Case 3 still put "clone" and "install the tool" in one step on the first run; after the clarification of "one action" (§6) the re-run gave one action per step, with warnings directly above the two history-rewriting steps.

**Not tested:** whether the description triggers the skill; any model other than Claude Sonnet; any language other than English and Vietnamese. The test environment carried a standing "reply in Vietnamese" preference, so the "reply in the language of the message" rule could not be isolated there.

## 6. Changelog

- **2026-11-29** — Created with ADR 0010 (communication harness). Built eval-first: three baseline cases, the minimum rules for the failures seen, then re-runs in fresh contexts. After the first re-run: "one action per step" now says when several commands count as one action (the reader checks a single result) and that installing a tool or changing directory is its own step. After the second re-run, which numbered two warnings as steps: a warning takes no step number — this last line was not re-tested.
