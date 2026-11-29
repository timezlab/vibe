# Adopt a communication harness (rule floor + four skills, language-neutral)

**Status:** proposed
**Date:** 2026-11-29
**Deciders:** Liam Lee

## Context

The harness says how an agent acts, codes, secures, and debugs
([ADR 0007](0007-adopt-claude-native-rule-packs.md),
[ADR 0008](0008-adopt-a-layered-security-harness.md),
[ADR 0009](0009-adopt-a-debugging-rca-harness.md)). How it writes to the
person it works for had one bullet, in `rules/common/agent-behavior.md`.

A baseline run measured the gap (2026-11-29, Claude Sonnet, `rules/common/`
loaded, no skill; twelve cases — three each for explaining, reporting,
giving feedback, and teaching — in English and Vietnamese, one run per
case):

1. **Much is already done without help.** Outcome first, failures and
   skipped steps surfaced, unverified items labelled, severity tiers in a
   review, no rubber stamp on a risky plan, no full solution when the
   learner asked for a hint. None of this needs a rule.
2. **What failed is form, and it depends on the task.** Explaining: detail
   before the picture, no worked example, a warning placed after the
   command it protected, several actions in one step, a closing recap.
   Reporting: the request to another team buried in a section, capitals
   for emphasis, an offer in place of what continues while the reader is
   away. Feedback: the count of blocking items contradicted itself, twelve
   items on a junior's second pull request, a word that imputes intent, no
   real question. Teaching: a 700-word lecture ending in four tasks,
   nothing handed back, three hint levels in one message.
3. **A few failures showed in every task.** A thing named two ways (an
   English term and its translation), two first-person forms in one reply,
   and the warning after the risky command.

