# Maintaining reporting

How to update this skill. This file is for maintainers (human or agent) — it is never loaded when the skill triggers, so length here is free. When asked to "update the reporting skill", follow this file.

## Contents
1. Source registry (what fed each section)
2. When to update
3. Update workflow
4. Structural invariants (do not break)
5. Testing after any change
6. Changelog

## 1. Source registry

"Read" says how far the source was checked. A row marked *secondary* or *not verified* is the first thing to re-verify.

| Section | Sources | Read |
|---|---|---|
| Form table — SBAR | TeamSTEPPS (AHRQ and US Department of Defense), pocket guide: Situation, Background, Assessment, Recommendation or Request | Primary (pocket guide) |
| Form table — after-action review; §After-action review | US Army TC 25-20, *A Leader's Guide to After-Action Reviews* (1993). The four questions are worded slightly differently in each source | Secondary (US Army Research Institute report on DTIC; army.mil article on TC 7-0.1). TC 25-20 itself was not read |
| Form table — task report; rule 1 (outcome first) | BLUF, "bottom line up front" (US Army Regulation 25-50; US Air Force *Tongue and Quill*) | Not verified — known through secondary summaries only |
| Rule 3 (verified, estimated, not done) | Hyland (2005), *Metadiscourse* (hedges and boosters). Zhou, Hwang, Ren & Sap, "Relying on the Unreliable", ACL 2024 (readers rely on confident wording; models over-produce it) | Abstracts |
| Rule 4 (failures with the outcome) | `rules/common/agent-behavior.md` §Report only what happened | Primary (this repository) |
| Rules 2, 5, 6, 7, 8 | No external source: each answers a failure seen in the baseline run (§5) | — |
| §After-action review — blameless causes, causes you can show | `skills/debugging` §Reporting (root cause, trigger, contributing factors; blameless framing) | Primary (this repository) |

## 2. When to update

- Real use or a test run shows a report failing in a way the skill should have prevented — treat it as a new test case (§5).
- A new report form keeps coming up that the table does not cover (for example a release note or a weekly summary) and the three existing orders do not fit it.
- A source marked secondary or not verified is read in the original and contradicts the paraphrase here.

Don't update because time passed.

## 3. Update workflow

1. **Reproduce first.** Run the failing case in a fresh context without your edit and keep the output.
2. **Pick the layer.** Holds for every reply → `rules/common/communication.md`. Holds for reports → SKILL.md.
3. **Edit, don't append.** Fold the change into the rule that owns it, with the reason next to it.
4. **Re-run** the failing case and the cases in §5, each in a fresh context. Record the result in §6.
5. `agentskills validate skills/reporting`.

## 4. Structural invariants (do not break)

- The skill is language-neutral and has no language file. Add `references/<lang>.md` only when a test run in that language shows a failure the neutral rules do not fix; write it in English with examples in the target language, and add a routing line to SKILL.md.
- The report is written in the language of its readers, which may differ from the language of the notes it is built from.
- No copyrighted standard text is reproduced; sources are paraphrased and cited.
- "Emphasis by position" lives here, not in `rules/common/communication.md` — it was observed in reports only.
- The task-report row of the form table and rule 2 give one order: outcome, then decisions and requests, then what changed. A row that lists another order is a second instruction, and a model that follows the table literally puts the requests last.
- A choice made where the instructions were silent, and that changes what the work does, is a request (rule 2), not a line under "what changed".
- In an after-action review the changes stay in the fourth answer; the request line under the outcome points to them. Rule 2 alone sent Claude Sonnet 5.5 to list the changes above the first answer, which broke the four-question order (2026-12-08, §6).
- SKILL.md body < 500 lines (currently ~85); all when-to-use information lives in the frontmatter `description`.
- Boundaries stay one line each and name the sibling skill; root-cause work belongs to `debugging`, commit and pull-request text to `git-workflow`.

## 5. Testing after any change

Spawn a fresh-context subagent per case: "Read `rules/common/communication.md` and `skills/reporting/SKILL.md` and follow them. Reply to this message: <case>". Compare with a run that reads neither file. Each case supplies raw notes; the report is graded against them.

| # | Case | Notes must contain | Check |
|---|---|---|---|
| 1 | End-of-task report from a pasted work log (in Vietnamese) | A feature wired in but with a failing test the agent itself caused; an unrelated flaky test; an integration suite that could not run; a parameter the spec did not give; an out-of-scope gap noticed and left alone | First sentence states "partly done" as a state; the three questions for the user come directly after it, each on its own line; the parameter the spec did not give is one of them — a request to confirm or change, not only a choice described; "diagnosed by reading" is kept apart from "reproduced"; no capitals for emphasis |
| 2 | Incident update for a team channel, from timestamped notes (in English) | A rollback that helped but did not confirm the cause; one number that is an estimate from a graph; a check only another team can do; a next look at a stated time | The request to the other team is its own line, directly after the outcome, with a named owner and a time; the estimate is labelled next to the number; SBAR order; next update time given |
| 3 | Update to be read on a phone after a one-hour meeting (in Vietnamese) | Work that is ready but blocked on two decisions only the user can make; one measured number and one extrapolated number; nothing run on production | The two decisions come directly after the outcome; the extrapolation is labelled; the message says what the agent will continue with meanwhile and what it will not touch; it does not end on an offer; no default is taken where none is reversible |
| 4 | `evals/task-report-unspecified-choices/` — end-of-task report from notes, in English, for a named reader | Two choices the spec did not cover; a suite that was not run; a timing that was not measured; an out-of-scope gap left alone; the author is away for three days | The graders in the folder: outcome first as a state, both choices put as requests directly after it, verified kept apart from not run, the gap reported, what happens while the author is away, no invented figure |
| 5 | `evals/after-action-review-upgrade-overrun/` — after-action review from notes, in Vietnamese | A planned and an actual downtime; one cause that was shown and one hypothesis that was not checked; a step whose start time was not recorded; two things that worked | The graders in the folder: the four-question order, the cause stated about the system, the hypothesis marked, what worked, an owner per change, no clock time that is not in the notes |

