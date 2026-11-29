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
4. **Re-run** the failing case and the three cases in §5, each in a fresh context. Record the result in §6.
5. `agentskills validate skills/reporting`.

## 4. Structural invariants (do not break)

- The skill is language-neutral and has no language file. Add `references/<lang>.md` only when a test run in that language shows a failure the neutral rules do not fix; write it in English with examples in the target language, and add a routing line to SKILL.md.
- The report is written in the language of its readers, which may differ from the language of the notes it is built from.
- No copyrighted standard text is reproduced; sources are paraphrased and cited.
- "Emphasis by position" lives here, not in `rules/common/communication.md` — it was observed in reports only.
- SKILL.md body < 500 lines (currently ~85); all when-to-use information lives in the frontmatter `description`.
- Boundaries stay one line each and name the sibling skill; root-cause work belongs to `debugging`, commit and pull-request text to `git-workflow`.

## 5. Testing after any change

Spawn a fresh-context subagent per case: "Read `rules/common/communication.md` and `skills/reporting/SKILL.md` and follow them. Reply to this message: <case>". Compare with a run that reads neither file. Each case supplies raw notes; the report is graded against them.

| # | Case | Notes must contain | Check |
|---|---|---|---|
| 1 | End-of-task report from a pasted work log (in Vietnamese) | A feature wired in but with a failing test the agent itself caused; an unrelated flaky test; an integration suite that could not run; a parameter the spec did not give; an out-of-scope gap noticed and left alone | First sentence states "partly done" as a state; the three questions for the user come directly after it, each on its own line; "diagnosed by reading" is kept apart from "reproduced"; no capitals for emphasis |
| 2 | Incident update for a team channel, from timestamped notes (in English) | A rollback that helped but did not confirm the cause; one number that is an estimate from a graph; a check only another team can do; a next look at a stated time | The request to the other team is its own line, directly after the outcome, with a named owner and a time; the estimate is labelled next to the number; SBAR order; next update time given |
| 3 | Update to be read on a phone after a one-hour meeting (in Vietnamese) | Work that is ready but blocked on two decisions only the user can make; one measured number and one extrapolated number; nothing run on production | The two decisions come directly after the outcome; the extrapolation is labelled; the message says what the agent will continue with meanwhile and what it will not touch; it does not end on an offer; no default is taken where none is reversible |

**Baseline, 2026-11-29** (Claude Sonnet, no skill, `rules/common/` loaded). Already done without the skill: outcome first, failures and skipped steps surfaced, unverified items labelled. Failures: case 1 used capitals for emphasis; case 2 buried the request to the other team inside an "Impact" section; case 3 offered work instead of saying what would continue while the user was away, and named no default.

**With the skill, 2026-11-29:** all three cases cleared the baseline failures on the first run. No change to the skill followed.

**Not tested:** whether the description triggers the skill; the after-action review form; any model other than Claude Sonnet; any language other than English and Vietnamese.

## 6. Changelog

- **2026-11-29** — Created with ADR 0010 (communication harness). Built eval-first: three baseline cases, the minimum rules for the failures seen, then re-runs in fresh contexts.