Published standards answer most of these, and they agree with each other:
plain language (ISO 24495-1), controlled language (ASD-STE100),
instruction (FAA-H-8083-9B, *Aviation Instructor's Handbook*), structured
handoff (SBAR in TeamSTEPPS), and teach-back (AHRQ). Two studies add the
agent-specific part: models state confidence they have not earned (Zhou
et al., ACL 2024) and open a clarification about three times less often
than people do (Shaikh et al., ACL 2025).

Three constraints shape the answer:

- **Replies are written in many languages.** The principles hold in any
  of them; some wording rules (sentence length, tense, address forms,
  level words) hold in one language only.
- **This repository is public and ASD-STE100 is copyrighted.** Its rules
  can be cited by number and paraphrased; its text, dictionary, and
  examples cannot be reproduced.
- **Not every harness loads rules.** Codex and Gemini CLI have no rules
  mechanism ([platform directories](../reference/platform-directories.md));
  they read skills from `.agents/skills/`.

## Decision

One communication concern, two layers — no agent lane and no hook.
Because the failures split into a few that occur in every reply and many
that occur in one kind of task, the every-reply part goes in an always-on
rule and each task gets its own skill. The decision covers how an agent
writes to a person; text written into the repository for later readers
(specs, ADRs, guides) stays with `docs-architect`, and commit and
pull-request text with `git-workflow`.

- **`rules/common/communication.md`** — the floor for every reply, four
  sections: write for a reader who saw none of your work (answer first,
  one name per thing, concrete before abstract, reply in the language of
  the message); say how sure you are; warn before the risky step; read
  back before large or irreversible work. It takes over the one bullet
  from `agent-behavior.md`, which keeps *what* to propose. A new topic
  file, not an extension: see the first alternative.
- **`skills/explaining/`** — an answer or a procedure for someone who
  needs to understand: the question behind the question, known to
  unknown, one action per step, the warning above its step.
- **`skills/reporting/`** — telling someone what happened: task report,
  SBAR handoff, after-action review; requests to the reader directly
  after the outcome.
- **`skills/giving-feedback/`** — judging someone's work: two classes
  (must fix, advice), counts that match, observation then concern then
  next step, what works named specifically.
- **`skills/tutoring/`** — teaching someone who wants to learn rather
  than be handed the answer: one level at a time, one idea and one task
  per turn, one hint level per message, teach-back.

Cross-cutting choices:

- **Language-neutral bodies, per-language references only where needed.**
  Each SKILL.md states rules that hold in any language. A rule that holds
  in one language lives in `references/<lang>.md` (ISO 639-1), added only
  when a test run in that language shows a failure the neutral rules do
  not fix, or when a verified standard for that language exists. Today:
  `explaining` has `en.md` (STE rules, paraphrased) and `vi.md`;
  `giving-feedback` and `tutoring` have `vi.md`; `reporting` has none.
  Every `vi.md` is marked provisional — no Vietnamese standard was
  verified.
- **Built eval-first.** A rule exists only for a failure seen in the
  baseline; what the model already did (item 1 above) is not restated.
  Each skill's `MAINTENANCE.md` keeps its three cases, the baseline, and
  the with-skill result.
- **Standards are paraphrased and cited, never ported.** Each
  `MAINTENANCE.md` records, per section, the source and how far it was
  read.
- **Warning levels are an adaptation.** STE defines warning (injury or
  death) and caution (damage to equipment). Here warning means loss that
  cannot be repaired and caution means damage that can; the files say
  this is the repository's mapping, not STE's.
- **Calm register, no hook.** The rule file explains each rule's why and
  uses no capitalised requirement keywords. Wording failures are
  judgment-shaped, like the debugging failures of ADR 0009: no command
  string distinguishes a buried request from a well-placed one.

Standards behind the rules, and how far each was read:

- **Answer first, plain wording** — ISO 24495-1:2023 (scope and contents
  only; the standard is sold). BLUF in US Army Regulation 25-50 (not
  verified; secondary summaries only).
- **One name per thing, one action per step, warning before the step** —
  ASD-STE100 Issue 9, rules 1.11, 5.1–5.5, 7.1–7.3 (primary).
- **Concrete before abstract, known to unknown, learning levels, question
  types** — FAA-H-8083-9B (primary).
- **Say how sure you are** — Zhou, Hwang, Ren & Sap, ACL 2024; Hyland
  (2005), *Metadiscourse* (abstracts).
- **Read back** — Shaikh et al., ACL 2025 (read); AHRQ teach-back,
  *Health Literacy Universal Precautions Toolkit*, 3rd ed. (read).
- **Second challenge on real risk; SBAR** — TeamSTEPPS pocket guide
  (read).
- **After-action review** — US Army TC 25-20 (secondary sources only).
- **Feedback wording** — Rudolph et al. 2006, 2007 (abstracts); Hattie &
  Timperley 2007 (via reviews); Zhao & Hawkins, arXiv 2506.09391
  (abstract; English only).
- **Prompt before telling** — Lyster & Ranta 1997 (via reviews;
  observational, and Ammar & Spada 2006 found the effect mainly for
  lower-proficiency learners).
- **Contrastive explanation** — Miller 2019 (abstract and summaries).

## Alternatives considered

- **Extend `rules/common/agent-behavior.md`**, as ADR 0009 did for the
  debugging floor — rejected: that floor was four lines; this one is 61,
  and `agent-behavior.md` is at 94 against the ~100-line guidance in
  `rules/README.md`. Acting and writing are also different topics with
  different companion skills. ADR 0009's warning stands — a file per
  topic is how rule packs bloat — so this is the choice in this ADR most
  worth a second look.
- **One `communication` skill for all four tasks** — rejected: the four
  trigger on different requests ("explain", "write the handoff", "review
  this", "teach me"), and one 1024-character description cannot carry
  all of them; every use would also load three tasks' rules it does not
  need.
- **A skill per language** (`explaining-vi`, …) — rejected: each would
  repeat the neutral rules, and the copies drift. A language reference
  loads only when that language is in use.
- **Port STE as the English reference** — rejected: copyright, in a
  public repository; and STE is a specification for aerospace maintenance
  text resting on a controlled dictionary, not a general style guide.
- **Capitalised MUST / SHOULD in the rule file** — rejected: the repo's
  prompt guidance favours a stated reason over emphasis, and one preprint
  (Schabert & Peters, arXiv 2610.07817; single source) found requirement
  keywords alone change little — the gains came from concrete steps,
  thresholds, and edge cases.

## Consequences

**Better:**

- Every failure in the baseline has a rule that names its reason and a
  test case that can be re-run after a change.
- Wording that depends on a language has one place to live, and a new
  language is one file plus a routing line, not a new skill.
- Harnesses without a rules mechanism still get the four skills through
  `.agents/skills/`.

**Worse:**

- One more always-on file: 61 lines in every session.
- The evidence is thin: one model (Claude Sonnet), twelve cases, one run
  each. Not tested: whether the descriptions trigger the skills, the
  readback rule, the after-action review form, a multi-turn lesson, any
  language other than English and Vietnamese. Several sources were read
  as abstracts only (list above).
- The Vietnamese references rest on no standard.
- Where rules are not loaded, the floor reaches the agent only if the
  project's `AGENTS.md` carries or points to it.
- One writing task can cross skills (explain, then report); mitigated by
  one-line boundaries in each.

**Must now be true:**

- No STE text, dictionary entry, rule wording, or STE example appears
  anywhere in this repository.
- Each SKILL.md body holds in any language; language-specific rules live
  in `references/<lang>.md`, and each `vi.md` stays marked provisional
  until a verified source backs it.
- Warning levels mean the same in `rules/common/communication.md` and in
  every skill that uses them.
- `agent-behavior.md` owns what is proposed and `communication.md` how it
  is worded; no bullet appears in both.
- The four skills keep their boundary lines aligned with each other and
  with `docs-architect`, `debugging`, `git-workflow`, and `research`; a
  change to one boundary updates the others in the same PR.

## Revisit if

A run on another model or in another language shows failures these rules
do not cover, or shows the floor rules being ignored (then shrink the
file or move a rule into a skill); `communication.md` grows past ~100
lines; description tests show `explaining` and `tutoring` triggering on
the same requests; a verified Vietnamese plain-language standard is
found; or a first-party skill covers one of the four tasks.