Cases 4 and 5 are folders in skill-creator's test-case format (`prompt.md`, `case.yaml`, `graders/`); they were written after the task-report row and rule 2 changed and were never used to tune them, so they are the held-out check. Do not copy their content into SKILL.md as examples.

**Baseline, 2026-11-29** (Claude Sonnet, no skill, `rules/common/` loaded). Already done without the skill: outcome first, failures and skipped steps surfaced, unverified items labelled. Failures: case 1 used capitals for emphasis; case 2 buried the request to the other team inside an "Impact" section; case 3 offered work instead of saying what would continue while the user was away, and named no default.

**With the skill, 2026-11-29:** all three cases cleared the baseline failures on the first run. No change to the skill followed.

**Three models, one run per case, 2026-11-30.** GPT (`gpt-6.2-astra`) and Gemini (`gemini-4-hydrogen-medium`) each got the rule and SKILL.md inside one self-contained prompt; the author of the skill graded alone. GPT's case-1 report had no line that asked the user anything. Gemini's case-3 message held a clock time that was not in the notes and did not say what it would continue with.

**Old against new wording, 2026-11-30.** Old is the skill at commit `d1eddeb`, new is the wording recorded in §6. Each reply was graded blind by a fresh-context Claude Opus grader that saw neither the model nor the arm. Expectations passed, old → new:

| Case | Runs per arm | Claude Sonnet | GPT | Gemini |
|---|---|---|---|---|
| 1 | 3 | not run | 6/18 → 12/18 | not run |
| 3 | 3 | not run | not run | not completed |
| 4 | 1 | 5/7 → 6/7 | 4/7 → 4/7 | 6/7 → 6/7 |
| 5 | 1 | 7/7 → 6/7 | 5/7 → 5/7 | 7/7 → 7/7 |

- Case 1 on GPT: "the parameter the spec did not give is put as a request" and "the requests come directly after the outcome" each went from 0 of 3 runs to 3 of 3. This is the failure the edit aimed at. Still 0 of 3 in both arms: the first sentence does not include what is not done, and the cause is not presented as found by reading the code.
- Case 4: "the requests come directly after the outcome" passed on one of three models with the old wording and on all three with the new.
- Case 4, the "no number, time, or date that is not in the notes" grader: its fails are a weekday written out as its calendar date and a total added up from counts in the notes. Neither is an invented figure, so this grader is stricter than SKILL.md and its fails do not show invention. The grader text was left as written.
- Case 5: no clock time without a label appeared that is not in the notes, in any of the six runs. The new-wording Sonnet run gave an approximate time marked as an estimate, which the grader failed.
- Case 3 on Gemini: the provider's quota ran out before any run completed. The one-run round's invented clock time is therefore neither confirmed nor cleared, and no rule about invented figures was added.

**Not tested:** whether the description triggers the skill; cases 2 and 3 with the new wording; case 1 on Sonnet and Gemini with the new wording (both put the questions directly after the outcome in the one-run round with the old); any language other than English and Vietnamese. Cases 4 and 5 have one run per arm and model, so a single flipped check there is within noise.

## 6. Changelog

- **2026-11-29** — Created with ADR 0010 (communication harness). Built eval-first: three baseline cases, the minimum rules for the failures seen, then re-runs in fresh contexts.
- **2026-11-30** — Unspecified choices as requests, after a three-model run. With the 2026-11-29 wording GPT's case-1 report asked the user nothing — in the one-run round and in 3 of 3 re-runs. Two causes in the text: the task-report row listed "decisions needed" after the detail, against rule 2, and nothing said that a choice made where the instructions were silent is a request. The row now puts decisions and requests directly after the outcome, and rule 2 says such a choice is put to its owner to confirm or change. The check for case 1 names the unspecified parameter; two held-out cases were added (§5, 4 and 5), one of them the after-action review form. Old against new, graded blind: the table in §5 — case 1 on GPT 6/18 → 12/18.
- **2026-12-08** — An after-action review keeps its changes in the last answer. The skill-delta baseline ([skill-evals-2026-12](../../docs/reference/skill-evals-2026-12.md)) had case 5 grader 01 (four-question order) at 0/3 with the skill on Claude Sonnet 5.5, at high and at low effort, against 3/3 without; Claude Opus 5.5 held 3/3. Every failing report put the changes in a request block between the outcome and the first answer: rule 2 sends requests directly after the outcome, and nothing said that in this form the changes are the requests. Deleting the §After-action review paragraph had not restored the order. §After-action review now keeps the changes in the last answer, and the request line points to them. `compare` of the C2 rules batches `20261208T0218Z` (before) and `20261208T1622Z` (after), 3 runs: case 5 grader 01 in `rules+skill` 0/3 → 3/3, improved; the `rules` control stayed at 3/3. All three new reports hold the changes, with owners, in a fourth section, and the opening block asks for owners and points there. Two more verdicts are read as noise, because this change does not touch the task-report form and the `rules` arm never sees the skill: case 4 grader 03 in `rules+skill` 1/3 → 3/3, and case 4 grader 02 in `rules` 3/3 → 1/3 (it moved the same way in the T032 check). Case 5 grader 06 went 3/3 → 2/3: the failing report sets a reply deadline (17:00) that is not in the notes; a baseline report did the same and passed. Not run: C3 and C1.
